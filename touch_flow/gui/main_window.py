"""macOS-inspired Trackpad Settings primary window for TouchFlow."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List, Optional
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSlider,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from touch_flow.backend.action_catalog import validate_rules
from touch_flow.backend.conflict_detector import ConflictDetector, ConflictIssue
from touch_flow.backend.detector import detect_desktop_environment, detect_touchpads
from touch_flow.backend.kwin_engine import GestureAction, GestureRule
from touch_flow.backend.presets import get_macos_preset
from touch_flow.backend.profile_manager import GestureProfile, ProfileManager
from touch_flow.gui.blur_effect import enable_window_blur
from touch_flow.gui.gesture_widgets import AddGestureDialog, GestureRuleCard
from touch_flow.gui.macos_theme import MACOS_DARK_QSS
from touch_flow.gui.touchpad_canvas import DynamicPillWidget, MarqueeBannerWidget, TouchpadCanvas
from touch_flow.gui.audio_feedback import play_tactile_click, play_actuation_feedback


class TouchFlowMainWindow(QMainWindow):
    """Primary application window with macOS Trackpad Settings aesthetic."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("TouchFlow - Trackpad & Gestures")
        self.resize(1000, 680)
        self.setMinimumSize(880, 580)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setStyleSheet(MACOS_DARK_QSS)
        enable_window_blur(self)

        # Initialize engines
        self.profile_manager = ProfileManager()
        self.conflict_detector = ConflictDetector()
        self.desktop_env = detect_desktop_environment()
        self.touchpads = detect_touchpads()

        # State
        self.current_profile: GestureProfile = self.profile_manager.get_current_active_profile()
        self.rule_cards: List[GestureRuleCard] = []
        self.current_filter_category = "all"  # "window", "desktop", "custom", "all"

        self._setup_ui()
        self._load_profile_into_ui(self.current_profile)

    @property
    def rule_combos(self) -> Dict[str, QComboBox]:
        combos = {}
        for card in self.rule_cards:
            key = f"{card.fingers}_{card.gesture_type}"
            if card.direction:
                key += f"_{card.direction}"
            combos[key] = card.combo
        return combos

    def showEvent(self, event):
        super().showEvent(event)
        enable_window_blur(self)

    def _setup_ui(self):
        central = QWidget(self)
        central.setObjectName("centralWidget")
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. macOS Header Bar
        header = QFrame()
        header.setObjectName("headerBar")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(20, 14, 20, 14)
        header_layout.setSpacing(16)

        title_box = QVBoxLayout()
        title_box.setSpacing(1)
        title_lbl = QLabel("Trackpad & Gestures")
        title_lbl.setFont(QFont("Noto Sans", 15, QFont.Bold))
        title_lbl.setStyleSheet("color: #f5f5f7;")

        tp_name = self.touchpads[0].name if self.touchpads else "Precision Touchpad"
        if len(tp_name) > 30:
            tp_name = tp_name[:28] + "..."
        subtitle_lbl = QLabel(f"{tp_name} • {self.desktop_env.details}")
        subtitle_lbl.setFont(QFont("Noto Sans", 10))
        subtitle_lbl.setStyleSheet("color: #86868b;")
        title_box.addWidget(title_lbl)
        title_box.addWidget(subtitle_lbl)
        header_layout.addLayout(title_box)

        header_layout.addStretch()

        # macOS Segmented Pill Selector
        seg_frame = QFrame()
        seg_frame.setObjectName("segmentedBar")
        seg_layout = QHBoxLayout(seg_frame)
        seg_layout.setContentsMargins(3, 3, 3, 3)
        seg_layout.setSpacing(2)

        self.seg_group = QButtonGroup(self)
        self.seg_group.setExclusive(True)

        categories = [
            ("All Gestures", "all"),
            ("Window Controls", "window"),
            ("Desktop & Spaces", "desktop"),
            ("Custom Studio", "custom"),
        ]

        for idx, (label, cat_id) in enumerate(categories):
            btn = QPushButton(label)
            btn.setProperty("class", "segmentBtn")
            btn.setCheckable(True)
            if idx == 0:
                btn.setChecked(True)
            btn.toggled.connect(lambda checked, c=cat_id: (play_tactile_click(), self._on_filter_changed(c)) if checked else None)
            self.seg_group.addButton(btn, idx)
            seg_layout.addWidget(btn)

        header_layout.addWidget(seg_frame)
        main_layout.addWidget(header)

        # 2. Conflict Alert Banner (discreet, clean glass)
        self.conflict_banner = QFrame()
        self.conflict_banner.setStyleSheet(
            "background-color: rgba(65, 40, 10, 0.75); border-bottom: 1px solid rgba(255, 159, 10, 0.4); padding: 8px 20px;"
        )
        cb_layout = QHBoxLayout(self.conflict_banner)
        cb_layout.setContentsMargins(16, 6, 16, 6)
        self.conflict_lbl = QLabel()
        self.conflict_lbl.setStyleSheet("color: #ffd60a; font-size: 12px; font-weight: 500;")
        cb_layout.addWidget(self.conflict_lbl)
        cb_layout.addStretch()
        self.fix_conflict_btn = QPushButton("Neutralize Overlapping Daemons")
        self.fix_conflict_btn.setStyleSheet(
            "background-color: #ff9f0a; color: #000; border-radius: 5px; padding: 4px 10px; font-weight: 600;"
        )
        self.fix_conflict_btn.clicked.connect(self._on_fix_conflicts)
        cb_layout.addWidget(self.fix_conflict_btn)
        main_layout.addWidget(self.conflict_banner)
        self._check_conflicts()

        # 3. macOS Two-Column Split (Left: Gestures List, Right: Hero Visualizer)
        body_widget = QWidget()
        body_layout = QHBoxLayout(body_widget)
        body_layout.setContentsMargins(20, 16, 20, 16)
        body_layout.setSpacing(20)

        # Left Column (Gesture List)
        left_box = QVBoxLayout()
        left_box.setSpacing(10)

        # Preset & Profile Bar
        top_filter_bar = QHBoxLayout()
        top_filter_bar.setSpacing(8)

        pf_lbl = QLabel("Profile:")
        pf_lbl.setFont(QFont("Noto Sans", 11, QFont.Medium))
        pf_lbl.setStyleSheet("color: #86868b;")
        top_filter_bar.addWidget(pf_lbl)

        self.preset_combo = QComboBox()
        self.preset_combo.setMinimumWidth(210)
        self._populate_presets()
        self.preset_combo.currentIndexChanged.connect(self._on_preset_changed)
        top_filter_bar.addWidget(self.preset_combo)

        top_filter_bar.addStretch()

        self.add_gesture_btn = QPushButton("+ Add Gesture")
        self.add_gesture_btn.clicked.connect(self._on_add_gesture)
        top_filter_bar.addWidget(self.add_gesture_btn)

        left_box.addLayout(top_filter_bar)

        # Gestures Scroll List
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_content = QWidget()
        self.cards_layout = QVBoxLayout(self.scroll_content)
        self.cards_layout.setContentsMargins(0, 0, 0, 0)
        self.cards_layout.setSpacing(8)
        self.cards_layout.addStretch()
        self.scroll_area.setWidget(self.scroll_content)

        left_box.addWidget(self.scroll_area, 1)
        body_layout.addLayout(left_box, 15)

        # Right Column (Hero Trackpad Preview - Compact & Elegant)
        right_box = QVBoxLayout()
        right_box.setSpacing(10)

        preview_header = QLabel("Tactile Preview")
        preview_header.setFont(QFont("Noto Sans", 11, QFont.Bold))
        preview_header.setStyleSheet("color: #f5f5f7;")
        right_box.addWidget(preview_header)

        # Apple-style Dynamic Status Pill positioned above the trackpad
        self.banner = DynamicPillWidget()
        right_box.addWidget(self.banner)

        self.canvas = TouchpadCanvas()
        self.canvas.set_feedback_listener(self.banner.set_feedback)
        right_box.addWidget(self.canvas)

        # Tracking Speed / Sensitivity Slider Card (macOS Trackpad feature)
        speed_card = QFrame()
        speed_card.setStyleSheet(
            "background-color: #252528; border: 1px solid #333336; border-radius: 10px; padding: 10px 14px;"
        )
        sc_layout = QVBoxLayout(speed_card)
        sc_layout.setSpacing(6)
        
        sc_title_layout = QHBoxLayout()
        sc_lbl = QLabel("Tracking Speed")
        sc_lbl.setFont(QFont("Noto Sans", 10, QFont.Bold))
        sc_lbl.setStyleSheet("color: #f5f5f7;")
        self.sc_val_lbl = QLabel("Normal")
        self.sc_val_lbl.setFont(QFont("Noto Sans", 9))
        self.sc_val_lbl.setStyleSheet("color: #0a84ff; font-weight: 600;")
        sc_title_layout.addWidget(sc_lbl)
        sc_title_layout.addStretch()
        sc_title_layout.addWidget(self.sc_val_lbl)
        sc_layout.addLayout(sc_title_layout)

        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setRange(1, 5)
        self.speed_slider.setValue(3)
        self.speed_slider.setStyleSheet("""
            QSlider::groove:horizontal { height: 4px; background: #3a3a3c; border-radius: 2px; }
            QSlider::sub-page:horizontal { background: #0a84ff; border-radius: 2px; }
            QSlider::handle:horizontal { background: #ffffff; width: 14px; margin-top: -5px; margin-bottom: -5px; border-radius: 7px; }
        """)
        self.speed_slider.valueChanged.connect(self._on_speed_changed)
        sc_layout.addWidget(self.speed_slider)

        sc_ticks = QHBoxLayout()
        slow_lbl = QLabel("Slow")
        slow_lbl.setFont(QFont("Noto Sans", 8))
        slow_lbl.setStyleSheet("color: #86868b;")
        fast_lbl = QLabel("Fast")
        fast_lbl.setFont(QFont("Noto Sans", 8))
        fast_lbl.setStyleSheet("color: #86868b;")
        sc_ticks.addWidget(slow_lbl)
        sc_ticks.addStretch()
        sc_ticks.addWidget(fast_lbl)
        sc_layout.addLayout(sc_ticks)

        right_box.addWidget(speed_card)
        right_box.addStretch()

        body_layout.addLayout(right_box, 7)
        main_layout.addWidget(body_widget, 1)

        # 4. macOS Bottom Action Bar
        bottom_bar = QFrame()
        bottom_bar.setObjectName("bottomBar")
        bb_layout = QHBoxLayout(bottom_bar)
        bb_layout.setContentsMargins(20, 10, 20, 10)
        bb_layout.setSpacing(10)

        self.status_lbl = QLabel("Ready")
        self.status_lbl.setFont(QFont("Noto Sans", 10))
        self.status_lbl.setStyleSheet("color: #86868b;")
        bb_layout.addWidget(self.status_lbl)

        bb_layout.addStretch()

        self.import_btn = QPushButton("Import JSON...")
        self.import_btn.clicked.connect(self._on_import_profile)
        bb_layout.addWidget(self.import_btn)

        self.export_btn = QPushButton("Export JSON...")
        self.export_btn.clicked.connect(self._on_export_profile)
        bb_layout.addWidget(self.export_btn)

        self.save_as_btn = QPushButton("Save As...")
        self.save_as_btn.clicked.connect(self._on_save_as)
        bb_layout.addWidget(self.save_as_btn)

        self.revert_btn = QPushButton("Revert")
        self.revert_btn.clicked.connect(self._on_revert)
        bb_layout.addWidget(self.revert_btn)

        self.apply_btn = QPushButton("Apply Changes")
        self.apply_btn.setProperty("class", "primaryBtn")
        self.apply_btn.clicked.connect(self._on_apply)
        bb_layout.addWidget(self.apply_btn)

        main_layout.addWidget(bottom_bar)

    def _check_conflicts(self):
        issues = self.conflict_detector.scan_all()
        conflicts = [i for i in issues if i.has_conflict]
        if conflicts:
            names = ", ".join(c.name for c in conflicts)
            self.conflict_lbl.setText(f"⚠️ Overlapping daemon detected: {names} may intercept gestures.")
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
        self.preset_combo.blockSignals(True)
        self.preset_combo.clear()
        self.preset_combo.addItem("Current Active System Profile", "current")
        for p in self.profile_manager.list_profiles():
            tag = "Preset: " if p.is_preset else "Custom: "
            self.preset_combo.addItem(f"{tag}{p.name}", p)
        self.preset_combo.blockSignals(False)

    def _load_profile_into_ui(self, profile: GestureProfile):
        # Clear existing cards
        for card in self.rule_cards:
            self.cards_layout.removeWidget(card)
            card.deleteLater()
        self.rule_cards.clear()

        rules = profile.rules or get_macos_preset()

        # Add rules from profile or default preset
        for rule in rules:
            act = rule.actions[0] if rule.actions else None
            card = self._create_card(
                fingers=rule.fingers,
                gesture_type=rule.gesture_type,
                direction=rule.direction,
                instant=rule.instant,
                action=act,
            )
            self.rule_cards.append(card)
            # Insert before final stretch
            self.cards_layout.insertWidget(self.cards_layout.count() - 1, card)

        self._filter_cards()
        if self.rule_cards:
            c = self.rule_cards[0]
            self._update_preview(c.gesture_type, c.fingers, c.direction or "", c.title_text)

    def _update_preview(self, gt: str, f: int, d: str, t: str):
        self.canvas.set_gesture_preview(gt, f, d, t)
        banner_msg = f"{t} • {f}-Finger {gt.capitalize()}"
        if d:
            banner_msg += f" {d.capitalize()}"
        self.banner.set_text(banner_msg)

    def _create_card(
        self,
        fingers: int,
        gesture_type: str,
        direction: Optional[str],
        instant: bool,
        action: Optional[GestureAction],
    ) -> GestureRuleCard:
        card = GestureRuleCard(
            fingers=fingers,
            gesture_type=gesture_type,
            direction=direction,
            instant=instant,
            action=action,
            parent=self.scroll_content,
        )
        card.hovered.connect(self._update_preview)
        card.duplicate_requested.connect(self._on_duplicate_card)
        card.delete_requested.connect(self._on_delete_card)
        return card

    def _on_speed_changed(self, val: int):
        speed_map = {1: "Very Slow", 2: "Slow", 3: "Normal", 4: "Fast", 5: "Ultra Fast"}
        self.sc_val_lbl.setText(speed_map.get(val, "Normal"))
        # Update gesture sensitivity config
        try:
            cfg_path = Path.home() / ".config" / "gesturesmanger.json"
            cfg_path.parent.mkdir(parents=True, exist_ok=True)
            import json
            data = {"swipe_threshold": str((5 - val) * 10), "timeout": str(1.0 + (val * 0.2))}
            cfg_path.write_text(json.dumps(data), encoding="utf-8")
        except Exception:
            pass

    def _on_filter_changed(self, category: str):
        self.current_filter_category = category
        self._filter_cards()

    def _filter_cards(self):
        for card in self.rule_cards:
            visible = True
            if self.current_filter_category == "window":
                visible = card.fingers == 3
            elif self.current_filter_category == "desktop":
                visible = card.fingers == 4
            elif self.current_filter_category == "custom":
                visible = card.fingers not in (3, 4) or card.instant
            card.setVisible(visible)

    def _on_add_gesture(self):
        dlg = AddGestureDialog(parent=self)
        if dlg.exec() == QDialog.Accepted:
            rule = dlg.get_rule()
            if rule:
                act = rule.actions[0] if rule.actions else None
                card = self._create_card(
                    fingers=rule.fingers,
                    gesture_type=rule.gesture_type,
                    direction=rule.direction,
                    instant=rule.instant,
                    action=act,
                )
                self.rule_cards.append(card)
                self.cards_layout.insertWidget(self.cards_layout.count() - 1, card)
                self._filter_cards()
                self.canvas.set_gesture_preview(card.gesture_type, card.fingers, card.direction, card.title_text)
                self.status_lbl.setText("Added custom gesture rule.")

    def _on_duplicate_card(self, card: GestureRuleCard):
        new_card = self._create_card(
            fingers=card.fingers,
            gesture_type=card.gesture_type,
            direction=card.direction,
            instant=card.instant,
            action=card.get_action(),
        )
        idx = self.rule_cards.index(card)
        self.rule_cards.insert(idx + 1, new_card)
        self.cards_layout.insertWidget(idx + 1, new_card)
        self._filter_cards()
        self.status_lbl.setText("Duplicated gesture rule.")

    def _on_delete_card(self, card: GestureRuleCard):
        if card in self.rule_cards:
            self.rule_cards.remove(card)
            self.cards_layout.removeWidget(card)
            card.deleteLater()
            self.status_lbl.setText("Removed gesture rule.")

    def _collect_rules_from_ui(self) -> List[GestureRule]:
        rules: List[GestureRule] = []
        for card in self.rule_cards:
            r = card.to_rule()
            if r is not None:
                rules.append(r)
        return rules

    def _on_preset_changed(self, index: int):
        data = self.preset_combo.currentData()
        if data == "current":
            self.current_profile = self.profile_manager.get_current_active_profile()
        elif isinstance(data, GestureProfile):
            self.current_profile = data
        self._load_profile_into_ui(self.current_profile)
        self.status_lbl.setText(f"Loaded {self.current_profile.name}")

    def _on_save_as(self):
        name, ok = QInputDialog.getText(
            self,
            "Save Profile",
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
            idx = self.preset_combo.findText(f"Custom: {profile.name}")
            if idx >= 0:
                self.preset_combo.setCurrentIndex(idx)
            self.status_lbl.setText(f"Profile '{profile.name}' saved.")
            QMessageBox.information(self, "Saved", f"Profile '{profile.name}' has been saved.")
        else:
            QMessageBox.critical(self, "Error", "Failed to save profile.")

    def _on_import_profile(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import Profile JSON", "", "JSON Files (*.json)")
        if not path:
            return
        profile = self.profile_manager.import_profile(Path(path))
        if profile:
            self.current_profile = profile
            self._populate_presets()
            self._load_profile_into_ui(profile)
            self.status_lbl.setText(f"Imported profile '{profile.name}'.")
        else:
            QMessageBox.critical(self, "Error", "Invalid profile JSON format.")

    def _on_export_profile(self):
        rules = self._collect_rules_from_ui()
        profile = GestureProfile(name=self.current_profile.name, rules=rules)
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Profile JSON", f"{profile.name.lower().replace(' ', '_')}.json", "JSON Files (*.json)"
        )
        if not path:
            return
        if self.profile_manager.export_profile(profile, Path(path)):
            self.status_lbl.setText(f"Exported to {Path(path).name}")
            QMessageBox.information(self, "Exported", "Profile exported successfully.")
        else:
            QMessageBox.critical(self, "Error", "Failed to export profile.")

    def _on_apply(self):
        rules = self._collect_rules_from_ui()
        valid, err = validate_rules(rules)
        if not valid:
            QMessageBox.warning(self, "Validation Error", f"Configuration is invalid:\n{err}")
            return

        profile = GestureProfile(name="Custom Active", rules=rules)
        success = self.profile_manager.apply_profile(profile, reload_compositor=True)
        if success:
            play_actuation_feedback()
            self.status_lbl.setText("✅ Gestures applied live to KWin!")
            QMessageBox.information(self, "Success", "Gestures applied and KWin reconfigured successfully!")
        else:
            self.status_lbl.setText("❌ Failed to save gesture configuration.")
            QMessageBox.critical(self, "Error", "Could not write gesture configuration.")

    def _on_revert(self):
        self.current_profile = self.profile_manager.get_current_active_profile()
        self._load_profile_into_ui(self.current_profile)
        self.status_lbl.setText("Reverted to current system configuration.")
