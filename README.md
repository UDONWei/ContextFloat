# ContextFloat | Codex 上下文用量悬浮窗

在 Windows 版 ChatGPT 中使用 Codex 时，随时查看当前对话的 Token 用量、上下文容量、剩余量和压缩次数，按档位调整上下文窗口。切换本地对话时自动跟随，无需 API Key。

**[下载 Windows x64 安装包](https://github.com/UDONWei/ContextFloat/releases/latest/download/ContextFloat-Setup-x64.exe)** · [English](#english) · [构建指南](#从源码构建)

## 快速开始

1. 打开 Windows 版 ChatGPT，进入本地 Codex 对话，等待模型完成一次调用。
2. 双击安装包。程序安装到 %LOCALAPPDATA%\Programs\ContextFloat，创建桌面快捷方式。首次安装时选择是否随 ChatGPT 启动。无需单独安装 Python。安装包未做代码签名，请核对发布页的 SHA-256。
3. 拖动悬浮窗调整位置。右键查看调用详情或设置总量，双击退出。主窗口最小化时悬浮窗隐藏，恢复时重新显示。关闭主窗口约 3 秒后悬浮窗退出。
4. 在 Windows 设置的“已安装的应用”中选择 ContextFloat 卸载。位置和各会话自定义容量保留在安装目录的 position.json 和 limits.json，按需自行删除。

## 随 ChatGPT 启动

右键悬浮窗，点击 **随 ChatGPT 启动** 切换。前面的勾表示已开启。这个选项控制悬浮窗，不会替你打开 ChatGPT。

| 选择 | 行为 |
| --- | --- |
| 开启 | 立即启动本地监听程序。以后登录 Windows 时，当前用户的启动文件夹会启动 FollowChatGPT.exe。它每秒检查一次 ChatGPT 主窗口，窗口出现时启动悬浮窗。 |
| 关闭 | 移除联动快捷方式，监听程序约一秒内退出。当前悬浮窗继续运行。以后先打开 ChatGPT，再双击桌面的 ContextFloat。 |
| 仅本次退出 | 双击悬浮窗或右键退出，不改开关。开启联动时，下次重新打开 ChatGPT 主窗口会再次出现。 |

**升级与卸载** · 运行新安装包覆盖旧版，保留开关状态。未设置过联动的旧版本会在升级时询问。卸载会停止监听并删除本程序创建的启动项。监听程序只检查窗口及自身启动项，不读取聊天记录。

**排查** · 如果 Windows 已禁用启动项，请在任务管理器的“启动应用”中检查 ContextFloat。桌面快捷方式始终可用于手动启动。开关变灰时，确认安装目录中存在 FollowChatGPT.exe，必要时重新安装。

## 如何读数

| 项目 | 含义 |
| --- | --- |
| 已用 / 总量 | 最近一次调用的 total_tokens 和本地记录报告的 model_context_window，单位为 Token |
| 剩余 | 统计总量减去已用，最低显示 0。70% 起显示橙色，90% 起显示红色 |
| 已压缩 | 当前对话在本地历史中可查到的 contextCompaction 事件数，历史缺失时可能不完整 |
| 上次输入 / 输出 | 一次模型调用收到和生成的 Token。输入包含历史消息、工具结果等，一条用户消息可能触发多次调用 |
| 输入缓存占比 | cached_input_tokens 除以 input_tokens。已缓存的输入仍占上下文空间 |
| 更新时间 | 最近一条用量事件的本地时间。生成中可能滞后，压缩后要等下一次调用更新 |

## 设置上下文窗口

右键打开 **设置上下文总量**。先看顶部“当前对话上限”，再按用途选档。已经打开的对话可能沿用旧容量。

| 你想做什么 | 下拉选项 | 影响范围 |
| --- | --- | --- |
| 查看当前实际用量 | 仅显示 · 自动跟随上限 | 当前对话的悬浮窗 |
| 提前预警 | 仅显示 · 预留 10%、20%、25%、50% 或自定义 | 按当前上限换算为固定值，保存在本机 |
| 逐步提高或降低模型窗口 | 全局窗口 · 选定档位并确认 | 修改 Codex 用户配置，可能影响其他会话 |

例如，某模型默认窗口 272,000，最大窗口 872,000，有效比例 95%。如果想先试中档，可选择 500,000，预计可用 475,000 Token。下表仅为示例，实际档位取决于本机模型目录。

| 窗口 Token | 272,000 | 400,000 | 500,000 | 600,000 | 700,000 | 800,000 | 872,000 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 预计可用 | 258,400 | 380,000 | 475,000 | 570,000 | 665,000 | 760,000 | 828,400 |

**生效与回退** · 全局选项从 models_cache.json 读取当前模型的默认值、最大值和有效比例。只有当前模型匹配 config.toml 中的默认模型且能解析容量时才提供。确认后程序先在用户目录的 .codex 文件夹保存 config.before-context-时间戳.toml，再写入 model_context_window。请在新对话完成一次调用后核对报告值。若仍未变化，可重启客户端再检查。实际可用量受客户端和服务端限制。

选择“全局窗口”中的默认值可以回到模型默认档位。要精确恢复之前的配置，请对照备份还原这一项，保留其他后续修改。菜单中的“恢复自动容量”只取消当前对话的显示阈值。若已设置显示预警，调高全局窗口后仍保留原预警值。

**升级** · 运行新版安装包覆盖旧版即可。窗口位置和预警设置会保留。安装、升级和卸载都不会改变 Codex 全局窗口。备份可能含私人配置，请勿公开上传。

## 兼容性与隐私

独立社区工具，与 OpenAI 无隶属关系。适用于 Windows x64，需有标题为 ChatGPT 的桌面主窗口和本地 Codex 记录。浏览器、手机及普通云端聊天不在支持范围。多窗口情况下按最后记录的本地路由识别，可能与前台标签不同。

仅在确认调整全局档位时写入 Codex 配置和备份。日常监测只读访问当前用户 .codex 下的 .codex-global-state.sqlite、state_5.sqlite、thread_history_1.sqlite 和会话 JSONL，用于解析路由、模型、用量和压缩次数。程序不上传聊天内容，不调用模型。提交问题时请勿附上数据库、日志原文或会话 ID。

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

安装程序源码见 Setup.cs，联动程序见 FollowChatGPT.cs。仅运行 Python 脚本时需将编译好的 FollowChatGPT.exe 放在脚本旁，并使用提供 pythonw.exe 的 Python 环境才能开启联动，构建输出为 ContextFloat-Setup-x64.exe。打包使用 PyInstaller，包含 Python、Tcl/Tk 和 SQLite。

## English

**ContextFloat is a local Windows x64 token usage monitor for Codex in ChatGPT Desktop.** The always-on-top overlay shows estimated context window usage, remaining tokens, model, reasoning effort and compaction count. It follows the last recorded local chat. No API key is required.

Open a local Codex chat, run the installer and drag the widget into position. Right-click for details and per-chat display limits. Double-click to quit. Minimize ChatGPT to hide the overlay. Choose automatic startup during installation, or toggle 随 ChatGPT 启动 from the right-click menu. When checked, a local watcher runs at Windows sign-in and starts the widget when the ChatGPT window appears. It never starts ChatGPT itself. Uncheck to remove the startup shortcut and stop the watcher. You can still launch the widget from the desktop shortcut. Uninstall from Windows Settings.

Usage comes from the latest local model call and may lag during generation. Choose 仅显示 for per-chat display thresholds or 全局窗口 for a global Codex window size. Global changes require a matching default model, confirmation and a local config.toml backup. The effective capacity is an estimate until a new chat reports usage. Uninstalling does not revert the global setting. Local database formats can change. Browser chats and mobile devices are unsupported. No chat data is uploaded by this utility. The installer is unsigned. Verify the release checksum before running it.
