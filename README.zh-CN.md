[English](README.md) | [简体中文](README.zh-CN.md)

# 私链快享 · PocketShare

用 NTFS junction / 符号链接把本机任意文件夹、文件聚合到一个共享根目录下，手机通过局域网或 Tailscale 的 HTTP 地址直接浏览、下载 —— 只建链接，不移动原文件。

单个 exe（约 12 MB，PyInstaller 打包），目标机器不需要安装 Python。

![screenshot](docs/screenshot.png)

## 功能

- **每项一个开关**：开 = 在共享根目录下创建 junction（文件夹）或符号链接（单个文件）；关 = 只删链接，绝不动原文件
- **内置 HTTP 服务**：在程序内线程里把共享根目录发布到 `0.0.0.0:8765`，点「启动共享服务」即开（关闭程序服务随之停止）
- **自动识别地址**：顶部同时显示 Tailscale 地址（装了才有）和局域网地址，一键复制
- **任意位置添加**：底部「添加文件夹 / 添加文件」；右上角「设置」可改共享根目录与端口（默认 `%USERPROFILE%\PhoneShare`、端口 8765）
- **搜索与筛选**（全部 / 已开启 / 未开启）、深/浅色主题、中/英双语
- **安全取消共享**：删除 junction / 符号链接不会删除目标内容

## 运行要求

- Windows 10 / 11（x64）
- 仓库根目录的 `PocketShare.exe` 无需其他依赖；从源码构建需要 Python 3.9+（含 tkinter）和 PyInstaller
- 共享**单个文件**需要创建符号链接，会弹 UAC 自动提权；文件夹 junction 不需要管理员权限

## 使用

1. 下载仓库根目录的 `PocketShare.exe`，双击运行
2. 点「启动共享服务」
3. 在列表里打开对应开关，或用底部「添加文件夹 / 添加文件」加入新内容
4. 手机连同一 Wi-Fi 或同一 Tailnet，打开顶部显示的局域网 / Tailscale 地址即可浏览

注意：

- 共享期间请保持程序开着 —— HTTP 服务在程序进程内，关掉程序服务就停了
- 配置保存在 `%APPDATA%\PocketShare\config.json`（`rootDir`、`port`、`sources`、`theme`、`lang`）
- 右上角「设置」可修改共享根目录和端口（1024–65535）

## 安全说明（重要）

HTTP 服务**没有认证**且绑定 `0.0.0.0`：同一局域网 / Tailnet 上能访问到你电脑的人，都能列出并读取共享根目录下的全部内容。请只在可信网络下使用，不要共享敏感文件夹。

## 工作原理

- 文件夹用 NTFS 目录 junction（`mklink /J`），单个文件用符号链接（需要时通过 UAC 提权创建）
- HTTP 服务改为程序内 `ThreadingHTTPServer` + `SimpleHTTPRequestHandler` 守护线程（原版用 `python -m http.server` 子进程，打包成 exe 后不可用）
- 地址检测：局域网 IP 走 UDP 默认路由 socket；Tailscale IP 先试 `tailscale ip -4`，再退化为扫描本机 `100.64.0.0/10` 地址
- 配置：`%APPDATA%\PocketShare\config.json`

## 从源码构建

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

需要 Python 3.9+（自带 tkinter）和 PyInstaller（`pip install pyinstaller`）。输出 `dist\PocketShare.exe`（单文件、无控制台、图标已内嵌）。

## 文件结构

```
pocketshare/
├─ app.pyw              # 全部代码：界面、junction/符号链接、HTTP 服务、配置
├─ icons/               # 界面图标（打包进 exe）
├─ app.ico
├─ build.ps1            # PyInstaller 单文件构建脚本
├─ docs/screenshot.png
├─ README.md / README.zh-CN.md
└─ LICENSE (MIT)
```

## License

[MIT](LICENSE)
