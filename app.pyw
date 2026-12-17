#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
私链快享 · PocketShare
用 junction / 符号链接把本机文件夹聚合成一个共享根目录，手机通过局域网或 Tailscale
的 HTTP 地址直接浏览（仅管理链接，不移动原文件）。
"""
import base64
import ctypes
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
import tkinter.font as tkfont
import winreg
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from tkinter import filedialog, messagebox

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def resource_dir():
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return base
    return os.path.dirname(os.path.abspath(__file__))


def default_share_dir():
    return os.path.join(os.path.expanduser("~"), "PhoneShare")


PHONE_SHARE = default_share_dir()
CONFIG_DIR = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "PocketShare")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
ICON_DIR = os.path.join(resource_dir(), "icons")

PORT = 8765
PYTHONW = sys.executable


def apply_config(cfg):
    """Apply rootDir / port from config to module globals (with safe defaults)."""
    global PHONE_SHARE, PORT
    root = cfg.get("rootDir") or default_share_dir()
    try:
        root = os.path.normpath(os.path.expanduser(str(root)))
    except Exception:
        root = default_share_dir()
    if root:
        PHONE_SHARE = root
    try:
        port = int(cfg.get("port") or 8765)
    except (TypeError, ValueError):
        port = 8765
    if not (1024 <= port <= 65535):
        port = 8765
    PORT = port


def detect_lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.settimeout(0.3)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
        finally:
            s.close()
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        pass
    return ""


def detect_tailscale_ip():
    try:
        r = subprocess.run(
            ["tailscale", "ip", "-4"], capture_output=True, text=True, timeout=2,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if r.returncode == 0:
            for line in r.stdout.splitlines():
                ip = line.strip()
                if ip:
                    return ip
    except Exception:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            parts = ip.split(".")
            if len(parts) == 4 and parts[0] == "100":
                try:
                    second = int(parts[1])
                except ValueError:
                    continue
                if 64 <= second <= 127:
                    return ip
    except OSError:
        pass
    return ""

IS_DARK = False
IS_EN = False

BG = "#f5f7fa"
CARD = "#ffffff"
BG_SUBTLE = "#f8fafc"
BG_HOVER = "#f1f5f9"
BG_SELECTED = "#eef2ff"
LINE = "#e2e8f0"
LINE_STRONG = "#cbd5e1"
T1 = "#0f172a"
T2 = "#475569"
T3 = "#94a3b8"
ACCENT = "#4f46e5"
ACCENT_DK = "#4338ca"
ACCENT_SOFT = "#eef2ff"
SUCCESS_BG = "#dcfce7"
SUCCESS_FG = "#15803d"
DANGER = "#b91c1c"
DANGER_SOFT = "#fee2e2"
FONT = "Microsoft YaHei UI"

_icons = {}


def T(zh, en):
    return en if IS_EN else zh


def detect_system_dark():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            val, _ = winreg.QueryValueEx(k, "AppsUseLightTheme")
            return int(val) == 0
    except Exception:
        return False


def set_theme(dark):
    global IS_DARK, BG, CARD, BG_SUBTLE, BG_HOVER, BG_SELECTED, LINE, LINE_STRONG
    global T1, T2, T3, ACCENT, ACCENT_DK, ACCENT_SOFT, SUCCESS_BG, SUCCESS_FG, DANGER, DANGER_SOFT
    IS_DARK = bool(dark)
    if IS_DARK:
        BG = "#0f172a"
        CARD = "#1e293b"
        BG_SUBTLE = "#263347"
        BG_HOVER = "#334155"
        BG_SELECTED = "#312e81"
        LINE = "#334155"
        LINE_STRONG = "#475569"
        T1 = "#f8fafc"
        T2 = "#cbd5e1"
        T3 = "#94a3b8"
        ACCENT = "#6366f1"
        ACCENT_DK = "#4f46e5"
        ACCENT_SOFT = "#312e81"
        SUCCESS_BG = "#14532d"
        SUCCESS_FG = "#86efac"
        DANGER = "#fca5a5"
        DANGER_SOFT = "#7f1d1d"
    else:
        BG = "#f5f7fa"
        CARD = "#ffffff"
        BG_SUBTLE = "#f8fafc"
        BG_HOVER = "#f1f5f9"
        BG_SELECTED = "#eef2ff"
        LINE = "#e2e8f0"
        LINE_STRONG = "#cbd5e1"
        T1 = "#0f172a"
        T2 = "#475569"
        T3 = "#94a3b8"
        ACCENT = "#4f46e5"
        ACCENT_DK = "#4338ca"
        ACCENT_SOFT = "#eef2ff"
        SUCCESS_BG = "#dcfce7"
        SUCCESS_FG = "#15803d"
        DANGER = "#b91c1c"
        DANGER_SOFT = "#fee2e2"


def apply_window_frame(win):
    try:
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id()) or win.winfo_id()
        pref = ctypes.c_int(2)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(pref), ctypes.sizeof(pref))
        dark = ctypes.c_int(1 if IS_DARK else 0)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), ctypes.sizeof(dark))
    except Exception:
        pass


def load_config():
    try:
        with open(CONFIG_FILE, encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict):
            data.setdefault("sources", [])
            return data
    except (OSError, ValueError):
        pass
    return {"sources": []}


def save_config(cfg):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(CONFIG_FILE, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, ensure_ascii=False, indent=2)


def is_junction(path):
    try:
        return os.path.isjunction(path)
    except AttributeError:
        try:
            subprocess.run(["fsutil", "reparsepoint", "query", path],
                           capture_output=True, check=True)
            return True
        except Exception:
            return False


def junction_target(path):
    try:
        return os.path.realpath(path)
    except OSError:
        return ""


def list_shared():
    """返回 {名称: (完整路径, 目标)}，包含目录 junction 与文件符号链接。"""
    result = {}
    try:
        with os.scandir(PHONE_SHARE) as it:
            for e in it:
                if is_junction(e.path) or os.path.islink(e.path):
                    result[e.name] = (e.path, junction_target(e.path))
    except OSError:
        pass
    return result


def make_junction(link, target):
    if os.path.lexists(link):
        return False, T("同名项已存在", "Item with same name already exists")
    try:
        subprocess.run(["cmd", "/c", "mklink", "/J", link, target],
                       capture_output=True, check=True, shell=False)
        return True, ""
    except subprocess.CalledProcessError as e:
        msg = e.stderr.decode("gbk", "ignore").strip() or T("创建链接失败", "Failed to create junction")
        return False, msg
    except OSError as e:
        return False, str(e)


def _run_elevated(ps):
    """以管理员权限静默执行一段 PowerShell，返回 (成功, stderr)。"""
    enc = base64.b64encode(ps.encode("utf-16-le")).decode("ascii")
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-EncodedCommand", enc],
            capture_output=True, timeout=90)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, str(e)
    return r.returncode == 0, r.stderr.decode("gbk", "ignore").strip()


def make_file_link(link, target):
    """为共享单个文件创建符号链接；普通权限不行时自动提权。"""
    if os.path.lexists(link):
        return False, T("同名项已存在", "Item with same name already exists")
    try:
        os.symlink(target, link)
        return True, ""
    except OSError:
        pass
    bat = os.path.join(tempfile.gettempdir(), "phoneshare_symlink.bat")
    log = bat + ".log"
    try:
        with open(bat, "w", encoding="mbcs") as fh:
            fh.write("@echo off\r\n")
            fh.write(f'mklink "{link}" "{target}" > "{log}" 2>&1\r\n')
    except OSError as e:
        return False, str(e)
    ps = (f"$p = Start-Process -FilePath cmd.exe -ArgumentList '/c','{bat}' "
          "-Verb RunAs -WindowStyle Hidden -Wait -PassThru; exit $p.ExitCode")
    ok, err = _run_elevated(ps)
    if ok and os.path.lexists(link):
        return True, ""
    try:
        with open(log, encoding="gbk", errors="ignore") as fh:
            msg = fh.read().strip()
    except OSError:
        msg = ""
    return False, msg or err or T("创建符号链接失败", "Failed to create symlink")


def remove_link(link):
    try:
        if is_junction(link):
            os.rmdir(link)
            return True, ""
        if os.path.islink(link):
            os.remove(link)
            return True, ""
        return False, T("不是共享链接，已跳过", "Not a share link, skipped")
    except OSError as e:
        return False, str(e)


def port_open(port=None):
    """TCP 通并且 HTTP 有响应才算服务正常。"""
    if port is None:
        port = PORT
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.6) as s:
            s.sendall(b"HEAD / HTTP/1.0\r\n\r\n")
            data = s.recv(16)
            return b"HTTP" in data
    except OSError:
        return False


class ShareHandler(SimpleHTTPRequestHandler):
    """Static file handler serving the current share root (read at request time)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=PHONE_SHARE, **kwargs)

    def log_message(self, *args):
        pass


