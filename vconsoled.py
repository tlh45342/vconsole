#!/usr/bin/env python3
"""
VCONSOLE daemon.
Version: 0.0.2

Owns:
- character memory: 25 x 80
- attribute memory: 25 x 80
- keyboard queue

It deliberately does not emit ANSI. It is a memory guardian.
"""

import argparse
import socketserver
import threading
import time
from collections import deque

from vconsole_common import (
    VERSION, HOST, PORT, WIDTH, HEIGHT,
    DEFAULT_FG, DEFAULT_BG,
    clamp_color, normalize_char, send_msg, recv_msg,
)


class ConsoleState:
    def __init__(self, width=WIDTH, height=HEIGHT):
        self.width = width
        self.height = height
        self.lock = threading.RLock()
        self.chars = [[" " for _ in range(width)] for _ in range(height)]
        self.attrs = [[{"fg": DEFAULT_FG, "bg": DEFAULT_BG} for _ in range(width)] for _ in range(height)]
        self.keyboard = deque()
        self.started = time.time()
        self.revision = 0

    def _bump_revision(self):
        self.revision += 1

    def clear(self, fg=DEFAULT_FG, bg=DEFAULT_BG):
        fg = clamp_color(fg, DEFAULT_FG)
        bg = clamp_color(bg, DEFAULT_BG)
        with self.lock:
            for y in range(self.height):
                for x in range(self.width):
                    self.chars[y][x] = " "
                    self.attrs[y][x] = {"fg": fg, "bg": bg}
            self._bump_revision()

    def put_char(self, x, y, ch, fg=DEFAULT_FG, bg=DEFAULT_BG):
        try:
            x = int(x); y = int(y)
        except (TypeError, ValueError):
            return False
        if not (0 <= x < self.width and 0 <= y < self.height):
            return False
        fg = clamp_color(fg, DEFAULT_FG)
        bg = clamp_color(bg, DEFAULT_BG)
        with self.lock:
            new_ch = normalize_char(ch)
            new_attr = {"fg": fg, "bg": bg}
            if self.chars[y][x] != new_ch or self.attrs[y][x] != new_attr:
                self.chars[y][x] = new_ch
                self.attrs[y][x] = new_attr
                self._bump_revision()
        return True

    def put_text(self, x, y, text, fg=DEFAULT_FG, bg=DEFAULT_BG):
        try:
            x = int(x); y = int(y)
        except (TypeError, ValueError):
            return False
        if not (0 <= y < self.height):
            return False
        fg = clamp_color(fg, DEFAULT_FG)
        bg = clamp_color(bg, DEFAULT_BG)
        text = str(text or "")
        changed = False
        with self.lock:
            cx = x
            for ch in text:
                if 0 <= cx < self.width:
                    new_ch = normalize_char(ch)
                    new_attr = {"fg": fg, "bg": bg}
                    if self.chars[y][cx] != new_ch or self.attrs[y][cx] != new_attr:
                        self.chars[y][cx] = new_ch
                        self.attrs[y][cx] = new_attr
                        changed = True
                cx += 1
                if cx >= self.width:
                    break
            if changed:
                self._bump_revision()
        return True

    def fill(self, x, y, w, h, ch=" ", fg=DEFAULT_FG, bg=DEFAULT_BG):
        try:
            x = int(x); y = int(y); w = int(w); h = int(h)
        except (TypeError, ValueError):
            return False
        fg = clamp_color(fg, DEFAULT_FG)
        bg = clamp_color(bg, DEFAULT_BG)
        ch = normalize_char(ch)
        changed = False
        with self.lock:
            for yy in range(y, y + h):
                if not (0 <= yy < self.height):
                    continue
                for xx in range(x, x + w):
                    if not (0 <= xx < self.width):
                        continue
                    new_attr = {"fg": fg, "bg": bg}
                    if self.chars[yy][xx] != ch or self.attrs[yy][xx] != new_attr:
                        self.chars[yy][xx] = ch
                        self.attrs[yy][xx] = new_attr
                        changed = True
            if changed:
                self._bump_revision()
        return True

    def snapshot(self):
        with self.lock:
            return {
                "version": VERSION,
                "width": self.width,
                "height": self.height,
                "revision": self.revision,
                "chars": [row[:] for row in self.chars],
                "attrs": [[cell.copy() for cell in row] for row in self.attrs],
                "keyboard_depth": len(self.keyboard),
                "uptime": round(time.time() - self.started, 3),
            }

    def push_key(self, key):
        with self.lock:
            self.keyboard.append(str(key))

    def pop_key(self):
        with self.lock:
            if self.keyboard:
                return self.keyboard.popleft()
            return None


