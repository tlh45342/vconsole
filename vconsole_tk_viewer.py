#!/usr/bin/env python3
"""
VCONSOLE Tkinter viewer.
Version: 0.0.3

Renders daemon screen memory using a persistent Tkinter Canvas grid.
Only changed cells are updated; unchanged daemon revisions are skipped.
Captures keyboard events and sends them to the daemon keyboard channel.

This is the clean viewer: no uptime, key queue, revision, or debug text is
shown in the window chrome. The console surface belongs to the producer.
"""

import argparse
import tkinter as tk

from vconsole_common import (
    VERSION, HOST, PORT, WIDTH, HEIGHT, VGA_COLORS,
    screen_get, keyboard_send_key,
)


class VConsoleViewer:
    def __init__(self, root, host=HOST, port=PORT, scale=16, poll_ms=33):
        self.root = root
        self.host = host
        self.port = port
        self.cell_w = int(scale * 0.70)
        self.cell_h = int(scale * 1.20)
        self.poll_ms = poll_ms

        self.last_revision = None
        self.last_chars = [[None for _ in range(WIDTH)] for _ in range(HEIGHT)]
        self.last_attrs = [[None for _ in range(WIDTH)] for _ in range(HEIGHT)]
        self.offline = False

        self.window_title = "VCONSOLE"
        self.root.title(self.window_title)
        self.root.resizable(False, False)

        self.canvas = tk.Canvas(
            root,
            width=WIDTH * self.cell_w,
            height=HEIGHT * self.cell_h,
            bg=VGA_COLORS[0],
            highlightthickness=0,
            takefocus=True,
        )
        self.canvas.pack(fill="both", expand=False)
        self.canvas.focus_set()

        self.font = ("Consolas", scale)
        self.rects = []
        self.texts = []
        self._build_cells()

        self.root.bind("<KeyPress>", self.on_key)
        self.canvas.bind("<Button-1>", lambda event: self.canvas.focus_set())
        self.poll()

    def _build_cells(self):
        """Create one persistent rectangle and text object per virtual cell."""
        for y in range(HEIGHT):
            rect_row = []
            text_row = []
            for x in range(WIDTH):
                x0 = x * self.cell_w
                y0 = y * self.cell_h
                rect = self.canvas.create_rectangle(
                    x0, y0, x0 + self.cell_w, y0 + self.cell_h,
                    outline=VGA_COLORS[0], fill=VGA_COLORS[0], width=0
                )
                text = self.canvas.create_text(
                    x0 + self.cell_w // 2,
                    y0 + self.cell_h // 2,
                    text=" ",
                    fill=VGA_COLORS[15],
                    font=self.font,
                    anchor="center",
                )
                rect_row.append(rect)
                text_row.append(text)
            self.rects.append(rect_row)
            self.texts.append(text_row)

    def on_key(self, event):
        # Use event.keysym for special keys and event.char for printable keys.
        if event.char and event.char >= " ":
            key = event.char
        else:
            key = f"<{event.keysym}>"
        try:
            keyboard_send_key(key, host=self.host, port=self.port)
        except Exception:
            # Keep the viewer responsive even if the daemon disappeared.
            pass

    def poll(self):
        try:
            snap = screen_get(host=self.host, port=self.port)
            if snap.get("status") == "ok":
                self.offline = False
                self.render_if_changed(snap)
                if self.root.title() != self.window_title:
                    self.root.title(self.window_title)
        except Exception:
            if not self.offline:
                # Keep the viewer visually clean. Offline state can be handled
                # later by a menu/status panel, not by the console surface.
                self.root.title(self.window_title)
                self.offline = True
        self.root.after(self.poll_ms, self.poll)

    def render_if_changed(self, snap):
        revision = snap.get("revision")
        if revision is not None and revision == self.last_revision:
            return

        chars = snap.get("chars") or []
        attrs = snap.get("attrs") or []

        for y in range(min(HEIGHT, len(chars))):
            row = chars[y]
            for x in range(min(WIDTH, len(row))):
                ch = row[x]
                attr = attrs[y][x] if y < len(attrs) and x < len(attrs[y]) else {"fg": 15, "bg": 0}
                fg_num = int(attr.get("fg", 15))
                bg_num = int(attr.get("bg", 0))
                compact_attr = (fg_num, bg_num)

                if self.last_chars[y][x] == ch and self.last_attrs[y][x] == compact_attr:
                    continue

                fg = VGA_COLORS.get(fg_num, VGA_COLORS[15])
                bg = VGA_COLORS.get(bg_num, VGA_COLORS[0])
                self.canvas.itemconfig(self.rects[y][x], fill=bg, outline=bg)
                self.canvas.itemconfig(self.texts[y][x], text=ch, fill=fg)

                self.last_chars[y][x] = ch
                self.last_attrs[y][x] = compact_attr

        self.last_revision = revision


def main():
    parser = argparse.ArgumentParser(description="VCONSOLE Tkinter viewer")
    parser.add_argument("--title", default="VCONSOLE", help="Window title")
    parser.add_argument("--host", default=HOST)
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--scale", type=int, default=16)
    parser.add_argument("--poll-ms", type=int, default=33)
    args = parser.parse_args()

    root = tk.Tk()
    viewer = VConsoleViewer(root, host=args.host, port=args.port, scale=args.scale, poll_ms=args.poll_ms)
    viewer.window_title = args.title
    root.title(args.title)
    root.mainloop()


if __name__ == "__main__":
    main()
