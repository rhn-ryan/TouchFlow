"""Curated multi-touch gesture presets for TouchFlow."""

from __future__ import annotations

from typing import Dict, List
from touch_flow.backend.kwin_engine import GestureAction, GestureRule


def get_macos_preset() -> List[GestureRule]:
    """macOS Precision style: smooth fluid navigation and mission control."""
    return [
        GestureRule(
            gesture_type="swipe",
            fingers=3,
            direction="up",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Overview")],
        ),
        GestureRule(
            gesture_type="swipe",
            fingers=3,
            direction="down",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Walk Through Windows")],
        ),
        GestureRule(
            gesture_type="swipe",
            fingers=3,
            direction="left",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Window Quick Tile Left")],
        ),
        GestureRule(
            gesture_type="swipe",
            fingers=3,
            direction="right",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Window Quick Tile Right")],
        ),
        GestureRule(
            gesture_type="pinch",
            fingers=3,
            direction="out",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Window Maximize")],
        ),
        GestureRule(
            gesture_type="pinch",
            fingers=3,
            direction="in",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Window Restore")],
        ),
        GestureRule(
            gesture_type="swipe",
            fingers=4,
            direction="left",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Switch One Desktop to the Right")],
        ),
        GestureRule(
            gesture_type="swipe",
            fingers=4,
            direction="right",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Switch One Desktop to the Left")],
        ),
        GestureRule(
            gesture_type="swipe",
            fingers=4,
            direction="up",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Window Fullscreen")],
        ),
        GestureRule(
            gesture_type="swipe",
            fingers=4,
            direction="down",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Show Desktop")],
        ),
        GestureRule(
            gesture_type="hold",
            fingers=4,
            direction=None,
            instant=False,
            actions=[GestureAction(kind="plasma_shortcut", target="ksmserver,Lock Session")],
        ),
    ]


def get_windows11_preset() -> List[GestureRule]:
    """Windows 11 Precision style: Task View, show desktop, and desktop switching."""
    return [
        GestureRule(
            gesture_type="swipe",
            fingers=3,
            direction="up",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Overview")],
        ),
        GestureRule(
            gesture_type="swipe",
            fingers=3,
            direction="down",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Show Desktop")],
        ),
        GestureRule(
            gesture_type="swipe",
            fingers=3,
            direction="left",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Walk Through Windows")],
        ),
        GestureRule(
            gesture_type="swipe",
            fingers=3,
            direction="right",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Walk Through Windows (Reverse)")],
        ),
        GestureRule(
            gesture_type="swipe",
            fingers=4,
            direction="left",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Switch One Desktop to the Right")],
        ),
        GestureRule(
            gesture_type="swipe",
            fingers=4,
            direction="right",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Switch One Desktop to the Left")],
        ),
    ]


def get_tiling_preset() -> List[GestureRule]:
    """Power-User Tiling: Fast tiling, maximizing, and fullscreens."""
    return [
        GestureRule(
            gesture_type="swipe",
            fingers=3,
            direction="left",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Window Quick Tile Left")],
        ),
        GestureRule(
            gesture_type="swipe",
            fingers=3,
            direction="right",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Window Quick Tile Right")],
        ),
        GestureRule(
            gesture_type="swipe",
            fingers=3,
            direction="up",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Window Maximize")],
        ),
        GestureRule(
            gesture_type="swipe",
            fingers=3,
            direction="down",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Window Minimize")],
        ),
        GestureRule(
            gesture_type="swipe",
            fingers=4,
            direction="left",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Switch One Desktop to the Right")],
        ),
        GestureRule(
            gesture_type="swipe",
            fingers=4,
            direction="right",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Switch One Desktop to the Left")],
        ),
        GestureRule(
            gesture_type="swipe",
            fingers=4,
            direction="up",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Window Fullscreen")],
        ),
        GestureRule(
            gesture_type="hold",
            fingers=4,
            direction=None,
            instant=False,
            actions=[GestureAction(kind="plasma_shortcut", target="ksmserver,Lock Session")],
        ),
    ]


BUILTIN_PRESETS: Dict[str, dict] = {
    "macos": {
        "name": "macOS Precision",
        "description": "Fluid desktop navigation, overview, quick tile, and lock session.",
        "generator": get_macos_preset,
    },
    "windows11": {
        "name": "Windows 11 Precision",
        "description": "Task View overview, desktop toggling, and fast app switcher.",
        "generator": get_windows11_preset,
    },
    "tiling": {
        "name": "Power Tiling",
        "description": "Instant window snapping, maximizing, and workspace hopping.",
        "generator": get_tiling_preset,
    },
}
