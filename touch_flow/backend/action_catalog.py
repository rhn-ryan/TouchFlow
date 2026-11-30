"""Categorized gesture action catalog and validation helpers for TouchFlow."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

from touch_flow.backend.kwin_engine import GestureAction, GestureRule


@dataclass(frozen=True)
class CatalogAction:
    """Represents a pre-configured action entry in the catalog."""

    label: str
    kind: str
    target: str
    category: str


ACTION_CATALOG: Dict[str, List[Tuple[str, str, str]]] = {
    "Window Controls": [
        ("Window Quick Tile Left", "plasma_shortcut", "kwin,Window Quick Tile Left"),
        ("Window Quick Tile Right", "plasma_shortcut", "kwin,Window Quick Tile Right"),
        ("Window Maximize", "plasma_shortcut", "kwin,Window Maximize"),
        ("Window Restore", "plasma_shortcut", "kwin,Window Restore"),
        ("Window Minimize", "plasma_shortcut", "kwin,Window Minimize"),
        ("Window Fullscreen", "plasma_shortcut", "kwin,Window Fullscreen"),
        ("Close Window", "plasma_shortcut", "kwin,Window Close"),
    ],
    "Workspace & Multitasking": [
        ("Overview / Mission Control", "plasma_shortcut", "kwin,Overview"),
        ("Walk Through Windows (Alt-Tab)", "plasma_shortcut", "kwin,Walk Through Windows"),
        ("Walk Through Windows (Reverse)", "plasma_shortcut", "kwin,Walk Through Windows (Reverse)"),
        ("Show Desktop", "plasma_shortcut", "kwin,Show Desktop"),
        ("Switch Desktop to Right", "plasma_shortcut", "kwin,Switch One Desktop to the Right"),
        ("Switch Desktop to Left", "plasma_shortcut", "kwin,Switch One Desktop to the Left"),
        ("Lock Session", "plasma_shortcut", "ksmserver,Lock Session"),
    ],
    "Media & Audio": [
        ("Volume Up", "plasma_shortcut", "kmix,increase_volume"),
        ("Volume Down", "plasma_shortcut", "kmix,decrease_volume"),
        ("Mute Audio", "plasma_shortcut", "kmix,mute"),
        ("Play / Pause Media", "plasma_shortcut", "mediacontrol,playpausemedia"),
        ("Next Track", "plasma_shortcut", "mediacontrol,nextmedia"),
        ("Previous Track", "plasma_shortcut", "mediacontrol,previousmedia"),
    ],
    "Browser Navigation": [
        ("Navigate Back", "shortcut", "Alt+Left"),
        ("Navigate Forward", "shortcut", "Alt+Right"),
        ("New Tab", "shortcut", "Ctrl+T"),
        ("Close Tab", "shortcut", "Ctrl+W"),
    ],
}


def get_flat_catalog() -> List[CatalogAction]:
    """Return all catalog actions as a flat list."""
    items: List[CatalogAction] = []
    for category, entries in ACTION_CATALOG.items():
        for label, kind, target in entries:
            items.append(CatalogAction(label=label, kind=kind, target=target, category=category))
    return items


def validate_action(action: GestureAction) -> Tuple[bool, str]:
    """Validate that a GestureAction has a supported kind and non-empty target."""
    if not action.kind or not action.kind.strip():
        return False, "Action kind cannot be empty."
    if not action.target or not action.target.strip():
        return False, "Action target cannot be empty."
    return True, ""


def validate_rules(rules: List[GestureRule]) -> Tuple[bool, List[str]]:
    """Validate a list of GestureRules, returning (is_valid, error_messages)."""
    errors: List[str] = []
    for idx, rule in enumerate(rules, start=1):
        if rule.fingers < 2 or rule.fingers > 5:
            errors.append(f"Rule #{idx}: finger count {rule.fingers} must be between 2 and 5.")
        if rule.gesture_type not in ("swipe", "pinch", "hold"):
            errors.append(f"Rule #{idx}: unsupported gesture type '{rule.gesture_type}'.")
        if not rule.actions:
            errors.append(f"Rule #{idx}: at least one action is required.")
            continue
        for action in rule.actions:
            ok, msg = validate_action(action)
            if not ok:
                errors.append(f"Rule #{idx}: {msg}")
    return len(errors) == 0, errors
