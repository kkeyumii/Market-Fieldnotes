"""Fieldnotes Sync. Standard library only. See GUIDE.md for the two routes."""
import base64, datetime, getpass, hashlib, http.server, json, os, secrets
import ssl, sys, tempfile, threading, time, urllib.error, urllib.request, webbrowser
from pathlib import Path

REPO = 'kkeyumii/Market-Fieldnotes'
BRANCH = 'main'
PAGE = 'Fieldnotes/news_dashboard.html'
VOTES = 'Fieldnotes/feedback/windows.json'
# Last mutually verified Mac edition. A changed remote never gets silently replaced.
INITIAL = 'f0007980d497912ed56a6529ee14678bd269a5c8b9a7565a8ae0bed8308a6a32'
PORT = 18647
LIMIT = 1000000
BASE = Path(__file__).resolve().parent
HOME = Path.home()
FOLDER = HOME / 'Desktop' / 'AI related'
CACHE = Path(os.environ.get('LOCALAPPDATA', str(HOME / 'Library' / 'Application Support'))) / 'FieldnotesSync' / REPO.split('/')[-1]
LOCK = threading.RLock()

def log(*words):
    print(time.strftime('%H:%M:%S'), *words, flush=True)

def encode(o):
    return (json.dumps(o, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode()

def digest(raw):
    return hashlib.sha256(raw).hexdigest() if raw is not None else None

def read(path):
    if path.is_symlink():
        raise ValueError('请检查文件链接 ' + path.name)
    return path.read_bytes() if path.exists() else None

def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)

def articles(raw):
    if not raw or len(raw)>LIMIT or not raw.rstrip().endswith(b'</html>'):
        raise ValueError('简报缺失、过大或未完成')
    text=raw.decode()
    if "key='fieldnotes-series1-v1'" not in text or 'function vote(' not in text:
        raise ValueError('反馈接口已改变，请先检查模板')
    data,_=json.JSONDecoder().raw_decode(text.split('const editions=',1)[-1])
    result={}
    for date,rows in data.items():
        for row in rows:
            k=date+'/'+row['id']
            if k in result or not row['title'] or not row['body']:
                raise ValueError('简报有重复或空白文章')
            result[k]=row
    if not result:
        raise ValueError('简报尚未完成')
    return result

def votes(raw):
    if raw is None: return {}
    rows=json.loads(raw)
    if not isinstance(rows,list) or len(raw)>LIMIT: raise ValueError('反馈格式或大小异常')
    result={}
    for x in rows:
        key=x['date']+'/'+x['id']
        if key in result or x['vote'] not in ('up','down') or not isinstance(x['updatedAt'],str):
            raise ValueError('反馈数据异常')
        result[key]=x
    return result

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):
        return None

