"""Tests for ActionEditorDialog and custom action integration in TouchFlowMainWindow."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication, QDialogButtonBox

from touch_flow.backend.action_catalog import ACTION_CATALOG, validate_action, validate_rules
from touch_flow.backend.kwin_engine import GestureAction, GestureRule, KWinInputActionsEngine
from touch_flow.backend.profile_manager import GestureProfile, ProfileManager
from touch_flow.gui.action_editor import ActionEditorDialog
from touch_flow.gui.gesture_widgets import AddGestureDialog
from touch_flow.gui.main_window import TouchFlowMainWindow


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_action_editor_dialog_create_and_edit(qapp):
    dlg = ActionEditorDialog("3-Finger Swipe Up")
    ok_btn = dlg.button_box.button(QDialogButtonBox.Ok)
    assert ok_btn is not None
    assert ok_btn.isEnabled() is False

    # Select Shell Command and enter target
    cmd_idx = dlg.kind_combo.findData("command")
    dlg.kind_combo.setCurrentIndex(cmd_idx)
    dlg.target_input.setText("  /usr/bin/konsole  ")

    assert ok_btn.isEnabled() is True
    assert dlg.get_action() == GestureAction(kind="command", target="/usr/bin/konsole")

    # Pre-populated shortcut editing shows key_edit
    dlg_shortcut = ActionEditorDialog(
        "4-Finger Hold",
        current_action=GestureAction(kind="shortcut", target="Ctrl+Alt+T"),
    )
    assert dlg_shortcut.kind_combo.currentData() == "shortcut"
    assert dlg_shortcut.target_input.text() == "Ctrl+Alt+T"
    assert dlg_shortcut.get_action() == GestureAction(kind="shortcut", target="Ctrl+Alt+T")


def test_main_window_loads_and_collects_custom_actions(qapp, tmp_path: Path, monkeypatch):
    cfg = tmp_path / "config.yaml"
    profiles_dir = tmp_path / "profiles"
    engine = KWinInputActionsEngine(config_path=cfg)
    pm = ProfileManager(profiles_dir=profiles_dir, kwin_engine=engine)

    custom_profile = GestureProfile(
        name="Custom Test",
        rules=[
            GestureRule(
                gesture_type="swipe",
                fingers=3,
                direction="up",
                actions=[GestureAction(kind="command", target="kitty")],
            ),
            GestureRule(
                gesture_type="swipe",
                fingers=4,
                direction="right",
                actions=[GestureAction(kind="dbus", target="org.kde.KWin /KWin org.kde.KWin.showOverview")],
            ),
        ],
    )
    assert pm.apply_profile(custom_profile, reload_compositor=False) is True

    monkeypatch.setattr("touch_flow.gui.main_window.ProfileManager", lambda: pm)
    window = TouchFlowMainWindow()

    # Custom rules should be loaded into the combos and preserved on collection
    assert window.rule_combos["3_swipe_up"].currentData() == ("command", "kitty")
    assert window.rule_combos["4_swipe_right"].currentData() == (
        "dbus",
        "org.kde.KWin /KWin org.kde.KWin.showOverview",
    )

    collected = window._collect_rules_from_ui()
    by_key = {
        f"{r.fingers}_{r.gesture_type}" + (f"_{r.direction}" if r.direction else ""): r.actions[0]
        for r in collected
    }
    assert by_key["3_swipe_up"] == GestureAction(kind="command", target="kitty")
    assert by_key["4_swipe_right"] == GestureAction(
        kind="dbus", target="org.kde.KWin /KWin org.kde.KWin.showOverview"
    )
    window.canvas.timer.stop()
    window.close()
    window.deleteLater()
    qapp.processEvents()


def test_action_catalog_and_validation():
    for expected in (
        "Window Controls",
        "Workspace & Multitasking",
        "Media & Audio",
        "Browser Navigation",
    ):
        assert expected in ACTION_CATALOG
        assert len(ACTION_CATALOG[expected]) > 0

    ok, _ = validate_action(GestureAction(kind="command", target="konsole"))
    assert ok is True

    bad_ok, msg = validate_action(GestureAction(kind="command", target="   "))
    assert bad_ok is False
    assert "empty" in msg.lower()

    rules_ok, errors = validate_rules(
        [
            GestureRule(
                gesture_type="swipe",
                fingers=6,
                direction="up",
                actions=[GestureAction(kind="command", target="")],
            )
        ]
    )
    assert rules_ok is False
    assert len(errors) == 2


def test_add_gesture_dialog_and_card_duplicate_delete(qapp, tmp_path: Path, monkeypatch):
    # Test AddGestureDialog supports 2-5 fingers, dynamic directions, and instant flag
    dlg = AddGestureDialog()
    assert [dlg.fingers_combo.itemData(i) for i in range(dlg.fingers_combo.count())] == [2, 3, 4, 5]

    dlg.fingers_combo.setCurrentIndex(dlg.fingers_combo.findData(5))
    dlg.type_combo.setCurrentIndex(dlg.type_combo.findData("pinch"))
    assert dlg.direction_combo.isEnabled() is True
    assert dlg.direction_combo.findData("out") >= 0
    assert dlg.direction_combo.findData("up") == -1

    dlg.type_combo.setCurrentIndex(dlg.type_combo.findData("hold"))
    assert dlg.direction_combo.isEnabled() is False
    dlg.instant_checkbox.setChecked(True)
    rule = dlg.get_rule()
    assert rule.fingers == 5
    assert rule.gesture_type == "hold"
    assert rule.direction is None
    assert rule.instant is True

    # Test MainWindow duplicate & delete cards
    cfg = tmp_path / "config.yaml"
    engine = KWinInputActionsEngine(config_path=cfg)
    pm = ProfileManager(profiles_dir=tmp_path / "profiles", kwin_engine=engine)
    monkeypatch.setattr("touch_flow.gui.main_window.ProfileManager", lambda: pm)

    window = TouchFlowMainWindow()
    initial_count = len(window.rule_cards)
    assert initial_count > 0

    first_card = window.rule_cards[0]
    window._on_duplicate_card(first_card)
    assert len(window.rule_cards) == initial_count + 1

    window._on_delete_card(window.rule_cards[1])
    assert len(window.rule_cards) == initial_count

    window.canvas.timer.stop()
    window.close()
    window.deleteLater()
    qapp.processEvents()
