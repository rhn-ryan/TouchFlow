"""Modern ergonomic main window for TouchFlow."""

from __future__ import annotations

import sys
from typing import Dict, List, Optional
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from touch_flow.backend.conflict_detector import ConflictDetector, ConflictIssue
from touch_flow.backend.detector import detect_desktop_environment, detect_touchpads
from touch_flow.backend.kwin_engine import GestureAction, GestureRule
from touch_flow.backend.profile_manager import GestureProfile, ProfileManager
from touch_flow.gui.touchpad_canvas import TouchpadCanvas

AVAILABLE_ACTIONS = [
    ("None / Disabled", None),
    ("Overview / Mission Control", "kwin,Overview"),
    ("Walk Through Windows (Alt-Tab)", "kwin,Walk Through Windows"),
    ("Window Quick Tile Left", "kwin,Window Quick Tile Left"),
    ("Window Quick Tile Right", "kwin,Window Quick Tile Right"),
    ("Window Maximize", "kwin,Window Maximize"),
    ("Window Restore", "kwin,Window Restore"),
    ("Window Minimize", "kwin,Window Minimize"),
    ("Show Desktop", "kwin,Show Desktop"),
    ("Window Fullscreen", "kwin,Window Fullscreen"),
    ("Switch Desktop to Right", "kwin,Switch One Desktop to the Right"),
    ("Switch Desktop to Left", "kwin,Switch One Desktop to the Left"),
    ("Lock Session", "ksmserver,Lock Session"),
]