class GitHub:
    def __init__(self,token):
        self.token=token
        self.cache={}
        self.next_allowed=0
        context=ssl.create_default_context()
        if sys.platform=='darwin' and Path('/etc/ssl/cert.pem').exists():
            context.load_verify_locations('/etc/ssl/cert.pem')
        self.client=urllib.request.build_opener(NoRedirect, urllib.request.HTTPSHandler(context=context))
    def request(self,path='',body=None,missing=False):
        if time.time()<self.next_allowed: raise ValueError('GitHub 限流，稍后重试')
        url='https://api.github.com/repos/'+REPO+path
        headers={'Accept':'application/vnd.github+json','Authorization':'Bearer '+self.token,
                 'User-Agent':'Fieldnotes-Sync/1','Content-Type':'application/json'}
        if body is None and path in self.cache:
            headers['If-None-Match']=self.cache[path][0]
        req=urllib.request.Request(url,headers=headers,data=encode(body) if body else None,
                                   method='PUT' if body else 'GET')
        try:
            with self.client.open(req,timeout=15) as res:
                data=json.load(res)
                if body is None and res.headers.get('ETag'):
                    self.cache[path]=(res.headers['ETag'],data)
                return data
        except urllib.error.HTTPError as e:
            if e.code==304 and path in self.cache: return self.cache[path][1]
            if missing and e.code==404:
                self.cache.pop(path,None)
                return None
            if e.code in (403,429):
                self.next_allowed=time.time()+max(60,int(e.headers.get('Retry-After','60')))
                if e.headers.get('X-RateLimit-Remaining')=='0':
                    self.next_allowed=max(self.next_allowed,int(e.headers.get('X-RateLimit-Reset','0')))
            reasons={401:'令牌无效或已过期',403:'检查授权或等待限流解除',404:'检查仓库权限和路径',
                     409:'有并发修改，未覆盖',422:'检查分支与文件版本',429:'请求过多'}
            raise ValueError('GitHub %d · %s'%(e.code,reasons.get(e.code,'请求失败'))) from None
    def check(self):
        info=self.request()
        if info.get('private') is not True or info.get('full_name')!=REPO:
            raise ValueError('目标仓库不匹配或已公开，同步暂停')
    def get(self,name):
        obj=self.request('/contents/'+name+'?ref='+BRANCH,missing=name==VOTES)
        if obj is None: return None,None
        if obj.get('type')!='file' or obj.get('path')!=name or obj.get('encoding')!='base64' or obj['size']>LIMIT:
            raise ValueError('文件超出试验范围')
        return base64.b64decode(obj['content']),obj['sha']
    def put(self,name,data,sha):
        if len(data)>LIMIT: raise ValueError('超过单文件试验上限')
        payload={'message':'Update '+name,'branch':BRANCH,'content':base64.b64encode(data).decode()}
        if sha: payload['sha']=sha
        self.request('/contents/'+name,body=payload)
        self.cache.pop('/contents/'+name+'?ref='+BRANCH,None)
        if self.get(name)[0]!=data: raise ValueError('提交后校验未通过，等待复核')

class DemoRepo:
    def __init__(self,html): self.files={PAGE:html}
    def check(self): pass
    def get(self,name):
        raw=self.files.get(name)
        return raw,digest(raw)
    def put(self,name,data,sha):
        if self.get(name)[1]!=sha: raise ValueError('并发修改')
        self.files[name]=data
        log('② 模拟仓库收到',name)

class Publisher:
    def __init__(self,root,cache,delay=45):
        self.root,self.memo,self.delay=root,cache/'mac.json',delay
        self.state=json.loads(read(self.memo) or b'{}')
        self.candidate=None
    def sync(self,repo):
        # Receive feedback even when a local article is unfinished.
        fb,_=repo.get(VOTES)
        if fb is not None:
            items=votes(fb)
            target=self.root/VOTES
            prev=read(target)
            if prev!=fb:
                if prev is not None and digest(prev)!=self.state.get('feedback'):
                    raise ValueError('Mac 上的 windows.json 有手动编辑，已保留')
                if not votes(prev).keys()<=items.keys(): raise ValueError('远端缺少历史反馈，已暂停替换')
                write(target,fb)
                log('③ Mac 收到反馈，共',len(items),'条 ·',target)
            self.state['feedback']=digest(fb)
        local=read(self.root/PAGE)
        if not local: raise ValueError('找不到本机简报，未上传')
        remote,sha=repo.get(PAGE)
        if local!=remote:
            if digest(remote)!=self.state.get('page',INITIAL):
                raise ValueError('GitHub 简报另有修改，已停止覆盖，请核对版本')
            if self.candidate!=digest(local):
                self.candidate=digest(local)
                self.since=time.monotonic()
                log('检测到修改，等待文件稳定')
            if time.monotonic()-self.since>=self.delay:
                if not articles(remote).keys()<=articles(local).keys():
                    raise ValueError('缺少已有文章，未上传')
                if read(self.root/PAGE)!=local: return
                repo.put(PAGE,local,sha)
                log('Mac → GitHub · 简报已提交并核对')
                self.state['page']=digest(local)
                self.candidate=None
        else:
            self.candidate=None
            self.state['page']=digest(local)
        if read(self.memo)!=encode(self.state): write(self.memo,encode(self.state))

