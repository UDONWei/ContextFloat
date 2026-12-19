# ContextFloat | Codex 上下文用量悬浮窗

在 Windows 版 ChatGPT 中使用 Codex 时，随时查看当前对话的 Token 用量、上下文容量、剩余量和压缩次数。切换本地对话时自动跟随，无需 API Key。

**[下载 Windows x64 安装包](https://github.com/UDONWei/ContextFloat/releases/latest/download/ContextFloat-Setup-x64.exe)** · [English](#english) · [构建指南](#从源码构建)

## 快速开始

1. 打开 Windows 版 ChatGPT，进入本地 Codex 对话，等待模型完成一次调用。
2. 双击安装包。程序安装到 %LOCALAPPDATA%\Programs\ContextFloat，创建桌面快捷方式并尝试启动。无需单独安装 Python。安装包未做代码签名，请核对发布页的 SHA-256。
3. 拖动悬浮窗调整位置。右键查看调用详情或设置总量，双击退出。主窗口最小化时悬浮窗隐藏，恢复时重新显示。关闭主窗口约 3 秒后悬浮窗退出，下次打开 ChatGPT 后双击桌面快捷方式启动。
4. 在 Windows 设置的“已安装的应用”中选择 ContextFloat 卸载。位置和各会话自定义容量保留在安装目录的 position.json 和 limits.json，按需自行删除。

## 如何读数

| 项目 | 含义 |
| --- | --- |
| 已用 / 总量 | 最近一次调用的 total_tokens 和本地记录报告的 model_context_window，单位为 Token |
| 剩余 | 统计总量减去已用，最低显示 0。70% 起显示橙色，90% 起显示红色 |
| 已压缩 | 当前对话在本地历史中可查到的 contextCompaction 事件数，历史缺失时可能不完整 |
| 上次输入 / 输出 | 一次模型调用收到和生成的 Token。输入包含历史消息、工具结果等，一条用户消息可能触发多次调用 |
| 输入缓存占比 | cached_input_tokens 除以 input_tokens。已缓存的输入仍占上下文空间 |
| 更新时间 | 最近一条用量事件的本地时间。生成中可能滞后，压缩后要等下一次调用更新 |

右键选择“设置上下文总量”。默认自动跟随上限。想提前收到提醒，可从下拉框选择预留 10%、20%、25% 或 50%，也可自定义正整数。例如上限 258,400，预留 20% 后按 206,720 计算。选择时按当前上限换算成固定值并按会话保存。模型上限下降时显示值受新上限限制。此设置仅改变显示和预警，不修改模型、账户额度或自动压缩策略。

## 兼容性与隐私

独立社区工具，与 OpenAI 无隶属关系。适用于 Windows x64，需有标题为 ChatGPT 的桌面主窗口和本地 Codex 记录。浏览器、手机及普通云端聊天不在支持范围。多窗口情况下按最后记录的本地路由识别，可能与前台标签不同。

程序只读访问当前用户 .codex 下的 .codex-global-state.sqlite、state_5.sqlite、thread_history_1.sqlite 和会话 JSONL，用于解析路由、模型、用量和压缩次数。程序不上传聊天内容，不调用模型。提交问题时请勿附上数据库、日志原文或会话 ID。

- 显示横线时，确认当前是本地对话，等一次调用结束。历史索引建立期间压缩次数可能稍晚出现。
- 无窗口时，确认 ChatGPT 主窗口已打开且未最小化，再启动悬浮窗。客户端更新可能改变窗口标题、路径和数据库格式。
- 读数有差异时，请对照同一时刻的 /status。本工具用最近一次调用估算，不能预测下一次请求的实际可用容量。

## 从源码构建

准备 Windows x64、Python 3.12（含 Tcl/Tk）、.NET Framework 4.x C# 编译器。在项目目录打开 PowerShell 7。

~~~powershell
python -m pip install pyinstaller==6.22.3
python meter6.py
# 退出悬浮窗后生成安装包
./build.ps1
~~~

安装程序源码见 Setup.cs，构建输出为 ContextFloat-Setup-x64.exe。打包使用 PyInstaller，包含 Python、Tcl/Tk 和 SQLite。

## English

**ContextFloat is a local Windows x64 token usage monitor for Codex in ChatGPT Desktop.** The always-on-top overlay shows estimated context window usage, remaining tokens, model, reasoning effort and compaction count. It follows the last recorded local chat. No API key is required.

Open a local Codex chat, run the installer and drag the widget into position. Right-click for details and per-chat display limits. Double-click to quit. Minimize ChatGPT to hide the overlay. After restarting ChatGPT, launch ContextFloat from its desktop shortcut. Uninstall from Windows Settings.

Usage comes from the latest local model call and may lag during generation. The dropdown changes the display threshold only. Local database formats can change. Browser chats and mobile devices are unsupported. No chat data is uploaded by this utility. The installer is unsigned. Verify the release checksum before running it.
