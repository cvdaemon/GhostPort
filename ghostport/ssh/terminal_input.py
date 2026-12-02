"""PTY stdin helpers: xterm mouse reports and paste line endings."""

from __future__ import annotations

_MOUSE_PRESS = {1000, 1002, 1003}
_MOUSE_DRAG = {1002, 1003}
_MOUSE_MOVE = {1003}


def normalize_paste_text(text: str) -> str:
    """Turn clipboard text into PTY input.

    Newlines become CR (Enter). A multi-line paste always ends with CR so the
    last command runs. A single line with no trailing newline is inserted as-is.
    """
    if not text:
        return ""
    ended = text.endswith("\n") or text.endswith("\r")
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")
    while lines and lines[-1] == "":
        lines.pop()
        ended = True
    if not lines:
        return ""
    body = "\r".join(lines)
    if len(lines) > 1 or ended:
        return body + "\r"
    return body


def wrap_bracketed_paste(payload: bytes) -> bytes:
    return b"\x1b[200~" + payload + b"\x1b[201~"


def mouse_button_code(
    button: str,
    *,
    motion: bool = False,
    ctrl: bool = False,
    shift: bool = False,
    alt: bool = False,
) -> int:
    codes = {"left": 0, "middle": 1, "right": 2, "wheel_up": 64, "wheel_down": 65}
    value = codes[button]
    if motion:
        value += 32
    if shift:
        value += 4
    if alt:
        value += 8
    if ctrl:
        value += 16
    return value


def encode_mouse_sgr(button: int, col: int, row: int, *, press: bool) -> bytes:
    col = max(1, col)
    row = max(1, row)
    flag = b"M" if press else b"m"
    return b"\x1b[<" + f"{button};{col};{row}".encode("ascii") + flag


def encode_mouse_x10(button: int, col: int, row: int) -> bytes:
    col = min(223, max(1, col))
    row = min(223, max(1, row))
    return bytes([0x1B, 0x5B, 0x4D, 32 + button, 32 + col, 32 + row])


def encode_mouse_report(
    button: int,
    col: int,
    row: int,
    *,
    press: bool,
    sgr: bool,
) -> bytes:
    if sgr:
        return encode_mouse_sgr(button, col, row, press=press)
    if not press:
        button = 3
    return encode_mouse_x10(button, col, row)


def mouse_sends_press(mode: int) -> bool:
    return mode in _MOUSE_PRESS


def mouse_sends_drag(mode: int) -> bool:
    return mode in _MOUSE_DRAG


def mouse_sends_move(mode: int) -> bool:
    return mode in _MOUSE_MOVE
