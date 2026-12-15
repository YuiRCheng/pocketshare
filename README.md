[English](README.md) | [简体中文](README.zh-CN.md)

# PocketShare

Turn folders and files on your Windows PC into simple links under one share root, then browse them from your phone over LAN or Tailscale via HTTP — only links are created, original files are never moved.

Single exe (~12 MB, built with PyInstaller), no Python required on the target machine.

![screenshot](docs/screenshot.png)

## Features

- **One switch per item**: ON = create an NTFS junction (folder) or symbolic link (file) under the share root; OFF = remove the link only, never the original data
- **Built-in HTTP server**: serves the share root on `0.0.0.0:8765` from an in-process thread — click "Start sharing service" to turn it on
- **Auto-detected addresses**: shows your Tailscale IP (if available) and LAN IP, each with a one-click Copy button
- **Any folder or file**: add sources from anywhere; settings dialog lets you change the share root and port (default `%USERPROFILE%\PhoneShare`, port 8765)
- **Search & filter** (All / Shared / Off), dark / light theme, English / Chinese UI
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
├─ docs/screenshot.png
├─ README.md / README.zh-CN.md
└─ LICENSE (MIT)
```

## License

[MIT](LICENSE)
