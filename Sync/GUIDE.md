# Fieldnotes · 第一次试验

一个私人仓库里有两条独立的文件路径。Mac 发布简报，Windows 发布你在阅读页明确点过赞或踩的评价。两台电脑可以错开上线。收到新版简报后，Windows 显示「有新简报 · 点击刷新」，不会打断正在写的评论。

## 第一步，在 Mac 单机演练

打开「桌面 → AI related → Fieldnotes Sync → Sync」，双击 **Demo.command**。从 GitHub 下载的 ZIP 可能不保留可执行权限，可在已审阅且信任的 Sync 文件夹内运行 python3 -B fieldnotes.py demo。程序优先使用 Mac 已有的简报，找不到时尝试仓库内的相邻 Fieldnotes 文件夹。

1. 浏览器会打开本机页面，顶部应有「演示 · 只在本机」。
2. 在文章末尾点 👎，选一个理由并输入一行评论。等几秒。
3. 观察终端中的「① 评价已在本机排队 → ② 模拟仓库收到 → ③ Mac 收到反馈」。改成 👍 后再观察一次，同一篇的条数不会增加。
4. 回到终端按 Control + C 停止。演示使用临时副本，结束会清理临时文件。原文外部链接需要联网，演示同步本身不访问 GitHub。

## 第二步，真实连接

先确认公司允许使用 Python、私人 GitHub 和本机阅读服务。请勿在评价中写入内部资料。阅读页仅监听本机回环地址。

- 每台电脑需要 Python 3.10 或以上。无需 Git 或额外 Python 包。Windows 可先在终端运行 py -3 -V 或 python -V。如果没有，请按公司的安装流程取得 [Python](https://www.python.org/downloads/windows/)。
- 在 GitHub 头像 → Settings → Developer settings → Personal access tokens → Fine-grained tokens 中选择 Generate new token。每台电脑单独创建一个。名称可用 Mac-Fieldnotes、Windows-Fieldnotes。建议有效期 30 天用于试验，Resource owner 选 kkeyumii，Only select repositories 只勾 Market-Fieldnotes，Repository permissions 中 Contents 选 Read and write，其余权限保留默认。生成后直接存入自己的密码管理器。过期或撤销后需重新生成。
- GitHub 的写入授权覆盖这个仓库的内容。只写指定文件是此程序的行为约束。不要把令牌发到聊天、截图、代码或仓库。程序仅在启动时从终端读取令牌，不会把令牌交给阅读网页，也不会主动写入文件。关闭程序后下次启动需要重新输入。
- **Mac** 双击本地 Start Mac.command。检查终端显示的路径确实对应桌面 AI related 中的 Fieldnotes，然后在隐藏输入提示下粘贴 Mac 的令牌并回车。首次会核对当前版本。如发现远端与已知版本不同且本地也不匹配，程序停止覆盖。
- **Windows** 在仓库首页选择 Code → Download ZIP，完全解压后，双击 Sync 目录下的 Start Windows.cmd。在终端粘贴 Windows 的令牌并回车。在自动打开的浏览器页阅读，地址为 http://127.0.0.1:18647/ 。以后可收藏此地址，启动工具之后再访问。直接打开下载的 HTML 不会同步旧浏览器中的反馈。
- **第一次验证** 在 Windows 上对一篇文章做一次真实评价。停止编辑约 10 秒后，下次检查时会建立 Fieldnotes/feedback/windows.json。等页面显示「已同步」，到 GitHub 确认该文件，再看 Mac 终端是否收到反馈。Mac 收到的文件会保存在原有反馈目录，与以前按日期导出的文件并存。下一次正式更新简报时，观察反向的「有新简报」提示。不要为了测试删改正式文章。
- **暂停或退出** 在对应的终端按 Control + C，关闭阅读标签。没有安装登录启动项或系统服务。已在仓库中的文件仍然存在。如需撤销授权，在 GitHub 的 Fine-grained tokens 页面删除相应令牌。

## 运行细节

程序每轮结束后等待 30 秒。Mac 发现修改后等待至少 45 秒并再次比对，通常约 1–2 分钟发布。请用其他文件起草，定稿后再替换正式 HTML。程序会拒绝缺失已有文章或关键反馈结构的页面，但不能判断内容是否完成编辑。评论更新会进入 GitHub 提交历史。编辑会覆盖最新文件中的旧评价，旧提交仍会保留。

| 看到什么 | 如何处理 |
| --- | --- |
| 401、403、404 | 检查令牌期限、仓库、Contents 权限和网络。遇到限流等待恢复。请保留证书验证。 |
| 待发或断网 | Windows 本机保存待发记录，联网后会重试。停止程序后需要重新启动。页面显示「本机服务不可用」时请保留页面，先用 Feedback options 导出备份。 |
| 其他设备改过同一条反馈 | 保留 outbox.json 和仓库文件，核对后人工合并。冲突期间暂停这一批上传。 |
| 简报另有修改 | 先比对两边内容，合并到同一版本。程序不会强推，也不会自动删除文件。 |
| 工具已在运行 | 每端只开一个同步窗口。编辑反馈时只用一个阅读标签。 |

Windows 缓存和待发记录在 %LOCALAPPDATA%\FieldnotesSync\Market-Fieldnotes，包含简报、评价和评论。Mac 版本记录在 ~/Library/Application Support/FieldnotesSync/Market-Fieldnotes。缓存是本地明文文件。移除试验前先检查待发条目，确认无需保留后再按公司规定处理本机缓存和网站数据。试验限制每个文件最多 1,000,000 字节，评论最多 4,000 个字符。

## 以后如何自己扩展

- **新增一期或文章** 沿用现有页面里的 editions 结构。每篇文章保持稳定的日期和 id，原有期次保留。程序会同步整个 HTML。
- **新增目录、项目或另一台写入设备** 默认不会同步。先决定每类文件由谁写、谁读、冲突时保留哪份。新项目使用独立仓库、令牌和缓存。源码顶部的 REPO、PAGE、VOTES 定义了此试验的目标，Publisher 和 Reader 实现两条不同规则。它们会检查 Fieldnotes 的文章和投票格式，其他文件类型需要另写校验与合并逻辑。
- 工具自身不会自动更新。需要新版时先结束运行，重新下载并核对 Sync 目录。保留自己的正式简报和本机待发记录。
