# ContextFloat 1.1.0 · 分档调整上下文窗口

[下载 Windows x64 安装包](https://github.com/UDONWei/ContextFloat/releases/download/v1.1.0/ContextFloat-Setup-x64.exe) · [使用说明 / Guide](https://github.com/UDONWei/ContextFloat#readme)

- 右键打开“设置上下文总量”，同一菜单可选择“仅显示”或“全局窗口”。
- 自动读取本机模型目录，显示当前会话容量、可选窗口和预计有效容量。可按档位升降，无需直接选最大值。
- 修改全局窗口前会请求确认并备份 config.toml。安装和升级本身不会修改 Codex 配置。卸载不会撤销已确认的全局设置。
- 兼容字符串形式的本地路由记录。非本地页面没有可用读数时显示横线。

**Upgrade** · Run the unsigned Windows x64 installer over the previous version. The new dropdown separates display-only thresholds from global Codex window sizes. Global changes require confirmation and create a local backup. Check the next chat for the effective capacity. Verify the installer using SHA256SUMS.txt.

# ContextFloat 1.0.0

Windows x64 · Codex / ChatGPT Desktop

- 自动跟随本地会话，显示 Token 使用百分比、容量、剩余量、模型、推理强度、更新时间和压缩次数。
- 右键可查看最近一次调用的输入、输出和缓存占比。总量下拉菜单提供自动、四种预留比例和自定义值。
- 窗口位置与自定义值只保存在本机。安装包内置运行环境，支持从 Windows 设置卸载。

## 验证安装包

在下载目录运行以下命令，核对结果与 SHA256SUMS.txt 一致。

~~~powershell
Get-FileHash .\ContextFloat-Setup-x64.exe -Algorithm SHA256
~~~

## 反馈问题

请提供 Windows 版本、桌面客户端版本、复现步骤和预期结果。请对截图中的聊天内容、用户目录和会话 ID 打码。