STATE = ConsoleState()


class VConsoleHandler(socketserver.StreamRequestHandler):
    def handle(self):
        while True:
            try:
                msg = recv_msg(self.rfile)
            except Exception as exc:
                send_msg(self.request, {"status": "error", "error": f"bad json: {exc}"})
                return
            if msg is None:
                return
            if not msg:
                continue
            reply = self.dispatch(msg)
            send_msg(self.request, reply)
            # Producers are usually one-shot. Viewers can reconnect/poll.
            return

    def dispatch(self, msg):
        channel = msg.get("channel", "system")
        op = msg.get("op", "hello")
        session = msg.get("session", "default")

        if channel == "system":
            if op == "hello":
                return {"status": "ok", "version": VERSION, "session": session, "width": WIDTH, "height": HEIGHT}
            if op == "ping":
                return {"status": "ok", "pong": True, "version": VERSION}
            return {"status": "error", "error": f"unknown system op: {op}"}

        if channel == "screen":
            if op == "clear":
                STATE.clear(msg.get("fg", DEFAULT_FG), msg.get("bg", DEFAULT_BG))
                return {"status": "ok"}
            if op == "put_char":
                ok = STATE.put_char(msg.get("x"), msg.get("y"), msg.get("ch", " "), msg.get("fg", DEFAULT_FG), msg.get("bg", DEFAULT_BG))
                return {"status": "ok" if ok else "error", "error": None if ok else "bad coordinates"}
            if op == "put_text":
                ok = STATE.put_text(msg.get("x"), msg.get("y"), msg.get("text", ""), msg.get("fg", DEFAULT_FG), msg.get("bg", DEFAULT_BG))
                return {"status": "ok" if ok else "error", "error": None if ok else "bad coordinates"}
            if op == "fill":
                ok = STATE.fill(msg.get("x"), msg.get("y"), msg.get("w"), msg.get("h"), msg.get("ch", " "), msg.get("fg", DEFAULT_FG), msg.get("bg", DEFAULT_BG))
                return {"status": "ok" if ok else "error", "error": None if ok else "bad rectangle"}
            if op == "get_screen":
                snap = STATE.snapshot()
                snap["status"] = "ok"
                return snap
            return {"status": "error", "error": f"unknown screen op: {op}"}

        if channel == "keyboard":
            if op == "key_event":
                STATE.push_key(msg.get("key", ""))
                return {"status": "ok", "depth": len(STATE.keyboard)}
            if op == "get_key":
                return {"status": "ok", "key": STATE.pop_key()}
            return {"status": "error", "error": f"unknown keyboard op: {op}"}

        return {"status": "error", "error": f"unknown channel: {channel}"}


class ThreadingTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def seed_screen():
    STATE.clear(fg=15, bg=0)
    STATE.put_text(2, 1, "VCONSOLE daemon 0.0.2", fg=14, bg=0)
    STATE.put_text(2, 3, "Waiting for viewer/producer...", fg=10, bg=0)


def main():
    parser = argparse.ArgumentParser(description="VCONSOLE daemon")
    parser.add_argument("--host", default=HOST)
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()

    seed_screen()
    with ThreadingTCPServer((args.host, args.port), VConsoleHandler) as server:
        print(f"VCONSOLE daemon {VERSION} listening on {args.host}:{args.port}")
        print("Ctrl+C to stop.")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nVCONSOLE daemon stopped.")


if __name__ == "__main__":
    main()
