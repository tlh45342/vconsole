#!/usr/bin/env python3
"""
VCONSOLE common definitions.
Version: 0.0.2

The daemon owns virtual text-mode hardware:
- 80x25 character memory
- 80x25 attribute memory
- keyboard queue

Protocol is newline-delimited JSON over TCP.
"""

import json
import socket
from dataclasses import dataclass

VERSION = "0.0.3"
HOST = "192.168.160.73"
PORT = 8765
WIDTH = 80
HEIGHT = 25
DEFAULT_FG = 15
DEFAULT_BG = 0

# VGA-ish 16 color palette. Tkinter accepts these hex strings.
VGA_COLORS = {
    0: "#000000",  # black
    1: "#0000aa",  # blue
    2: "#00aa00",  # green
    3: "#00aaaa",  # cyan
    4: "#aa0000",  # red
    5: "#aa00aa",  # magenta
    6: "#aa5500",  # brown/yellow
    7: "#aaaaaa",  # light gray
    8: "#555555",  # dark gray
    9: "#5555ff",  # bright blue
    10: "#55ff55", # bright green
    11: "#55ffff", # bright cyan
    12: "#ff5555", # bright red
    13: "#ff55ff", # bright magenta
    14: "#ffff55", # bright yellow
    15: "#ffffff", # white
}

# Handy aliases for producer code.
BLACK = 0
BLUE = 1
GREEN = 2
CYAN = 3
RED = 4
MAGENTA = 5
BROWN = 6
LIGHT_GRAY = 7
DARK_GRAY = 8
BRIGHT_BLUE = 9
BRIGHT_GREEN = 10
BRIGHT_CYAN = 11
BRIGHT_RED = 12
BRIGHT_MAGENTA = 13
YELLOW = 14
WHITE = 15


def clamp_color(value, default):
    try:
        value = int(value)
    except (TypeError, ValueError):
        return default
    return value if value in VGA_COLORS else default


def normalize_char(ch):
    if ch is None:
        return " "
    s = str(ch)
    if not s:
        return " "
    return s[0]


def send_msg(sock: socket.socket, msg: dict) -> None:
    data = json.dumps(msg, ensure_ascii=False, separators=(",", ":")) + "\n"
    sock.sendall(data.encode("utf-8"))


def recv_msg(file_obj):
    line = file_obj.readline()
    if not line:
        return None
    if isinstance(line, bytes):
        line = line.decode("utf-8", errors="replace")
    line = line.strip()
    if not line:
        return {}
    return json.loads(line)


def request(msg: dict, host=HOST, port=PORT, timeout=2.0) -> dict:
    """One-shot request helper used by simple producers."""
    with socket.create_connection((host, port), timeout=timeout) as sock:
        f = sock.makefile("r", encoding="utf-8", newline="\n")
        send_msg(sock, msg)
        reply = recv_msg(f)
        return reply or {"status": "error", "error": "no reply"}


def screen_put_text(x, y, text, fg=DEFAULT_FG, bg=DEFAULT_BG, session="default", host=HOST, port=PORT):
    return request({
        "session": session,
        "channel": "screen",
        "op": "put_text",
        "x": x,
        "y": y,
        "text": text,
        "fg": fg,
        "bg": bg,
    }, host=host, port=port)


def screen_put_char(x, y, ch, fg=DEFAULT_FG, bg=DEFAULT_BG, session="default", host=HOST, port=PORT):
    return request({
        "session": session,
        "channel": "screen",
        "op": "put_char",
        "x": x,
        "y": y,
        "ch": ch,
        "fg": fg,
        "bg": bg,
    }, host=host, port=port)


def screen_fill(x, y, w, h, ch=" ", fg=DEFAULT_FG, bg=DEFAULT_BG, session="default", host=HOST, port=PORT):
    return request({
        "session": session,
        "channel": "screen",
        "op": "fill",
        "x": x,
        "y": y,
        "w": w,
        "h": h,
        "ch": ch,
        "fg": fg,
        "bg": bg,
    }, host=host, port=port)


def screen_clear(fg=DEFAULT_FG, bg=DEFAULT_BG, session="default", host=HOST, port=PORT):
    return request({
        "session": session,
        "channel": "screen",
        "op": "clear",
        "fg": fg,
        "bg": bg,
    }, host=host, port=port)


def screen_get(session="default", host=HOST, port=PORT):
    return request({
        "session": session,
        "channel": "screen",
        "op": "get_screen",
    }, host=host, port=port)


def keyboard_get_key(session="default", host=HOST, port=PORT):
    return request({
        "session": session,
        "channel": "keyboard",
        "op": "get_key",
    }, host=host, port=port)


def keyboard_send_key(key, session="default", host=HOST, port=PORT):
    return request({
        "session": session,
        "channel": "keyboard",
        "op": "key_event",
        "key": key,
    }, host=host, port=port)