class Reader:
    def __init__(self,cache,demo=False):
        self.cache=cache
        self.demo=demo
        self.queue=cache/'outbox.json'
        self.page=read(cache/'page.html')
        self.index=articles(self.page) if self.page else {}
        self.pending=json.loads(read(self.queue) or b'{}')
        self.data=votes(read(cache/'received.json'))
        self.last_edit=0
        self.status='正在连接'
        self.last_ok=0
        self.session=secrets.token_urlsafe()
    def save(self,item):
        key=item['key']
        row=self.index[key]
        date,ident=key.split('/',1)
        vote=item['vote']
        if vote not in ('up','down'): raise ValueError()
        note=item.get('note','')
        why=item.get('reasons',[])
        if not isinstance(note,str) or len(note)>4000 or not isinstance(why,list) or len(why)>5 or not all(isinstance(v,str) and len(v)<80 for v in why):
            raise ValueError()
        cur={'date':date,'id':ident,'title':row['title'],'tags':row.get('tag',''),
             'vote':vote,'note':note if vote=='down' else '', 'reasons':why if vote=='down' else [],
             'updatedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')}
        before=self.pending.get(key,{}).get('base',self.data.get(key))
        is_new=key not in self.pending
        self.pending[key]={'base':before,'item':cur}
        write(self.queue,encode(self.pending))
        self.last_edit=time.monotonic()
        if is_new: log('① 评价已在本机排队，等待上传')
    def sync(self,repo):
        page,_=repo.get(PAGE)
        with LOCK:
            if self.page!=page:
                index=articles(page)
                if self.index and not self.index.keys()<=index.keys(): raise ValueError('远端缺少历史文章，保留缓存')
                write(self.cache/'page.html',page)
                self.index,self.page=index,page
                log('GitHub → 阅读端 ·',len(index),'篇')
        remote,sha=repo.get(VOTES)
        current=votes(remote)
        with LOCK:
            if not self.data.keys()<=current.keys(): raise ValueError('远端反馈不完整，已保留本地版本')
            batch=dict(self.pending) if time.monotonic()-self.last_edit>=(1 if self.demo else 10) else {}
        for k,p in batch.items():
            if current.get(k) not in (p['base'],p['item']):
                raise ValueError('其他设备改过同一条反馈，保留待发记录')
            current[k]=p['item']
        if batch:
            raw=encode([current[k] for k in sorted(current)])
            if raw!=remote: repo.put(VOTES,raw,sha)
            remote=raw
            log('反馈已提交并核对')
        with LOCK:
            if remote and read(self.cache/'received.json')!=remote: write(self.cache/'received.json',remote)
            self.data=current
            for k,p in batch.items():
                if self.pending.get(k)==p: self.pending.pop(k)
                elif k in self.pending: self.pending[k]['base']=current[k]
            if batch: write(self.queue,encode(self.pending))
            self.status='演示 · 只在本机' if self.demo else 'GitHub 已连接'
            self.last_ok=time.time()