def draw_pill_rect(canvas, x1, y1, x2, y2, fill, outline=None):
    h = y2 - y1
    r = h / 2.0
    out = outline if outline else fill
    canvas.create_oval(x1, y1, x1 + h, y2, fill=fill, outline=out)
    canvas.create_oval(x2 - h, y1, x2, y2, fill=fill, outline=out)
    canvas.create_rectangle(x1 + r, y1, x2 - r, y2, fill=fill, outline=fill)


class Toggle(tk.Canvas):
    def __init__(self, master, on, command, scale=1.0, bg=None, **kw):
        self.scale = scale
        w = int(round(42 * scale))
        h = int(round(22 * scale))
        super().__init__(master, width=w, height=h, bg=bg or CARD,
                         highlightthickness=0, bd=0, cursor="hand2", **kw)
        self.w = w
        self.h = h
        self.on = on
        self.command = command
        self.bind("<Button-1>", self._click)
        self._draw()

    def set_bg(self, bg):
        self.configure(bg=bg)

    def _draw(self):
        self.delete("all")
        track = ACCENT if self.on else LINE_STRONG
        pad = max(1, int(round(1 * self.scale)))
        draw_pill_rect(self, pad, pad, self.w - pad, self.h - pad, fill=track)
        knob_pad = max(2, int(round(3 * self.scale)))
        d = self.h - knob_pad * 2
        kx = (self.w - knob_pad - d) if self.on else knob_pad
        self.create_oval(kx, knob_pad, kx + d, knob_pad + d, fill="white", outline="white")

    def _click(self, _):
        self.on = not self.on
        self._draw()
        if self.command:
            self.command(self.on)


