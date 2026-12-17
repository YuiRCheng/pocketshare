**English** | [简体中文](#简体中文)

# PocketShare

Turn folders and files on your Windows PC into simple links under one share root, then browse them from your phone over LAN or Tailscale via HTTP — only links are created, original files are never moved.

Single exe (~12 MB, built with PyInstaller), no Python required on the target machine.

![screenshot](docs/screenshot-en.png)

## Features

- **One switch per item**: ON = create an NTFS junction (folder) or symbolic link (file) under the share root; OFF = remove the link only, never the original data
- **Built-in HTTP server**: serves the share root on `0.0.0.0:8765` from an in-process thread — click "Start sharing service" to turn it on
- **Auto-detected addresses**: shows your Tailscale IP (if available) and LAN IP, each with a one-click Copy button
- **Any folder or file**: add sources from anywhere; settings dialog lets you change the share root and port (default `%USERPROFILE%\PhoneShare`, port 8765)
- **Search & filter** (All / Shared / Off), theme: follow system / light / dark, English / Chinese UI
- **Safe unshare**: removing a junction or symlink never deletes the target content

## Requirements

- Windows 10 / 11 (x64)
- The prebuilt `PocketShare.exe` needs nothing else; building from source needs Python 3.9+ (with tkinter) and PyInstaller
- Creating a symbolic link for a single file requires administrator rights (the app prompts for UAC automatically); directory junctions do not

## Usage

1. Download `PocketShare.exe` from the repo root and double-click it
2. Click **Start sharing service**
3. Toggle items on in the list, or use **Add Folder** / **Add File** at the bottom
4. On your phone (same Wi-Fi or same Tailnet), open the LAN or Tailscale URL shown at the top

Notes:

- Keep the app open while sharing — the HTTP server lives inside the app and stops when you close it.
- Config is stored at `%APPDATA%\PocketShare\config.json` (`rootDir`, `port`, `sources`, `theme`, `lang`).
- Settings (top right) lets you change the share root folder and the port (1024–65535).

## Security note (important)

The HTTP server has **no authentication** and binds to `0.0.0.0`. Anyone who can reach your PC on the same LAN / Tailnet can list and read everything under the share root. Only use it on networks you trust, and do not share sensitive folders.

## How it works

- Folders are shared with NTFS directory junctions (`mklink /J`), single files with symbolic links (elevated through UAC when needed)
- HTTP is served by Python's `ThreadingHTTPServer` + `SimpleHTTPRequestHandler` in a daemon thread (replaces the old `python -m http.server` subprocess, which does not work in a frozen exe)
- LAN IP: UDP default-route socket trick; Tailscale IP: `tailscale ip -4` CLI, falling back to scanning local `100.64.0.0/10` addresses
- Config: `%APPDATA%\PocketShare\config.json`

## Build from source

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

Requires Python 3.9+ (tkinter included) and PyInstaller (`pip install pyinstaller`). Output: `dist\PocketShare.exe` (onefile, no console window, icons bundled).

## Project layout

```
pocketshare/
├─ app.pyw              # everything: UI, junctions, HTTP server, config
├─ icons/               # UI icons (bundled into the exe)
├─ app.ico
├─ build.ps1            # PyInstaller onefile build
├─ docs/screenshot-en.png
├─ README.md / README.zh-CN.md
└─ LICENSE (MIT)
```

## License

[MIT](LICENSE)

---

## 简体中文

# PocketShare（私链快享）

把 Windows 电脑上的文件夹与文件变成同一个共享根目录下的简单链接，然后用手机通过局域网或 Tailscale 的 HTTP 直接浏览——只创建链接，从不移动原始文件。

单 exe（约 12 MB，PyInstaller 打包），目标机器无需安装 Python。

![screenshot](docs/screenshot.png)

## 功能

- **一项一个开关**：开 = 在共享根目录下创建 NTFS 目录联接（文件夹）或符号链接（文件）；关 = 只删除链接，绝不动原始数据
- **内置 HTTP 服务**：进程内线程在 `0.0.0.0:8765` 提供共享根目录——点「启动共享服务」开启
- **自动识别地址**：显示 Tailscale IP（如有）与局域网 IP，各自带一键复制按钮
- **任意文件夹或文件**：可从任何位置添加来源；设置对话框可改共享根目录与端口（默认 `%USERPROFILE%\PhoneShare`，端口 8765）
- **搜索与筛选**（全部 / 已开启 / 未开启）、主题：跟随系统 / 浅色 / 深色、中英文界面
- **安全取消共享**：移除联接或符号链接永远不会删除目标内容

## 环境要求

- Windows 10 / 11（x64）
- 预编译的 `PocketShare.exe` 不需要任何依赖；从源码构建需要 Python 3.9+（含 tkinter）与 PyInstaller
- 为单个文件创建符号链接需要管理员权限（应用会自动弹 UAC）；目录联接不需要

## 使用

1. 从仓库根目录下载 `PocketShare.exe` 并双击
2. 点击 **启动共享服务**
3. 在列表中打开各项开关，或用底部的 **添加文件夹** / **添加文件**
4. 在手机（同一 Wi-Fi 或同一 Tailnet）打开顶部显示的局域网或 Tailscale 地址

说明：

- 共享期间请保持应用打开——HTTP 服务在应用内运行，关闭后即停止。
- 配置保存在 `%APPDATA%\PocketShare\config.json`（`rootDir`、`port`、`sources`、`theme`、`lang`）。
- 右上角「设置」可改共享根目录与端口（1024–65535）。

## 安全说明（重要）

HTTP 服务**没有任何认证**且绑定 `0.0.0.0`。同一局域网 / Tailnet 内任何能访问你电脑的人都可以列出并读取共享根目录下的全部内容。请只在可信网络中使用，不要共享敏感目录。

## 工作原理

- 文件夹通过 NTFS 目录联接（`mklink /J`）共享，单个文件通过符号链接共享（需要时经 UAC 提权）
- HTTP 由守护线程里的 `ThreadingHTTPServer` + `SimpleHTTPRequestHandler` 提供（取代旧的 `python -m http.server` 子进程，后者在冻结的 exe 里不可用）
- 局域网 IP：UDP 默认路由套接字小技巧；Tailscale IP：`tailscale ip -4` 命令行，失败则扫描本地 `100.64.0.0/10` 地址
- 配置：`%APPDATA%\PocketShare\config.json`

## 从源码构建

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

需要 Python 3.9+（含 tkinter）和 PyInstaller（`pip install pyinstaller`）。产物：`dist\PocketShare.exe`（onefile，无控制台窗口，图标已打包）。

## 项目结构

```
pocketshare/
├─ app.pyw              # 全部内容：界面、联接、HTTP 服务、配置
├─ icons/               # 界面图标（打包进 exe）
├─ app.ico
├─ build.ps1            # PyInstaller onefile 构建
├─ docs/screenshot.png
├─ README.md / README.zh-CN.md
└─ LICENSE (MIT)
```

## 许可证

[MIT](LICENSE)
