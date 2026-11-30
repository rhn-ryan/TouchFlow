"""Tests for KWinInputActionsEngine."""

from pathlib import Path
from touch_flow.backend.kwin_engine import (
    GestureAction,
    GestureRule,
    KWinInputActionsEngine,
)

SAMPLE_YAML = """
touchpad:
  gestures:
    - type: swipe
      fingers: 3
      direction: up
      actions:
        - plasma_shortcut: kwin,Overview
    - type: hold
      fingers: 4
      instant: false
      actions:
        - plasma_shortcut: ksmserver,Lock Session
"""


def test_load_rules(tmp_path: Path):
    cfg = tmp_path / "config.yaml"
    cfg.write_text(SAMPLE_YAML)

    engine = KWinInputActionsEngine(config_path=cfg)
    rules = engine.load_rules()

    assert len(rules) == 2
    assert rules[0].gesture_type == "swipe"
    assert rules[0].fingers == 3
    assert rules[0].direction == "up"
    assert len(rules[0].actions) == 1
    assert rules[0].actions[0].kind == "plasma_shortcut"
    assert rules[0].actions[0].target == "kwin,Overview"

    assert rules[1].gesture_type == "hold"
    assert rules[1].fingers == 4
    assert rules[1].instant is False
    assert rules[1].actions[0].target == "ksmserver,Lock Session"


def test_save_rules(tmp_path: Path):
    cfg = tmp_path / "subdir" / "config.yaml"
    engine = KWinInputActionsEngine(config_path=cfg)

    rules = [
        GestureRule(
            gesture_type="swipe",
            fingers=3,
            direction="down",
            actions=[GestureAction(kind="plasma_shortcut", target="kwin,Show Desktop")],
        )
    ]

    ok = engine.save_rules(rules, backup=False)
    assert ok is True
    assert cfg.exists()

    # Verify reloading re-produces the saved rule
    loaded = engine.load_rules()
    assert len(loaded) == 1
    assert loaded[0].direction == "down"
    assert loaded[0].actions[0].target == "kwin,Show Desktop"


def test_custom_action_kinds_roundtrip(tmp_path: Path):
    cfg = tmp_path / "custom.yaml"
    engine = KWinInputActionsEngine(config_path=cfg)

    rules = [
        GestureRule(
            gesture_type="swipe",
            fingers=3,
            direction="up",
            actions=[GestureAction(kind="command", target="/usr/bin/konsole")],
        ),
        GestureRule(
            gesture_type="swipe",
            fingers=4,
            direction="left",
            actions=[GestureAction(kind="dbus", target="org.kde.KWin /KWin org.kde.KWin.showOverview")],
        ),
        GestureRule(
            gesture_type="hold",
            fingers=4,
            actions=[GestureAction(kind="shortcut", target="Ctrl+Alt+T")],
        ),
    ]

    assert engine.save_rules(rules, backup=False) is True
    loaded = engine.load_rules()
    assert len(loaded) == 3
    assert loaded[0].actions[0] == GestureAction(kind="command", target="/usr/bin/konsole")
    assert loaded[1].actions[0] == GestureAction(
        kind="dbus", target="org.kde.KWin /KWin org.kde.KWin.showOverview"
    )
    assert loaded[2].actions[0] == GestureAction(kind="shortcut", target="Ctrl+Alt+T")