# Only the local reading view receives these additions. The HTML on disk stays portable.
BRIDGE=r"""
const syncLabel=document.querySelector('#fnstate'), syncReload=document.querySelector('#fnnew');
const mirror=()=>{
  const footer=document.querySelector('article #status');
  if(footer && footer.textContent) footer.textContent=syncLabel.textContent;
};
new MutationObserver(mirror).observe(syncLabel,{childList:true,subtree:true,characterData:true});
let writing=Promise.resolve(), unsaved=false, seq=0;
function sendVote(){
  const k=uid(current),v=state[k];
  if(!v?.vote)return;
  const n=++seq;
  const body=JSON.stringify({key:k,vote:v.vote,note:v.note||'',reasons:v.reasons||[]});
  unsaved=true;
  syncLabel.textContent='保存中…';
  writing=writing.then(async()=>{
    const r=await fetch('/vote',{method:'POST',headers:{'Content-Type':'application/json','X-Fieldnotes':fnSession},body});
    if(!r.ok)throw Error();
    if(seq===n){unsaved=false;syncLabel.textContent='本机已保存 · 等待同步'}
  }).catch(()=>{syncLabel.textContent='本机服务不可用 · 请保留页面并导出反馈'});
}
addEventListener('beforeunload',e=>{if(unsaved){e.preventDefault();e.returnValue=true}});
document.addEventListener('click',e=>{if(e.target.matches('#up,#down'))sendVote()});
document.addEventListener('input',e=>{if(e.target.matches('article textarea'))sendVote()});
document.addEventListener('change',e=>{if(e.target.matches('article section input'))sendVote()});
async function refreshStatus(){
 try{
  const res=await fetch('/status',{cache:'no-store',headers:{'X-Fieldnotes':fnSession}});
  if(!res.ok)throw Error();
  const d=await res.json();
  if(!unsaved) syncLabel.textContent=d.status+(d.count?' · '+d.count+' 条待发':d.ok?' · 已同步':'');
  syncReload.hidden=d.version===fnVersion;
 }catch(e){syncLabel.textContent='本机服务已停止 · 启动后重新打开'}
}
syncReload.onclick=()=>location.reload();
refreshStatus();setInterval(refreshStatus,2500);
"""
def render(reader):
    html=reader.page.decode()
    status='<div class=line style="padding:10px 0 0"><small id=fnstate>正在连接</small><button hidden id=fnnew>有新简报 · 点击刷新</button></div>'
    updates=dict(reader.data)
    updates.update({k:p['item'] for k,p in reader.pending.items()})
    value=json.dumps(updates,ensure_ascii=True).replace('<',r'\u003c')
    namespace='fieldnotes-demo-'+reader.session if reader.demo else 'fieldnotes-reader-v1'
    init="""const fnSession='%s',fnVersion='%s';
    const tmp=JSON.parse(localStorage.getItem('%s')||'{}');
    for (const [key,record] of Object.entries(%s)) tmp[key]={...tmp[key],...record};
    localStorage.setItem('%s',JSON.stringify(tmp));
    """%(reader.session,digest(reader.page),namespace,value,namespace)
    html=html.replace('<textarea placeholder=', '<textarea maxlength="4000" placeholder=')
    html=html.replace('</header>','</header>'+status,1).replace("key='fieldnotes-series1-v1'","key='"+namespace+"'",1)
    html=html.replace('localStorage.getItem(key)','sessionStorage.getItem(key)' if reader.demo else 'localStorage.getItem(key)')
    if reader.demo:
        html=html.replace('localStorage.setItem(key','sessionStorage.setItem(key')
        init=init.replace('localStorage','sessionStorage')
    html=html.replace('<script>','<script>\n'+init,1).replace('</script>',BRIDGE+'\n</script>',1)
    return html.encode()

