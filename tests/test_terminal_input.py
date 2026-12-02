from __future__ import annotations

from ghostport.ssh.pty_bridge import PtyBridge
from ghostport.ssh.terminal_input import (
    encode_mouse_sgr,
    encode_mouse_x10,
    mouse_button_code,
    normalize_paste_text,
    wrap_bracketed_paste,
)


def test_normalize_paste_single_line_stays_unsubmitted() -> None:
    assert normalize_paste_text("echo hi") == "echo hi"


def test_normalize_paste_multiline_submits_every_line() -> None:
    assert normalize_paste_text("echo 1\necho 2") == "echo 1\recho 2\r"
    assert normalize_paste_text("echo 1\r\necho 2\r\n") == "echo 1\recho 2\r"
    assert normalize_paste_text("echo 1 && echo 2") == "echo 1 && echo 2"


def test_normalize_paste_trailing_newline_submits() -> None:
    assert normalize_paste_text("ls\n") == "ls\r"


def test_wrap_bracketed_paste() -> None:
    assert wrap_bracketed_paste(b"ls\r") == b"\x1b[200~ls\r\x1b[201~"


def test_sgr_mouse_click() -> None:
    press = encode_mouse_sgr(0, 12, 4, press=True)
    release = encode_mouse_sgr(0, 12, 4, press=False)
    assert press == b"\x1b[<0;12;4M"
    assert release == b"\x1b[<0;12;4m"
    assert mouse_button_code("wheel_up") == 64
    x10 = encode_mouse_x10(0, 1, 1)
    assert x10 == bytes([0x1B, 0x5B, 0x4D, 32, 33, 33])


def test_htop_mouse_modes_from_csi() -> None:
    bridge = PtyBridge(cols=80, rows=24, history=50)
    snap = bridge.feed(b"\x1b[?1000h\x1b[?1002h\x1b[?1006h\x1b[?2004h")
    assert snap.mouse_mode == 1002
    assert snap.mouse_sgr is True
    assert snap.bracketed_paste is True
    snap = bridge.feed(b"\x1b[?1000l\x1b[?1002l\x1b[?1006l\x1b[?2004l")
    assert snap.mouse_mode == 0
    assert snap.mouse_sgr is False
    assert snap.bracketed_paste is False
