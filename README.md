# vconsole

**Virtual Console Abstraction for VM Implementations**

vconsole is a display and console abstraction layer that decouples virtual machines from their output rendering. It allows T32, x86-vm, and armv7-vm (and any other VM) to emit output without knowing or caring about how that output is displayed.

------

## The Problem vconsole Solves

Traditionally, VMs hardcode their console behavior:

python

```python
# BAD: VM is tightly coupled to output mechanism
print("Hello from VM")  # stdio only
ncurses_render()        # must use ncurses
```

This means:

- Can't use the same VM in CLI, GUI, web browser, or logging contexts
- Display logic pollutes VM code
- Scaling and clustering becomes messy

------

## The vconsole Solution

vconsole **owns virtual text-mode hardware** (80×25 character and attribute memory) and provides a clean protocol.

VMs simply call:

python

```python
from vconsole_common import screen_put_text, screen_put_char

# VM doesn't care how this is displayed
screen_put_text(0, 0, "Booting...", fg=WHITE, bg=BLACK)
screen_put_char(40, 10, "X", fg=BRIGHT_GREEN, bg=BLACK)
```

**Multiple frontends can attach simultaneously:**

- Tkinter GUI viewer
- CLI terminal logger
- HTML5 web viewer (future)
- Recording/playback tools
- Network streaming

------

## Architecture

### The Daemon (vconsoled.py)

Central authority that owns:

- **Character memory:** 80×25 characters
- **Attribute memory:** 80×25 VGA color attributes (16-color palette)
- **Keyboard queue:** Input events from viewers
- **Revision tracking:** Viewers know what changed

Listens on TCP (default: `localhost:8765`).

### The Protocol (vconsole_common.py)

**Newline-delimited JSON over TCP**

Three channels:

- **SYSTEM** — hello, ping, version negotiation
- **SCREEN** — put_char, put_text, fill, clear, get_screen
- **KEYBOARD** — key_event, get_key

Example:

json

```json
{"session": "default", "channel": "screen", "op": "put_text", "x": 0, "y": 0, "text": "Hello", "fg": 15, "bg": 0}
```

### The Viewer (vconsole_tk_viewer.py)

Renders daemon screen memory using Tkinter Canvas.

- Polls every 33ms
- Only redraws changed cells (revision-based optimization)
- Sends keyboard events back to daemon
- Clean, responsive UI

### The Test Producer (vconsole_toy.py)

Example program showing how to use vconsole: draws boxes, handles keyboard input.

------

## How VMs Use vconsole

### 1. Load and Call

python

```python
from vconsole_common import screen_put_text, screen_clear, keyboard_get_key

# Clear screen
screen_clear(fg=15, bg=0)

# Write text
screen_put_text(0, 0, "T32 Boot", fg=14, bg=0)

# Poll for input
key = keyboard_get_key()
if key:
    print(f"Got key: {key}")
```

### 2. Configuration

vconsole reads from `~/.foundry/config`:

ini

```ini
[default]
endpoint = http://localhost:8765
```

VMs automatically connect to the configured endpoint.

### 3. Multiple VMs, Separate Sessions

Each VM session is independent:

python

```python
screen_put_text(0, 0, "T32", session="t32-vm-1")
screen_put_text(0, 0, "x86", session="x86-vm-1")
```

(Session support is reserved for future multi-VM dashboards.)

------

## Quick Start

### Start the Daemon

bash

```bash
python3 vconsoled.py
```

Output:

```
VCONSOLE daemon 0.0.2 listening on localhost:8765
Ctrl+C to stop.
```

### Start the Viewer

bash

```bash
python3 vconsole_tk_viewer.py
```

A window appears with a 80×25 character grid.

### Run the Toy Producer

bash

```bash
python3 vconsole_toy.py
```

Type in the viewer window. See output in real time.

### Docker

bash

```bash
docker compose up -d --build
```

------

## Why This Design?

### VMs Don't Hardcode Display Logic

A VM implementation doesn't need to know about:

- Tkinter, Qt, GTK, or any GUI library
- Terminal ANSI codes
- HTML/CSS
- Network video protocols

**VMs just write to virtual memory. vconsole routes the rest.**

### Viewers Are Pluggable

Today: Tkinter Tomorrow: HTML5 web UI, terminal logger, VNC server, recording tool

**Same VM binary. Different viewer. No VM code changes.**

### Console Abstraction Enables Clustering

When you run multiple T32 nodes, x86 nodes, and armv7 nodes simultaneously:

- Each node has a separate vconsole session
- One dashboard can view all sessions
- No VM changes needed

### Cross-Platform Tested Design

- Works on Linux, macOS, Windows
- No C extensions, no platform-specific code
- Pure Python with standard library

------

## VGA Color Palette

vconsole uses a 16-color VGA palette. Named constants available:

python

```python
from vconsole_common import (
    BLACK, BLUE, GREEN, CYAN, RED, MAGENTA, BROWN, LIGHT_GRAY,
    DARK_GRAY, BRIGHT_BLUE, BRIGHT_GREEN, BRIGHT_CYAN,
    BRIGHT_RED, BRIGHT_MAGENTA, YELLOW, WHITE
)

screen_put_text(0, 0, "Hello", fg=BRIGHT_GREEN, bg=BLACK)
```

------

## Integration with Foundry

**vmctl** uses vconsole to display all VM output:

bash

```bash
vmctl vm start t32-1              # T32 node boots
# Tkinter viewer opens, shows boot sequence
# Keyboard input in viewer sends to T32

vmctl vm start x86-1              # x86 node boots in parallel
# Dashboard shows both sessions side-by-side

vmctl console t32-1               # attach to specific session
vmctl console x86-1               # attach to another
```

------

## Future Directions

-  HTML5 web viewer (WebSocket)
-  Multi-session dashboard
-  Screen recording/playback
-  VNC bridge
-  Pixel-mode graphics channel
-  Mouse input support

------

## License

Same as Foundry project.

------

## Version

**0.0.3**

------

## Author

Thomas Hamilton

------

## Key Takeaway

**vconsole is the console abstraction layer that allows T32, x86-vm, and armv7-vm to run identically on CLI, GUI, web, or any future frontend without any VM code changes.**

It's a platform feature, not a toy. Build on it.