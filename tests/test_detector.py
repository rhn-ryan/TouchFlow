"""Tests for touchpad and desktop environment detectors."""

import os
from pathlib import Path
from touch_flow.backend.detector import (
    TouchpadDevice,
    detect_desktop_environment,
    detect_touchpads,
)

SAMPLE_PROC_DEVICES = """
I: Bus=0011 Vendor=0001 Product=0001 Version=ab83
N: Name="AT Translated Set 2 keyboard"
P: Phys=isa0060/serio0/input0
S: Sysfs=/devices/platform/i8042/serio0/input/input0
U: Uniq=
H: Handlers=sysrq kbd event0 
B: PROP=0
B: EV=120013
B: KEY=402000000 3803078f800d001 feffffdfffefffff fffffffffffffffe
B: MSC=10
B: LED=7

I: Bus=0018 Vendor=04f3 Product=307a Version=0100
N: Name="ELAN1203:00 04F3:307A Touchpad"
P: Phys=i2c-ELAN1203:00
S: Sysfs=/devices/pci0000:00/0000:00:15.0/i2c_designware.0/i2c-0/i2c-ELAN1203:00/0018:04F3:307A.0005/input/input16
U: Uniq=
H: Handlers=event11 mouse2 
B: PROP=1
B: EV=1b
B: KEY=e520 30000 0 0 0 0
B: ABS=2e0800000000003
"""


def test_detect_touchpads_mock(tmp_path: Path):
    mock_file = tmp_path / "devices"
    mock_file.write_text(SAMPLE_PROC_DEVICES)

    touchpads = detect_touchpads(mock_file)
    assert len(touchpads) == 1
    tp = touchpads[0]
    assert tp.name == "ELAN1203:00 04F3:307A Touchpad"
    assert tp.vendor == "04f3"
    assert tp.product == "307a"
    assert tp.event_node == "/dev/input/event11"
    assert tp.is_touchpad is True
    assert "pointer_device" in tp.capabilities


def test_detect_touchpads_empty_or_missing(tmp_path: Path):
    missing_file = tmp_path / "nonexistent"
    assert detect_touchpads(missing_file) == []


def test_detect_desktop_environment(monkeypatch):
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "KDE")
    monkeypatch.setenv("XDG_SESSION_DESKTOP", "KDE")
    monkeypatch.setenv("XDG_SESSION_TYPE", "wayland")
    env = detect_desktop_environment()
    assert env.desktop == "KDE"
    assert env.session_type == "wayland"

    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "GNOME")
    monkeypatch.setenv("XDG_SESSION_DESKTOP", "gnome")
    monkeypatch.setenv("XDG_SESSION_TYPE", "x11")
    env_gnome = detect_desktop_environment()
    assert env_gnome.desktop == "GNOME"
    assert env_gnome.session_type == "x11"

    for dt in ["Hyprland", "Sway", "XFCE", "Cinnamon"]:
        monkeypatch.setenv("XDG_CURRENT_DESKTOP", dt)
        monkeypatch.setenv("XDG_SESSION_DESKTOP", dt.lower())
        monkeypatch.setenv("XDG_SESSION_TYPE", "wayland")
        env_other = detect_desktop_environment()
        assert env_other.desktop == dt
