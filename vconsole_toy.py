#!/usr/bin/env python3
"""
VCONSOLE toy producer.
Version: 0.0.2

Draws a primitive CP437/Unicode box into VCONSOLE screen memory and polls keyboard.
"""

import argparse
import time

from vconsole_common import (
    VERSION, WIDTH, HEIGHT,
    BLACK, BLUE, GREEN, CYAN, RED, MAGENTA, YELLOW, WHITE,
    BRIGHT_GREEN, BRIGHT_CYAN, BRIGHT_RED,
    screen_clear, screen_put_text, screen_put_char, screen_fill, keyboard_get_key,
)


def box(x, y, w, h, fg=WHITE, bg=BLUE):
    # Unicode box characters. These are CP437 spirit / modern Unicode rendering.
    tl, tr, bl, br = "┌", "┐", "└", "┘"
    hz, vt = "─", "│"
    screen_put_char(x, y, tl, fg, bg)
    screen_put_char(x + w - 1, y, tr, fg, bg)
    screen_put_char(x, y + h - 1, bl, fg, bg)
    screen_put_char(x + w - 1, y + h - 1, br, fg, bg)
    for xx in range(x + 1, x + w - 1):
        screen_put_char(xx, y, hz, fg, bg)
        screen_put_char(xx, y + h - 1, hz, fg, bg)
    for yy in range(y + 1, y + h - 1):
        screen_put_char(x, yy, vt, fg, bg)
        screen_put_char(x + w - 1, yy, vt, fg, bg)


def draw_demo():
    screen_clear(fg=WHITE, bg=BLACK)
    screen_fill(0, 0, WIDTH, HEIGHT, " ", fg=WHITE, bg=BLUE)
    box(1, 1, 78, 23, fg=YELLOW, bg=BLUE)
    screen_put_text(4, 2, "VCONSOLE 0.0.2 - virtual text-mode hardware", fg=YELLOW, bg=BLUE)
    screen_put_text(4, 4, "Daemon owns: 25x80 CHAR memory + 25x80 ATTR memory + keyboard queue", fg=WHITE, bg=BLUE)
    screen_put_text(4, 6, "Viewer: Tkinter Canvas renderer", fg=BRIGHT_CYAN, bg=BLUE)
    screen_put_text(4, 7, "Producer: this toy program", fg=BRIGHT_GREEN, bg=BLUE)
    screen_put_text(4, 9, "Type in the viewer window. This toy polls GET_KEY and displays keys here.", fg=WHITE, bg=BLUE)
    screen_put_text(4, 11, "Channels now: SYSTEM, SCREEN, KEYBOARD", fg=YELLOW, bg=BLUE)
    screen_put_text(4, 12, "Reserved later: MEMORY, GRAPHICS, SERIAL, MOUSE, USB", fg=WHITE, bg=BLUE)
    screen_put_text(4, 21, "Press Ctrl+C in this terminal to stop the toy producer.", fg=BRIGHT_RED, bg=BLUE)


def main():
    parser = argparse.ArgumentParser(description="VCONSOLE toy producer")
    parser.add_argument("--once", action="store_true", help="draw once and exit")
    args = parser.parse_args()

    draw_demo()
    if args.once:
        return

    screen_put_text(4, 15, "Last key: <none>", fg=WHITE, bg=BLUE)
    counter = 0
    try:
        while True:
            counter += 1
            key_reply = keyboard_get_key()
            key = key_reply.get("key")
            if key is not None:
                screen_fill(14, 15, 40, 1, " ", fg=WHITE, bg=BLUE)
                screen_put_text(14, 15, repr(key), fg=YELLOW, bg=BLUE)
            screen_fill(4, 17, 30, 1, " ", fg=WHITE, bg=BLUE)
            screen_put_text(4, 17, f"Toy heartbeat: {counter}", fg=BRIGHT_GREEN, bg=BLUE)
            time.sleep(0.25)
    except KeyboardInterrupt:
        screen_put_text(4, 19, "Toy producer stopped. Daemon/viewer may keep running.", fg=BRIGHT_RED, bg=BLUE)


if __name__ == "__main__":
    main()