class Pill(tk.Canvas):
    """圆角胶囊状态标签（DPI 自适应）。"""

    def __init__(self, master, text="", fill=None, fg=None, bg=None, scale=1.0):
        self.scale = scale
        h = int(round(26 * scale))
        super().__init__(master, bg=bg or CARD, highlightthickness=0, bd=0, height=h)
        self.h = h
        self.text = text
        self.fill = fill or ACCENT_SOFT
        self.fg = fg or (T1 if IS_DARK else ACCENT_DK)
        self._font = tkfont.Font(family=FONT, size=9, weight="bold")
        self.set(text, self.fill, self.fg)

    def set(self, text, fill=None, fg=None):
        if fill is not None:
            self.fill = fill
        if fg is not None:
            self.fg = fg
        self.text = text
        self.delete("all")
        if not text:
            self.configure(width=1, height=self.h)
            return
        w = self._font.measure(text) + int(round(24 * self.scale))
        h = self.h
        self.configure(width=w, height=h)
        draw_pill_rect(self, 0, 0, w, h, fill=self.fill)
        self.create_text(w / 2, h / 2, text=text, fill=self.fg, font=self._font)


class VectorGlyph(tk.Canvas):
    """矢量图标徽章（DPI 缩放清晰）。"""

    def __init__(self, master, kind, size=34, scale=1.0, bg=None):
        px = int(round(size * scale))
        super().__init__(master, width=px, height=px, bg=bg or CARD, highlightthickness=0, bd=0)
        self.kind = kind
        self.px = px
        self.scale = scale
        self._draw()

    def set_bg(self, bg):
        self.configure(bg=bg)

    def _draw(self):
        self.delete("all")
        s = self.px
        if self.kind == "app":
            r = max(4, int(round(8 * self.scale)))
            self.create_rectangle(r, 0, s - r, s, fill=ACCENT, outline="")
            self.create_rectangle(0, r, s, s - r, fill=ACCENT, outline="")
            self.create_oval(0, 0, r * 2, r * 2, fill=ACCENT, outline="")
            self.create_oval(s - r * 2, 0, s, r * 2, fill=ACCENT, outline="")
            self.create_oval(0, s - r * 2, r * 2, s, fill=ACCENT, outline="")
            self.create_oval(s - r * 2, s - r * 2, s, s, fill=ACCENT, outline="")
            lw = max(2, int(round(2.2 * self.scale)))
            m = int(round(9 * self.scale))
            self.create_rectangle(m + 2, m + int(6 * self.scale), s - m - 2, s - m + 2, outline="white", width=lw)
            self.create_line(s // 2, m + int(10 * self.scale), s // 2, m - 1, fill="white", width=lw)
            self.create_line(s // 2 - int(5 * self.scale), m + int(4 * self.scale), s // 2, m - 1, fill="white", width=lw)
            self.create_line(s // 2 + int(5 * self.scale), m + int(4 * self.scale), s // 2, m - 1, fill="white", width=lw)
        elif self.kind == "folder":
            self.create_oval(1, 1, s - 1, s - 1, fill=ACCENT_SOFT, outline="")
            p = int(round(8 * self.scale))
            fg = "white" if IS_DARK else ACCENT
            self.create_polygon(
                p, p + int(3 * self.scale),
                p + int(6 * self.scale), p + int(3 * self.scale),
                p + int(8 * self.scale), p + int(6 * self.scale),
                s - p, p + int(6 * self.scale),
                s - p, s - p - int(2 * self.scale),
                p, s - p - int(2 * self.scale),
                fill=fg, outline=""
            )
        else:
            self.create_oval(1, 1, s - 1, s - 1, fill=BG_HOVER, outline="")
            p = int(round(9 * self.scale))
            fold = int(round(5 * self.scale))
            self.create_polygon(
                p, p - 1,
                s - p - fold, p - 1,
                s - p, p - 1 + fold,
                s - p, s - p + 1,
                p, s - p + 1,
                fill=T2, outline=""
            )


class Row(tk.Frame):
    def __init__(self, master, name, target, shared, toggle_cb, open_cb, tag,
                 is_dir=True, scale=1.0):
        super().__init__(master, bg=CARD)
        self.tag = tag
        self.scale = scale
        px = lambda v: int(round(v * scale))

        body = tk.Frame(self, bg=CARD)
        body.pack(fill="x", padx=px(14), pady=px(10))

        self.glyph = VectorGlyph(body, "folder" if is_dir else "file", size=34, scale=scale, bg=CARD)
        self.glyph.pack(side="left", padx=(0, px(12)))

        text_col = tk.Frame(body, bg=CARD)
        text_col.pack(side="left", fill="both", expand=True)

        top_line = tk.Frame(text_col, bg=CARD)
        top_line.pack(fill="x")

        self.nm = tk.Label(top_line, text=name, bg=CARD, fg=T1,
                           font=(FONT, 10, "bold"), anchor="w")
        self.nm.pack(side="left")

        badge_text = T("已共享", "Shared") if shared else T("未开启", "Off")
        badge_bg = SUCCESS_BG if shared else BG_HOVER
        badge_fg = SUCCESS_FG if shared else T3
        self.badge = tk.Label(top_line, text=badge_text, bg=badge_bg, fg=badge_fg,
                              font=(FONT, 7, "bold"), padx=px(6), pady=px(1))
        self.badge.pack(side="left", padx=(px(8), 0))

        path = target if len(target) <= 58 else "…" + target[-55:]
        self.sub = tk.Label(text_col, text=path, bg=CARD, fg=T3,
                            font=(FONT, 8), anchor="w")
        self.sub.pack(fill="x", pady=(px(2), 0))

        self.switch = Toggle(body, shared, toggle_cb, scale=scale, bg=CARD)
        self.switch.pack(side="right", padx=(px(12), 0))

        self.sep = tk.Frame(self, bg=LINE, height=1)
        self.sep.pack(fill="x", padx=px(14))

        hover_targets = (self, body, text_col, top_line, self.glyph, self.nm, self.sub)
        for w in hover_targets:
            w.bind("<Button-1>", lambda e: open_cb())
            w.bind("<Enter>", lambda e: self._set_hover(True))
            w.bind("<Leave>", lambda e: self._set_hover(False))
            w.configure(cursor="hand2")

        self._hover_containers = (self, body, text_col, top_line, self.nm, self.sub)

    def _set_hover(self, on):
        bg = BG_SUBTLE if on else CARD
        for w in self._hover_containers:
            w.configure(bg=bg)
        self.glyph.set_bg(bg)
        self.switch.set_bg(bg)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        try:
            self.scale = max(1.0, self.winfo_fpixels("1i") / 96.0)
        except Exception:
            self.scale = 1.0

        self.cfg = load_config()
        apply_config(self.cfg)
        try:
            os.makedirs(PHONE_SHARE, exist_ok=True)
        except OSError:
            pass
        self._http_srv = None
        self._url_labels = {}
        theme_pref = self.cfg.get("theme", "auto")
        if theme_pref == "dark":
            set_theme(True)
        elif theme_pref == "light":
            set_theme(False)
        else:
            set_theme(detect_system_dark())

        global IS_EN
        IS_EN = (self.cfg.get("lang", "zh") == "en")

        self.title(T("私链快享 · PocketShare", "PocketShare"))
        self.configure(bg=BG)
        w, h = self.S(780), self.S(670)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw - w)//2}+{max(0, (sh - h)//2 - self.S(24))}")
        self.minsize(self.S(660), self.S(540))

        try:
            app_icon = tk.PhotoImage(file=os.path.join(ICON_DIR, "app-128.png"))
            sub = max(1, int(round(4 / self.scale)))
            self._app_icon = app_icon.subsample(sub, sub) if sub > 1 else app_icon
            self.iconphoto(True, self._app_icon)
        except Exception:
            self._app_icon = None

        self.rows = []
        self.filter_mode = 0
        self._build()
        self.refresh()
        apply_window_frame(self)

    def S(self, px):
        return int(round(px * self.scale))

    def _toggle_theme(self):
        order = ("auto", "light", "dark")
        cur = self.cfg.get("theme", "auto")
        if cur not in order:
            cur = "auto"
        nxt = order[(order.index(cur) + 1) % len(order)]
        self.cfg["theme"] = nxt
        if nxt == "dark":
            set_theme(True)
        elif nxt == "light":
            set_theme(False)
        else:
            set_theme(detect_system_dark())
        save_config(self.cfg)
        self._rebuild_ui()

    def _toggle_lang(self):
        global IS_EN
        IS_EN = not IS_EN
        self.cfg["lang"] = "en" if IS_EN else "zh"
        save_config(self.cfg)
        self._rebuild_ui()

    def _rebuild_ui(self):
        self.title(T("私链快享 · PocketShare", "PocketShare"))
        self.configure(bg=BG)
        for child in self.winfo_children():
            child.destroy()
        self._url_labels = {}
        self._build()
        self.refresh()
        apply_window_frame(self)

    # ---------- UI ----------
    def _build(self):
        # === 0. HEADER CARD ===
        head = tk.Frame(self, bg=CARD)
        head.pack(fill="x")

        head_inner = tk.Frame(head, bg=CARD)
        head_inner.pack(fill="x", padx=self.S(20), pady=(self.S(14), self.S(12)))

        top = tk.Frame(head_inner, bg=CARD)
        top.pack(fill="x")

        self.logo = VectorGlyph(top, "app", size=40, scale=self.scale, bg=CARD)
        self.logo.pack(side="left", anchor="n")

        box = tk.Frame(top, bg=CARD)
        box.pack(side="left", padx=(self.S(12), 0), anchor="n")

        title_row = tk.Frame(box, bg=CARD)
        title_row.pack(anchor="w")
        tk.Label(title_row, text=T("私链快享 · PocketShare", "PocketShare"), bg=CARD, fg=T1,
                 font=(FONT, 14, "bold")).pack(side="left")
        tk.Label(title_row, text=T("手机快传", "Phone Share"), bg=ACCENT_SOFT, fg="white" if IS_DARK else ACCENT,
                 font=(FONT, 8, "bold"), padx=self.S(7), pady=self.S(2)).pack(side="left", padx=(self.S(8), 0))

        tk.Label(box, text=T("开启开关后，手机可通过下方私有链接或局域网地址直接浏览（仅创建链接，不移动原文件）",
                             "Toggle items on to browse from your phone via private link or LAN (symlinks only)."),
                 bg=CARD, fg=T2, font=(FONT, 8)).pack(anchor="w", pady=(self.S(2), 0))

        right_head = tk.Frame(top, bg=CARD)
        right_head.pack(side="right", anchor="n")

        lang_btn = tk.Button(
            right_head, text="中文" if IS_EN else "EN",
            bg=CARD, fg=T1, activebackground=BG_HOVER, bd=0, cursor="hand2",
            font=(FONT, 8, "bold"), padx=self.S(9), pady=self.S(3),
            highlightbackground=LINE_STRONG, highlightthickness=1,
            command=self._toggle_lang)
        lang_btn.pack(side="right", padx=(self.S(6), 0), pady=(self.S(2), 0))

        settings_btn = tk.Button(
            right_head, text=T("设置", "Settings"),
            bg=CARD, fg=T1, activebackground=BG_HOVER, bd=0, cursor="hand2",
            font=(FONT, 8), padx=self.S(9), pady=self.S(3),
            highlightbackground=LINE_STRONG, highlightthickness=1,
            command=self._open_settings)
        settings_btn.pack(side="right", padx=(self.S(6), 0), pady=(self.S(2), 0))

        _cur_theme = self.cfg.get("theme", "auto")
        if _cur_theme == "dark":
            theme_txt = T("🌙 深色", "🌙 Dark")
        elif _cur_theme == "light":
            theme_txt = T("☀ 浅色", "☀ Light")
        else:
            theme_txt = T("🌓 跟随系统", "🌓 Auto")
        theme_btn = tk.Button(
            right_head, text=theme_txt,
            bg=CARD, fg=T1, activebackground=BG_HOVER, bd=0, cursor="hand2",
            font=(FONT, 8), padx=self.S(9), pady=self.S(3),
            highlightbackground=LINE_STRONG, highlightthickness=1,
            command=self._toggle_theme)
        theme_btn.pack(side="right", padx=(self.S(8), 0), pady=(self.S(2), 0))

        self.pill = Pill(right_head, bg=CARD, scale=self.scale)
        self.pill.pack(side="right", pady=(self.S(2), 0))

        status = tk.Frame(head_inner, bg=CARD)
        status.pack(fill="x", pady=(self.S(10), 0))
        self.svc_hint = tk.Label(status, text="", bg=CARD, fg=T2, font=(FONT, 9))
        self.svc_hint.pack(side="left")
        self.start_btn = self._flat_btn(status, T("启动共享服务", "Start Service"), self.start_service, primary=True)
        self.start_btn.pack(side="right")

        tk.Frame(head, bg=LINE, height=1).pack(fill="x")

        # === 1. ADDRESS CARD ===
        card = tk.Frame(self, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        card.pack(fill="x", padx=self.S(18), pady=(self.S(12), self.S(8)))
        self._url_line(card, "tailscale", "Tailscale", 0, first=True)
        tk.Frame(card, bg=LINE, height=1).grid(row=1, column=0, sticky="ew", padx=self.S(14))
        self._url_line(card, "lan", T("局域网", "LAN"), 2, first=False)

        # === 2. SEARCH & FILTER TOOLBAR ===
        toolbar = tk.Frame(self, bg=BG)
        toolbar.pack(fill="x", padx=self.S(18), pady=(self.S(2), self.S(8)))

        search_box_wrap = tk.Frame(toolbar, bg=CARD, highlightbackground=LINE_STRONG, highlightthickness=1)
        search_box_wrap.pack(side="left")

        tk.Label(search_box_wrap, text="🔍", bg=CARD, fg=T3, font=("Segoe UI Emoji", 9)).pack(
            side="left", padx=(self.S(8), self.S(2)), pady=self.S(4))

        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(
            search_box_wrap, textvariable=self.search_var, bg=CARD, fg=T3,
            font=(FONT, 9), bd=0, highlightthickness=0, width=22, insertbackground=T1)
        self.search_entry.insert(0, T("搜索名称或路径…", "Search name or path…"))
        self.search_entry.pack(side="left", padx=(0, self.S(4)), pady=self.S(5))
        self._has_placeholder = True

        self.btn_clear_search = tk.Button(
            search_box_wrap, text="×", bg=CARD, fg=T2, bd=0, cursor="hand2",
            font=(FONT, 9, "bold"), activebackground=BG_HOVER,
            command=self._clear_search)

        self.search_entry.bind("<FocusIn>", self._on_search_focus_in)
        self.search_entry.bind("<FocusOut>", self._on_search_focus_out)
        self.search_var.trace_add("write", lambda *_: self._on_search_changed())

        filter_wrap = tk.Frame(toolbar, bg=BG)
        filter_wrap.pack(side="left", padx=(self.S(12), 0))
        self._filter_btns = []
        for idx, label in enumerate((T("全部", "All"), T("已开启", "Shared"), T("未开启", "Off"))):
            b = tk.Button(
                filter_wrap, text=label, font=(FONT, 8), bd=0, cursor="hand2",
                padx=self.S(12), pady=self.S(5),
                command=lambda m=idx: self._set_filter(m))
            b.pack(side="left", padx=(0, self.S(6)))
            self._filter_btns.append(b)
        self._update_filter_styles()

        # === 3. LIST CARD ===
        listwrap = tk.Frame(self, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        listwrap.pack(fill="both", expand=True, padx=self.S(18), pady=(0, self.S(10)))

        self.canvas = tk.Canvas(listwrap, bg=CARD, highlightthickness=0)
        self.scroll = tk.Scrollbar(listwrap, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=CARD)
        self.inner.bind("<Configure>",
                        lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self._list_item = self.canvas.create_window((0, 0), window=self.inner, anchor="nw", width=self.S(700))
        self.canvas.bind("<Configure>", self._on_canvas_resize)
        self.canvas.configure(yscrollcommand=self.scroll.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scroll.pack(side="right", fill="y")
        self.canvas.bind_all("<MouseWheel>", self._on_wheel)

        # === 4. FOOTER BAR ===
        foot_wrap = tk.Frame(self, bg=CARD)
        foot_wrap.pack(fill="x", side="bottom")
        tk.Frame(foot_wrap, bg=LINE, height=1).pack(fill="x")

        foot = tk.Frame(foot_wrap, bg=CARD)
        foot.pack(fill="x", padx=self.S(18), pady=self.S(10))

        self._flat_btn(foot, T("+ 添加文件夹", "+ Add Folder"), self.add_folder, primary=True).pack(side="left", padx=(0, self.S(8)))
        self._flat_btn(foot, T("+ 添加文件", "+ Add File"), self.add_file).pack(side="left", padx=(0, self.S(8)))
        self._flat_btn(foot, T("打开共享目录", "Open Share Dir"), lambda: os.startfile(PHONE_SHARE)).pack(side="left", padx=(0, self.S(8)))
        self._flat_btn(foot, T("刷新", "Refresh"), self.refresh).pack(side="left")

        self.hint = tk.Label(foot, text="", bg=CARD, fg=T3, font=(FONT, 8))
        self.hint.pack(side="right")

    def _flat_btn(self, parent, text, cmd, primary=False):
        if primary:
            kw = dict(bg=ACCENT, fg="white", activebackground=ACCENT_DK,
                      activeforeground="white", bd=0, padx=self.S(14), pady=self.S(6))
        else:
            kw = dict(bg=CARD, fg=T1, activebackground=BG_HOVER, activeforeground=T1,
                      bd=0, padx=self.S(12), pady=self.S(6),
                      highlightbackground=LINE_STRONG, highlightthickness=1)
        b = tk.Button(parent, text=text, font=(FONT, 9), cursor="hand2", command=cmd, **kw)
        return b

    def _url_line(self, parent, key, tag, row_idx, first=False):
        row = tk.Frame(parent, bg=CARD)
        row.grid(row=row_idx, column=0, sticky="ew", padx=self.S(14),
                 pady=(self.S(10) if first else self.S(8), self.S(8) if first else self.S(10)))
        parent.grid_columnconfigure(0, weight=1)

        tag_lbl = tk.Label(row, text=tag, bg=ACCENT_SOFT, fg="white" if IS_DARK else ACCENT,
                           font=(FONT, 8, "bold"), width=8, pady=self.S(2))
        tag_lbl.pack(side="left", padx=(0, self.S(10)))

        link = tk.Label(row, text="http://—", bg=CARD, fg="#818cf8" if IS_DARK else ACCENT,
                        font=(FONT, 10, "bold"), anchor="w", cursor="hand2")
        link.pack(side="left")
        link.bind("<Button-1>", lambda e, lbl=link: self.copy(lbl.cget("text")))

        copy_btn = tk.Button(
            row, text=T("复制地址", "Copy"), bg=BG_SUBTLE, fg=T2, activebackground=ACCENT_SOFT,
            activeforeground=T1, bd=0, padx=self.S(10), pady=self.S(3),
            font=(FONT, 8), cursor="hand2", highlightbackground=LINE, highlightthickness=1,
            command=lambda lbl=link: self.copy(lbl.cget("text")))
        copy_btn.pack(side="right")
        self._url_labels[key] = link

    def _update_urls(self):
        lan = detect_lan_ip()
        ts = detect_tailscale_ip()
        if "tailscale" in self._url_labels:
            self._url_labels["tailscale"].config(
                text=("http://%s:%d" % (ts, PORT)) if ts else T("未检测到 Tailscale", "Tailscale not detected"))
        if "lan" in self._url_labels:
            self._url_labels["lan"].config(
                text=("http://%s:%d" % (lan, PORT)) if lan else T("未检测到局域网地址", "No LAN address"))

    def _on_search_focus_in(self, _):
        if self._has_placeholder:
            self._has_placeholder = False
            self.search_entry.delete(0, "end")
            self.search_entry.configure(fg=T1)

    def _on_search_focus_out(self, _):
        if not self.search_var.get().strip():
            self._has_placeholder = True
            self.search_entry.delete(0, "end")
            self.search_entry.configure(fg=T3)
            self.search_entry.insert(0, T("搜索名称或路径…", "Search name or path…"))

    def _clear_search(self):
        self._has_placeholder = False
        self.search_entry.configure(fg=T1)
        self.search_entry.delete(0, "end")
        self.search_entry.focus_set()

    def _on_search_changed(self):
        if self._has_placeholder:
            return
        q = self.search_var.get().strip()
        if q:
            self.btn_clear_search.pack(side="right", padx=(0, self.S(4)))
        else:
            self.btn_clear_search.pack_forget()
        self._render_rows()

    def _set_filter(self, mode):
        self.filter_mode = mode
        self._update_filter_styles()
        self._render_rows()

    def _update_filter_styles(self):
        for idx, b in enumerate(self._filter_btns):
            if idx == self.filter_mode:
                b.configure(bg=ACCENT_SOFT, fg="white" if IS_DARK else ACCENT, font=(FONT, 8, "bold"),
                            highlightbackground=ACCENT if IS_DARK else "#c7d2fe", highlightthickness=1)
            else:
                b.configure(bg=CARD, fg=T2, font=(FONT, 8),
                            highlightbackground=LINE, highlightthickness=1)

    # ---------- data ----------
    def snapshot(self):
        shared = list_shared()
        shared_targets = {os.path.normcase(t): (n, p) for n, (p, t) in shared.items()}

        candidates = []
        seen = set()
        share_root = os.path.normcase(PHONE_SHARE)
        for p in self.cfg.get("sources", []):
            if os.path.exists(p):
                np = os.path.normcase(p)
                if np not in seen and not np.startswith(share_root + os.sep):
                    candidates.append((os.path.basename(p.rstrip("\\")) or p, p,
                                       os.path.isdir(p)))
                    seen.add(np)

        rows = []
        for name, p, is_dir in candidates:
            tgt = shared_targets.get(os.path.normcase(p))
            rows.append({
                "name": tgt[0] if tgt else name,
                "target": p,
                "shared": bool(tgt),
                "link": tgt[1] if tgt else os.path.join(PHONE_SHARE, name),
                "external": False,
                "is_dir": is_dir,
            })
        cand_targets = {os.path.normcase(p) for _, p, _ in candidates}
        for name, (link, target) in shared.items():
            if os.path.normcase(target) not in cand_targets and os.path.normcase(link) not in cand_targets:
                rows.append({
                    "name": name,
                    "target": target or T("(未知)", "(Unknown)"),
                    "shared": True,
                    "link": link,
                    "external": True,
                    "is_dir": os.path.isdir(target) if target else False,
                })
        rows.sort(key=lambda r: not r["shared"])
        return rows

    def _render_rows(self):
        for w in self.inner.winfo_children():
            w.destroy()
        q = "" if self._has_placeholder else self.search_var.get().strip().lower()
        shown = 0
        for r in self.rows:
            if self.filter_mode == 1 and not r["shared"]:
                continue
            if self.filter_mode == 2 and r["shared"]:
                continue
            if q and (q not in r["name"].lower() and q not in r["target"].lower()):
                continue
            Row(self.inner, r["name"], r["target"], r["shared"],
                toggle_cb=lambda on, rr=r: self._toggle(rr, on),
                open_cb=lambda rr=r: self._open(rr),
                tag=r["name"], is_dir=r["is_dir"], scale=self.scale).pack(fill="x")
            shown += 1
        if shown == 0:
            empty = tk.Label(self.inner, text=T("没有符合条件的共享项", "No matching shared items"), bg=CARD, fg=T3,
                             font=(FONT, 9), pady=self.S(36))
            empty.pack(fill="x")
        self.canvas.yview_moveto(0)

    def refresh(self):
        self.rows = self.snapshot()
        self._render_rows()
        self._update_status()
        self._update_urls()
        cnt = sum(1 for r in self.rows if r["shared"])
        self.hint.config(text=T(f"已共享 {cnt} 项 · 仅管理链接", f"{cnt} shared · symlinks only"))

    def _update_status(self):
        ok = port_open()
        if ok:
            self.pill.set(T("●  服务运行中", "●  Running"), SUCCESS_BG, SUCCESS_FG)
            self.start_btn.pack_forget()
            self.svc_hint.config(text=T("HTTP 服务已就绪，手机端可正常访问", "HTTP server ready for mobile access"))
        else:
            self.pill.set(T("●  服务未运行", "●  Stopped"), DANGER_SOFT, DANGER)
            self.start_btn.pack(side="right")
            self.svc_hint.config(text=T("服务未启动，手机暂时无法访问", "Service stopped; mobile access unavailable"))

    # ---------- actions ----------
    def _toggle(self, row, on):
        if on:
            target = row["target"]
            link = os.path.join(PHONE_SHARE, row["name"])
            if row["is_dir"]:
                ok, err = make_junction(link, target)
            else:
                ok, err = make_file_link(link, target)
            if not ok:
                messagebox.showerror(T("无法共享", "Share Failed"), err, parent=self)
                self.refresh()
                return
        else:
            ok, err = remove_link(row["link"])
            if not ok:
                messagebox.showerror(T("无法取消", "Unshare Failed"), err, parent=self)
                self.refresh()
                return
        self.after(150, self.refresh)

    def _open(self, row):
        target = row["target"]
        if target and target not in ("(未知)", "(Unknown)") and os.path.exists(target):
            os.startfile(target)

    def _register_source(self, p):
        p = os.path.normpath(p)
        if os.path.normcase(p).startswith(os.path.normcase(PHONE_SHARE)):
            messagebox.showinfo(T("提示", "Notice"), T("这个位置已经在共享目录里了。", "This location is already inside the share directory."), parent=self)
            return
        srcs = self.cfg.setdefault("sources", [])
        if p not in srcs:
            srcs.append(p)
            save_config(self.cfg)
        name = os.path.basename(p.rstrip("\\")) or "share"
        link = os.path.join(PHONE_SHARE, name)
        if not os.path.lexists(link):
            if os.path.isdir(p):
                ok, err = make_junction(link, p)
            else:
                ok, err = make_file_link(link, p)
            if not ok:
                messagebox.showerror(T("无法共享", "Share Failed"), err, parent=self)
        self.refresh()

    def add_folder(self):
        p = filedialog.askdirectory(parent=self, title=T("选择要共享的文件夹", "Select Folder to Share"))
        if p:
            self._register_source(p)

    def add_file(self):
        p = filedialog.askopenfilename(parent=self, title=T("选择要共享的文件", "Select File to Share"))
        if p:
            self._register_source(p)

    def start_service(self):
        if port_open():
            self.refresh()
            return
        try:
            srv = ThreadingHTTPServer(("0.0.0.0", PORT), ShareHandler)
        except OSError as e:
            messagebox.showerror(T("启动失败", "Start Failed"), str(e), parent=self)
            return
        srv.daemon_threads = True
        self._http_srv = srv
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.after(300, self.refresh)

    def _open_settings(self):
        dlg = tk.Toplevel(self)
        dlg.title(T("设置", "Settings"))
        dlg.configure(bg=BG)
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()
        w, h = self.S(540), self.S(240)
        x = self.winfo_rootx() + (self.winfo_width() - w) // 2
        y = self.winfo_rooty() + (self.winfo_height() - h) // 2
        dlg.geometry("%dx%d+%d+%d" % (w, h, max(0, x), max(0, y)))

        tk.Label(dlg, text=T("共享根目录", "Share root folder"), bg=BG, fg=T2,
                 font=(FONT, 9)).pack(anchor="w", padx=self.S(20), pady=(self.S(18), self.S(4)))
        row1 = tk.Frame(dlg, bg=BG)
        row1.pack(fill="x", padx=self.S(20))
        root_var = tk.StringVar(value=PHONE_SHARE)
        entry_root = tk.Entry(row1, textvariable=root_var, bg=CARD, fg=T1, insertbackground=T1,
                              relief="flat", highlightbackground=LINE_STRONG,
                              highlightthickness=1, font=(FONT, 9))
        entry_root.pack(side="left", fill="x", expand=True, ipady=self.S(5))

        def browse():
            p = filedialog.askdirectory(parent=dlg, initialdir=PHONE_SHARE,
                                        title=T("选择共享根目录", "Select share root folder"))
            if p:
                root_var.set(p)

        self._flat_btn(row1, T("浏览…", "Browse…"), browse).pack(side="left", padx=(self.S(8), 0))

        tk.Label(dlg, text=T("端口（1024–65535）", "Port (1024–65535)"), bg=BG, fg=T2,
                 font=(FONT, 9)).pack(anchor="w", padx=self.S(20), pady=(self.S(14), self.S(4)))
        port_var = tk.StringVar(value=str(PORT))
        entry_port = tk.Entry(dlg, textvariable=port_var, bg=CARD, fg=T1, insertbackground=T1,
                              relief="flat", highlightbackground=LINE_STRONG,
                              highlightthickness=1, font=(FONT, 9))
        entry_port.pack(anchor="w", padx=self.S(20), ipady=self.S(5), width=self.S(120))
        entry_port.pack_configure(anchor="w")

        btn_row = tk.Frame(dlg, bg=BG)
        btn_row.pack(fill="x", padx=self.S(20), pady=(self.S(18), 0))

        def save():
            root = root_var.get().strip()
            if not root:
                messagebox.showerror(T("无法保存", "Cannot save"),
                                     T("共享根目录不能为空。", "Share root cannot be empty."), parent=dlg)
                return
            try:
                new_port = int(port_var.get().strip())
            except ValueError:
                new_port = -1
            if not (1024 <= new_port <= 65535):
                messagebox.showerror(T("无法保存", "Cannot save"),
                                     T("端口需要是 1024–65535 之间的数字。", "Port must be a number between 1024 and 65535."), parent=dlg)
                return
            root = os.path.normpath(os.path.expanduser(root))
            try:
                os.makedirs(root, exist_ok=True)
            except OSError as e:
                messagebox.showerror(T("无法保存", "Cannot save"), str(e), parent=dlg)
                return
            port_changed = (new_port != PORT)
            self.cfg["rootDir"] = root
            self.cfg["port"] = new_port
            save_config(self.cfg)
            apply_config(self.cfg)
            if port_changed and self._http_srv is not None:
                try:
                    self._http_srv.shutdown()
                    self._http_srv.server_close()
                except Exception:
                    pass
                self._http_srv = None
            dlg.destroy()
            self.refresh()
            self._update_status()

        self._flat_btn(btn_row, T("保存", "Save"), save, primary=True).pack(side="right")
        self._flat_btn(btn_row, T("取消", "Cancel"), dlg.destroy).pack(side="right", padx=(0, self.S(8)))

    def copy(self, text):
        self.clipboard_clear()
        self.clipboard_append(text)
        self.hint.config(text=T(f"已复制 {text}", f"Copied {text}"))
        cnt = sum(1 for r in self.rows if r["shared"])
        self.after(1600, lambda: self.hint.config(
            text=T(f"已共享 {cnt} 项 · 仅管理链接", f"{cnt} shared · symlinks only")))

    def _on_canvas_resize(self, event):
        self.canvas.itemconfigure(self._list_item, width=max(self.S(200), event.width))

    def _on_wheel(self, event):
        self.canvas.yview_scroll(int(-event.delta / 120), "units")


if __name__ == "__main__":
    App().mainloop()
