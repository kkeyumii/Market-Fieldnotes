# Fieldnotes Sync · 双向同步试验

Mac 发布简报，Windows 回传评价。两台电脑都通过这个私人仓库交换文件，可以分别上线。试验期间保持各自的启动窗口打开，关闭窗口就会停止同步。

## 先试一次

1. Mac 上先打开本地的 `Demo.command`。演示用临时副本模拟两台电脑，不连接 GitHub。试着点一下 👎、输入一句话，然后看终端里模拟的接收结果。
2. Windows 上从仓库首页选择 **Code → Download ZIP**，解压后进入 **Sync**。需要 Python 3.10 或更新版本。仅在公司允许的设备上使用。
3. 两台电脑各用一个 [Fine-grained token](https://github.com/settings/personal-access-tokens/new)。只选 **Market-Fieldnotes**，给 **Contents** 读写权限，其他权限保持默认。请将令牌保存在自己的密码管理器里。两个令牌都能修改仓库内容，可分别撤销。不要把令牌发给聊天助手、写入代码或放进仓库。
4. Mac 打开本地的 **Start Mac.command**，Windows 双击 **Start Windows.cmd**。仅在各自的终端提示下输入对应的令牌，输入时不回显。工具只在本次运行期间持有令牌。
5. 在 Windows 自动打开的网页上给一篇新闻点赞。稍等一两分钟，在仓库的 **Fieldnotes → feedback → windows.json** 和 Mac 的对应目录检查这条反馈。普通 HTML 文件仍可离线阅读，但不会回传评论。

## 哪些文件会动

| 文件 | 发布方 | 接收方 |
| --- | --- | --- |
| Fieldnotes/news_dashboard.html | Mac | Windows |
| Fieldnotes/feedback/windows.json | Windows | Mac |

只有上面两条路径参与同步。一个文件只由一边写入。评论和投票会进入私有仓库的提交历史，请勿写入公司机密。直接打开旧 HTML 时的浏览器记录不会自动迁移。先保留原来的反馈导出文件。

排查问题及扩展方法见同目录的 **GUIDE.md**。