class TouchFlowMainWindow(QMainWindow):
    """Primary application window with card layout and visual touchpad."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("TouchFlow - Linux Multi-Touch Gesture Manager")
        self.resize(920, 680)
        self.setMinimumSize(800, 560)

        # Initialize engines
        self.profile_manager = ProfileManager()
        self.conflict_detector = ConflictDetector()
        self.desktop_env = detect_desktop_environment()
        self.touchpads = detect_touchpads()

        # State
        self.current_profile: GestureProfile = self.profile_manager.get_current_active_profile()
        self.rule_combos: Dict[str, QComboBox] = {}

        self._setup_ui()
        self._load_profile_into_ui(self.current_profile)

    def _setup_ui(self):
        central = QWidget(self)
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(18, 18, 18, 18)
        main_layout.setSpacing(14)

        # 1. Header Bar
        header_layout = QHBoxLayout()
        title_box = QVBoxLayout()
        title_lbl = QLabel("TouchFlow")
        title_lbl.setFont(QFont("Sans-Serif", 16, QFont.Bold))
        subtitle_lbl = QLabel("Universal Linux Multi-Touch Gesture Control")
        subtitle_lbl.setStyleSheet("color: #8892b0;")
        title_box.addWidget(title_lbl)
        title_box.addWidget(subtitle_lbl)
        header_layout.addLayout(title_box)

        header_layout.addStretch()

        # Hardware & Session Badges
        tp_name = self.touchpads[0].name if self.touchpads else "Generic Touchpad"
        if len(tp_name) > 28:
            tp_name = tp_name[:25] + "..."

        env_badge = QLabel(f"🖥️ {self.desktop_env.details}")
        env_badge.setStyleSheet(
            "background: #1e293b; color: #38bdf8; padding: 6px 12px; border-radius: 6px; font-weight: 500;"
        )
        hw_badge = QLabel(f"🖲️ {tp_name}")
        hw_badge.setStyleSheet(
            "background: #1e293b; color: #4ade80; padding: 6px 12px; border-radius: 6px; font-weight: 500;"
        )
        header_layout.addWidget(env_badge)
        header_layout.addWidget(hw_badge)
        main_layout.addLayout(header_layout)

        # 2. Conflict Banner (if any)
        self.conflict_banner = QFrame()
        self.conflict_banner.setStyleSheet(
            "background: #451a03; border: 1px solid #b45309; border-radius: 8px; padding: 10px;"
        )
        cb_layout = QHBoxLayout(self.conflict_banner)
        self.conflict_lbl = QLabel()
        self.conflict_lbl.setStyleSheet("color: #fef08a; font-weight: 500;")
        cb_layout.addWidget(self.conflict_lbl)
        cb_layout.addStretch()
        self.fix_conflict_btn = QPushButton("1-Click Neutralize")
        self.fix_conflict_btn.setStyleSheet(
            "background: #d97706; color: white; padding: 6px 14px; border-radius: 6px; font-weight: bold;"
        )
        self.fix_conflict_btn.clicked.connect(self._on_fix_conflicts)
        cb_layout.addWidget(self.fix_conflict_btn)
        main_layout.addWidget(self.conflict_banner)
        self._check_conflicts()

        # 3. Preset Bar
        preset_frame = QFrame()
        preset_frame.setStyleSheet("background: #0f172a; border-radius: 8px; padding: 8px;")
        pf_layout = QHBoxLayout(preset_frame)
        pf_lbl = QLabel("Active Profile / Preset:")
        pf_lbl.setStyleSheet("font-weight: 600; color: #cbd5e1;")
        pf_layout.addWidget(pf_lbl)

        self.preset_combo = QComboBox()
        self.preset_combo.setMinimumWidth(220)
        self._populate_presets()
        self.preset_combo.currentIndexChanged.connect(self._on_preset_changed)
        pf_layout.addWidget(self.preset_combo)

        pf_layout.addStretch()

        self.save_as_btn = QPushButton("Save As Profile...")
        self.save_as_btn.clicked.connect(self._on_save_as)
        pf_layout.addWidget(self.save_as_btn)

        main_layout.addWidget(preset_frame)

        # 4. Content Split (Touchpad Canvas + Gesture List)
        content_layout = QHBoxLayout()
        content_layout.setSpacing(14)

        # Left: Interactive Canvas
        left_box = QVBoxLayout()
        canvas_lbl = QLabel("Live Touchpad Preview")
        canvas_lbl.setStyleSheet("font-weight: 600; color: #94a3b8;")
        left_box.addWidget(canvas_lbl)
        self.canvas = TouchpadCanvas()
        left_box.addWidget(self.canvas)
        left_box.addStretch()
        content_layout.addLayout(left_box, 1)

        # Right: Gesture Rules Scroll Area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        scroll_content = QWidget()
        self.rules_layout = QVBoxLayout(scroll_content)
        self.rules_layout.setSpacing(10)
        self._build_gesture_cards()
        scroll.setWidget(scroll_content)

        content_layout.addWidget(scroll, 2)
        main_layout.addLayout(content_layout, 1)

        # 5. Bottom Action Bar
        bottom_bar = QHBoxLayout()
        self.status_lbl = QLabel("Ready")
        self.status_lbl.setStyleSheet("color: #94a3b8;")
        bottom_bar.addWidget(self.status_lbl)

        bottom_bar.addStretch()

        self.revert_btn = QPushButton("Revert Changes")
        self.revert_btn.clicked.connect(self._on_revert)
        bottom_bar.addWidget(self.revert_btn)

        self.apply_btn = QPushButton("Apply to System (Live)")
        self.apply_btn.setStyleSheet(
            "background: #0284c7; color: white; font-weight: bold; padding: 8px 20px; border-radius: 6px;"
        )
        self.apply_btn.clicked.connect(self._on_apply)
        bottom_bar.addWidget(self.apply_btn)

        main_layout.addLayout(bottom_bar)

    def _check_conflicts(self):
        issues = self.conflict_detector.scan_all()
        conflicts = [i for i in issues if i.has_conflict]
        if conflicts:
            names = ", ".join(c.name for c in conflicts)
            self.conflict_lbl.setText(f"⚠️ Conflicting gesture daemon detected: {names} may intercept gestures.")
            self.conflict_banner.show()
        else:
            self.conflict_banner.hide()

    def _on_fix_conflicts(self):
        issues = self.conflict_detector.scan_all()
        for i in issues:
            if i.has_conflict:
                self.conflict_detector.neutralize(i.id)
        self._check_conflicts()
        self.status_lbl.setText("Conflicting services successfully neutralized.")

    def _populate_presets(self):
        self.preset_combo.clear()
        self.preset_combo.addItem("Current Active System Profile", "current")
        for p in self.profile_manager.list_profiles():
            self.preset_combo.addItem(f"Preset: {p.name}", p)

    def _build_gesture_cards(self):
        # 3-finger swipes
        g3 = QGroupBox("3-Finger Gestures (Window & Multitasking)")
        g3_layout = QGridLayout(g3)
        g3_layout.setSpacing(8)

        gestures_def = [
            ("3_swipe_up", "Swipe Up", "swipe", 3, "up"),
            ("3_swipe_down", "Swipe Down", "swipe", 3, "down"),
            ("3_swipe_left", "Swipe Left", "swipe", 3, "left"),
            ("3_swipe_right", "Swipe Right", "swipe", 3, "right"),
            ("3_pinch_out", "Pinch Out (Expand)", "pinch", 3, "out"),
            ("3_pinch_in", "Pinch In (Contract)", "pinch", 3, "in"),
        ]

        for row, (key, label, gtype, fingers, direct) in enumerate(gestures_def):
            lbl = QLabel(label)
            lbl.setStyleSheet("font-weight: 500;")
            combo = QComboBox()
            for name, target in AVAILABLE_ACTIONS:
                combo.addItem(name, target)

            # Connect preview on focus/change
            combo.currentIndexChanged.connect(
                lambda idx, gt=gtype, f=fingers, d=direct: self.canvas.set_gesture_preview(gt, f, d)
            )

            self.rule_combos[key] = combo
            g3_layout.addWidget(lbl, row, 0)
            g3_layout.addWidget(combo, row, 1)

        self.rules_layout.addWidget(g3)

        # 4-finger swipes
        g4 = QGroupBox("4-Finger Gestures (Desktop & System)")
        g4_layout = QGridLayout(g4)
        g4_layout.setSpacing(8)

        gestures_def_4 = [
            ("4_swipe_up", "Swipe Up", "swipe", 4, "up"),
            ("4_swipe_down", "Swipe Down", "swipe", 4, "down"),
            ("4_swipe_left", "Swipe Left", "swipe", 4, "left"),
            ("4_swipe_right", "Swipe Right", "swipe", 4, "right"),
            ("4_hold", "Hold Fingers", "hold", 4, None),
        ]

        for row, (key, label, gtype, fingers, direct) in enumerate(gestures_def_4):
            lbl = QLabel(label)
            lbl.setStyleSheet("font-weight: 500;")
            combo = QComboBox()
            for name, target in AVAILABLE_ACTIONS:
                combo.addItem(name, target)

            combo.currentIndexChanged.connect(
                lambda idx, gt=gtype, f=fingers, d=direct: self.canvas.set_gesture_preview(gt, f, d)
            )

            self.rule_combos[key] = combo
            g4_layout.addWidget(lbl, row, 0)
            g4_layout.addWidget(combo, row, 1)

        self.rules_layout.addWidget(g4)

    def _load_profile_into_ui(self, profile: GestureProfile):
        # Reset all to None first
        for combo in self.rule_combos.values():
            combo.setCurrentIndex(0)

        for rule in profile.rules:
            if not rule.actions:
                continue
            target = rule.actions[0].target
            key = f"{rule.fingers}_{rule.gesture_type}"
            if rule.direction:
                key += f"_{rule.direction}"

            combo = self.rule_combos.get(key)
            if combo:
                idx = combo.findData(target)
                if idx >= 0:
                    combo.setCurrentIndex(idx)

    def _on_preset_changed(self, index: int):
        data = self.preset_combo.currentData()
        if data == "current":
            self.current_profile = self.profile_manager.get_current_active_profile()
        elif isinstance(data, GestureProfile):
            self.current_profile = data
        self._load_profile_into_ui(self.current_profile)
        self.status_lbl.setText(f"Loaded {self.current_profile.name}")

    def _collect_rules_from_ui(self) -> List[GestureRule]:
        rules: List[GestureRule] = []
        for key, combo in self.rule_combos.items():
            target = combo.currentData()
            if not target:
                continue

            parts = key.split("_")
            fingers = int(parts[0])
            gtype = parts[1]
            direction = parts[2] if len(parts) > 2 else None

            rule = GestureRule(
                gesture_type=gtype,
                fingers=fingers,
                direction=direction,
                instant=False,
                actions=[GestureAction(kind="plasma_shortcut", target=target)],
            )
            rules.append(rule)
        return rules

    def _on_apply(self):
        rules = self._collect_rules_from_ui()
        profile = GestureProfile(name="Custom Active", rules=rules)
        success = self.profile_manager.apply_profile(profile, reload_compositor=True)
        if success:
            self.status_lbl.setText("✅ Gestures saved and applied live to KWin!")
            QMessageBox.information(self, "Success", "Gesture settings applied and KWin reconfigured successfully!")
        else:
            self.status_lbl.setText("❌ Failed to save gesture configuration.")
            QMessageBox.critical(self, "Error", "Could not write gesture configuration.")

    def _on_revert(self):
        self.current_profile = self.profile_manager.get_current_active_profile()
        self._load_profile_into_ui(self.current_profile)
        self.status_lbl.setText("Reverted to current system configuration.")

    def _on_save_as(self):
        name, ok = QInputDialog.getText(
            self,
            "Save Custom Profile",
            "Enter profile name:",
            text=f"{self.current_profile.name} (Custom)",
        )
        if not ok or not name.strip():
            return

        rules = self._collect_rules_from_ui()
        profile = GestureProfile(
            name=name.strip(),
            description="User saved profile",
            rules=rules,
            is_preset=False,
        )
        if self.profile_manager.save_profile(profile):
            self.current_profile = profile
            self._populate_presets()
            idx = self.preset_combo.findText(f"Preset: {profile.name}")
            if idx >= 0:
                self.preset_combo.setCurrentIndex(idx)
            self.status_lbl.setText(f"Profile '{profile.name}' saved successfully.")
            QMessageBox.information(
                self,
                "Profile Saved",
                f"Profile '{profile.name}' has been saved to ~/.config/touchflow/profiles/",
            )
        else:
            QMessageBox.critical(self, "Error", "Failed to save profile to disk.")