class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def valid(self):
        return self.headers.get('Host')==self.server.address
    def authorized(self):
        return self.valid() and self.headers.get('X-Fieldnotes')==self.server.reader.session
    def respond(self,body,mime='application/json'):
        self.send_response(200)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; img-src data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if not self.valid(): return self.send_error(403)
        reader=self.server.reader
        with LOCK:
            if self.path=='/':
                if not reader.page:
                    return self.respond('<meta http-equiv="refresh" content="12">正在等待简报，请查看终端提示…'.encode(),'text/html')
                body,mime=render(reader),'text/html'
            elif self.path=='/status' and self.authorized():
                body,mime=encode(dict(status=reader.status,count=len(reader.pending),version=digest(reader.page),
                                 ok=time.time()-reader.last_ok<100 and reader.status in ('GitHub 已连接','演示 · 只在本机'))),'application/json'
            else: return self.send_error(404)
        self.respond(body,mime)
    def do_POST(self):
        if not (self.authorized() and self.path=='/vote' and self.headers.get('Origin')=='http://'+self.server.address and self.headers.get_content_type()=='application/json'):
            return self.send_error(403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=32768: raise ValueError()
            data=json.loads(self.rfile.read(n))
            with LOCK: self.server.reader.save(data)
        except (TypeError,ValueError,KeyError,OSError): return self.send_error(400)
        self.respond(b'{}')

def server(reader,port):
    class Local(http.server.ThreadingHTTPServer):
        allow_reuse_address=False
    app=Local(('127.0.0.1',port),Handler)
    app.address='127.0.0.1:'+str(app.server_address[1])
    app.reader=reader
    threading.Thread(target=app.serve_forever,daemon=True).start()
    return app

def sync_loop(mode,repo,root,cache):
    demo=mode=='demo'
    pub=Publisher(root,cache,0 if demo else 45) if mode!='windows' else None
    reader=Reader(cache,demo) if mode!='mac' else None
    app=server(reader,PORT+int(demo)) if reader else None
    first=True
    last=''
    try:
        while True:
            try:
                repo.check()
                if reader: reader.sync(repo)
                if pub: pub.sync(repo)
                if last or first: log('演示已就绪，无网络请求' if demo else '已核对私人仓库，正在同步。关闭窗口即可停止。')
                last=''
            except Exception as exc:
                msg=str(exc) if type(exc)==ValueError else type(exc).__name__+' · 检查网络、格式或目录'
                if msg!=last: log(msg,'· 将重试')
                last=msg
                if reader: reader.status=msg
            if first and app:
                url='http://'+app.address+'/'
                log('阅读地址',url)
                webbrowser.open(url)
            first=False
            time.sleep(2 if demo else 30)
    finally:
        if app:
            app.shutdown()
            app.server_close()

def find_source():
    for folder in (FOLDER,BASE.parent,BASE.parent.parent):
        if (folder/PAGE).is_file(): return folder
    raise ValueError('未找到 Fieldnotes/news_dashboard.html，请检查项目位置')

def main(mode):
    if mode=='demo':
        html=read(find_source()/PAGE)
        articles(html)
        with tempfile.TemporaryDirectory(prefix='Fieldnotes-demo-') as d:
            root=Path(d)
            write(root/PAGE,html)
            log('本机模拟 · 未连接 GitHub，也不会修改正式数据。请点一次评价并观察这里。')
            sync_loop(mode,DemoRepo(html),root,root/'reader')
        return
    if mode not in ('mac','windows'): raise ValueError('使用 mac、windows 或 demo')
    root=find_source() if mode=='mac' else None
    log('准备连接',REPO,BRANCH)
    if root: log('发布',root/PAGE,'· 接收',root/VOTES)
    else: log('从本机阅读页提交的评价和评论会进入私人仓库的版本历史。')
    if not sys.stdin.isatty(): raise ValueError('请在终端中运行')
    token=getpass.getpass('GitHub fine-grained token (hidden): ').strip()
    if not token.startswith('github_pat_') or not token.isascii() or not all(c.isalnum() or c=='_' for c in token):
        raise ValueError('请使用 GitHub 的 fine-grained token')
    repo=GitHub(token)
    try: repo.check()
    except urllib.error.URLError:
        if mode!='windows' or not read(CACHE/'page.html'):
            raise ValueError('无法连接 api.github.com，请检查网络和系统证书')
        log('网络不可用，先显示上次缓存，恢复连接后再同步。')
    sync_loop(mode,repo,root,CACHE)

if __name__=='__main__':
    try: main(sys.argv[1] if len(sys.argv)>1 else 'demo')
    except KeyboardInterrupt: log('已停止')
    except (OSError,ValueError,KeyError,TypeError) as exc:
        log('启动失败',str(exc) if type(exc)==ValueError else type(exc).__name__+' · 请检查网络、文件或端口占用')
        sys.exit(1)
