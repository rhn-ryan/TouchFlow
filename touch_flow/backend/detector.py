"""Hardware touchpad and desktop environment detection engine."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional


@dataclass
class TouchpadDevice:
    """Represents a detected touchpad device."""

    name: str
    vendor: str = ""
    product: str = ""
    bus: str = ""
    sysfs_path: str = ""
    event_node: str = ""
    is_touchpad: bool = True
    capabilities: List[str] = field(default_factory=list)


@dataclass
class DesktopEnvironment:
    """Represents the active desktop and compositor environment."""

    desktop: str
    session_type: str  # "wayland", "x11", "unknown"
    compositor: str = ""
    has_kwin_dbus: bool = False
    has_inputactions_kwin: bool = False
    details: str = ""


def detect_touchpads(devices_file: Path | str = "/proc/bus/input/devices") -> List[TouchpadDevice]:
    """Parse /proc/bus/input/devices to find all physical and virtual touchpads."""
    devices_path = Path(devices_file)
    if not devices_path.exists():
        return []

    try:
        content = devices_path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return []

    touchpads: List[TouchpadDevice] = []
    # Blocks in /proc/bus/input/devices are separated by blank lines
    blocks = content.strip().split("\n\n")

    for block in blocks:
        lines = block.splitlines()
        info: dict[str, str] = {}
        handlers = ""

        for line in lines:
            line = line.strip()
            if line.startswith("I:"):
                # I: Bus=0018 Vendor=04f3 Product=307a Version=0100
                for match in re.finditer(r"([A-Za-z]+)=([0-9a-fA-F]+)", line):
                    info[match.group(1).lower()] = match.group(2)
            elif line.startswith("N: Name="):
                info["name"] = line[len("N: Name="):].strip('"')
            elif line.startswith("S: Sysfs="):
                info["sysfs"] = line[len("S: Sysfs="):].strip()
            elif line.startswith("H: Handlers="):
                handlers = line[len("H: Handlers="):].strip()

        name = info.get("name", "")
        # Identify touchpad
        is_tp = False
        lower_name = name.lower()
        if "touchpad" in lower_name or "trackpad" in lower_name or "synaptics" in lower_name:
            is_tp = True
        elif "elan" in lower_name or "alps" in lower_name:
            if "mouse" in handlers.lower() or "event" in handlers.lower():
                is_tp = True

        if is_tp and name:
            # Extract event handler (e.g. event11)
            event_match = re.search(r"\b(event\d+)\b", handlers)
            event_node = f"/dev/input/{event_match.group(1)}" if event_match else ""

            caps = []
            if "PROP=1" in block or "PROP=5" in block:
                caps.append("pointer_device")

            touchpads.append(
                TouchpadDevice(
                    name=name,
                    vendor=info.get("vendor", ""),
                    product=info.get("product", ""),
                    bus=info.get("bus", ""),
                    sysfs_path=info.get("sysfs", ""),
                    event_node=event_node,
                    is_touchpad=True,
                    capabilities=caps,
                )
            )

    return touchpads


def detect_desktop_environment() -> DesktopEnvironment:
    """Detect current desktop environment, session type, and available gesture engines."""
    xdg_desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").strip()
    session_type = os.environ.get("XDG_SESSION_TYPE", "unknown").lower()
    session_desktop = os.environ.get("XDG_SESSION_DESKTOP", "").strip()

    # Determine standard desktop name
    desktop = "Unknown"
    lower_xdg = xdg_desktop.lower()
    lower_session = session_desktop.lower()
    combined = f"{lower_xdg}:{lower_session}"

    if "kde" in lower_xdg or "plasma" in lower_xdg or "kde" in lower_session or "plasma" in lower_session:
        # If explicitly set to another desktop in XDG_CURRENT_DESKTOP, honor that
        if "gnome" in lower_xdg:
            desktop = "GNOME"
        elif "hyprland" in lower_xdg:
            desktop = "Hyprland"
        elif "sway" in lower_xdg:
            desktop = "Sway"
        elif "xfce" in lower_xdg:
            desktop = "XFCE"
        elif "cinnamon" in lower_xdg:
            desktop = "Cinnamon"
        else:
            desktop = "KDE"
    elif "gnome" in combined:
        desktop = "GNOME"
    elif "hyprland" in combined:
        desktop = "Hyprland"
    elif "sway" in combined:
        desktop = "Sway"
    elif "xfce" in combined:
        desktop = "XFCE"
    elif "cinnamon" in combined:
        desktop = "Cinnamon"
    elif session_type == "x11":
        desktop = "X11 Generic"

    compositor = ""
    has_kwin_dbus = False
    has_inputactions_kwin = False

    # Check for KWin D-Bus availability
    qdbus_bin = shutil.which("qdbus6") or shutil.which("qdbus")
    if qdbus_bin and desktop == "KDE":
        try:
            res = subprocess.run(
                [qdbus_bin, "org.kde.KWin", "/KWin"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=1.5,
            )
            if res.returncode == 0:
                has_kwin_dbus = True
                compositor = "kwin_wayland" if session_type == "wayland" else "kwin_x11"
        except Exception:
            pass

    # Check inputactions KWin effect
    if qdbus_bin and has_kwin_dbus:
        try:
            res = subprocess.run(
                [qdbus_bin, "org.kde.KWin", "/Effects", "org.kde.kwin.Effects.isEffectLoaded", "kwin_gestures"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=1.5,
            )
            if res.returncode == 0 and "true" in res.stdout.lower():
                has_inputactions_kwin = True
        except Exception:
            pass

    # Fallback check for ~/.config/inputactions/config.yaml
    inputactions_cfg = Path.home() / ".config" / "inputactions" / "config.yaml"
    if inputactions_cfg.exists():
        has_inputactions_kwin = True

    return DesktopEnvironment(
        desktop=desktop,
        session_type=session_type,
        compositor=compositor,
        has_kwin_dbus=has_kwin_dbus,
        has_inputactions_kwin=has_inputactions_kwin,
        details=f"{desktop} on {session_type} ({compositor or 'native'})",
    )
