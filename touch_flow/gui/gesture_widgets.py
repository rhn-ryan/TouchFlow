"""macOS-styled modular gesture rule card and custom gesture creation dialog."""

from __future__ import annotations

from typing import Optional
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QStandardItemModel
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from touch_flow.backend.action_catalog import ACTION_CATALOG
from touch_flow.backend.kwin_engine import GestureAction, GestureRule
from touch_flow.gui.action_editor import ActionEditorDialog

TYPE_BADGE_COLORS = {
    "swipe": ("#0a3055", "#0a84ff"),
    "pinch": ("#301b4c", "#bf5af2"),
    "hold": ("#382405", "#ff9f0a"),
}

DIRECTION_OPTIONS = {
    "swipe": [("Up", "up"), ("Down", "down"), ("Left", "left"), ("Right", "right")],
    "pinch": [("Out (Expand)", "out"), ("In (Contract)", "in")],
    "hold": [("None", None)],
}

HUMAN_TITLES = {
    ("swipe", 3, "up"): "Mission Control / Overview",
    ("swipe", 3, "down"): "App Exposé / Alt-Tab",
    ("swipe", 3, "left"): "Tile Window to Left",
    ("swipe", 3, "right"): "Tile Window to Right",
    ("pinch", 3, "out"): "Maximize Window",
    ("pinch", 3, "in"): "Restore Window",
    ("swipe", 4, "left"): "Switch Desktop Right",
    ("swipe", 4, "right"): "Switch Desktop Left",
    ("swipe", 4, "up"): "Fullscreen Window",
    ("swipe", 4, "down"): "Show Desktop",
    ("hold", 4, None): "Lock Screen Session",
}


def populate_categorized_combo(combo: QComboBox) -> None:
    """Populate a QComboBox with categorized quick-pick actions."""
    combo.clear()
    combo.addItem("None / Disabled", None)

    model = combo.model()
    for category, entries in ACTION_CATALOG.items():
        header_idx = combo.count()
        combo.addItem(f"── {category} ──", None)
        if isinstance(model, QStandardItemModel):
            item = model.item(header_idx)
            if item is not None:
                item.setEnabled(False)
        for label, kind, target in entries:
            combo.addItem(f"  {label}", (kind, target))


def set_combo_action(combo: QComboBox, action: Optional[GestureAction]) -> None:
    """Select matching action in combo, or append a custom entry if not built-in."""
    if action is None:
        combo.setCurrentIndex(0)
        return

    target_pair = (action.kind, action.target)
    for idx in range(combo.count()):
        if combo.itemData(idx) == target_pair:
            combo.setCurrentIndex(idx)
            return

    combo.addItem(f"Custom ({action.kind}): {action.target}", target_pair)
    combo.setCurrentIndex(combo.count() - 1)


def format_gesture_title(gesture_type: str, fingers: int, direction: Optional[str]) -> str:
    """Return a human-readable title for a gesture rule."""
    key = (gesture_type, fingers, direction)
    if key in HUMAN_TITLES:
        return HUMAN_TITLES[key]
    if direction:
        return f"{fingers}-Finger {gesture_type.capitalize()} {direction.capitalize()}"
    return f"{fingers}-Finger {gesture_type.capitalize()}"


class GestureRuleCard(QFrame):
    """macOS-styled card representing a single gesture rule with interactive hover and actions."""

    hovered = Signal(str, int, str, str)  # type, fingers, direction, title
    action_changed = Signal()
    duplicate_requested = Signal(object)
    delete_requested = Signal(object)

    def __init__(
        self,
        fingers: int,
        gesture_type: str,
        direction: Optional[str] = None,
        instant: bool = False,
        action: Optional[GestureAction] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.fingers = fingers
        self.gesture_type = gesture_type
        self.direction = direction
        self.instant = instant
        self.setProperty("class", "macosRow")

        self._setup_ui(action)

    def _setup_ui(self, action: Optional[GestureAction]):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(10)

        # 1. Enable Checkbox (fixed width for vertical column alignment)
        self.enable_cb = QCheckBox()
        self.enable_cb.setFixedWidth(24)
        self.enable_cb.setChecked(action is not None)
        self.enable_cb.toggled.connect(self._on_enable_toggled)
        layout.addWidget(self.enable_cb)

        # 2. Text Description (fixed width container so all combos start at the exact same X position)
        text_widget = QWidget()
        text_widget.setFixedWidth(220)
        text_layout = QVBoxLayout(text_widget)
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(2)

        self.title_text = format_gesture_title(self.gesture_type, self.fingers, self.direction)
        title_lbl = QLabel(self.title_text)
        title_lbl.setFont(QFont("Noto Sans", 10, QFont.Bold))
        title_lbl.setStyleSheet("color: #f5f5f7;")

        sub_text = f"{self.fingers}-finger {self.gesture_type}"
        if self.direction:
            sub_text += f" {self.direction}"
        if self.instant:
            sub_text += " • instant"
        subtitle_lbl = QLabel(sub_text.capitalize())
        subtitle_lbl.setFont(QFont("Noto Sans", 9))
        subtitle_lbl.setStyleSheet("color: #86868b;")

        text_layout.addWidget(title_lbl)
        text_layout.addWidget(subtitle_lbl)
        layout.addWidget(text_widget)

        # 3. Action Picker Combo (strictly fixed width across all rows)
        self.combo = QComboBox()
        self.combo.setFixedWidth(205)
        populate_categorized_combo(self.combo)
        set_combo_action(self.combo, action)
        self.combo.setToolTip(self.combo.currentText())
        self.combo.currentIndexChanged.connect(self._on_combo_changed)
        self.combo.currentIndexChanged.connect(lambda: self.combo.setToolTip(self.combo.currentText()))
        layout.addWidget(self.combo)

        # 4. Custom Action Button (Edit)
        self.custom_btn = QPushButton("Edit")
        self.custom_btn.setProperty("class", "rowEditBtn")
        self.custom_btn.setFixedWidth(46)
        self.custom_btn.setToolTip("Configure custom shell command, D-Bus, or keyboard shortcut...")
        self.custom_btn.clicked.connect(self._on_custom_clicked)
        layout.addWidget(self.custom_btn)

        # 5. Duplicate Action Button (Copy)
        self.dup_btn = QPushButton("Copy")
        self.dup_btn.setProperty("class", "rowDupBtn")
        self.dup_btn.setFixedWidth(46)
        self.dup_btn.setToolTip("Duplicate this gesture rule")
        self.dup_btn.clicked.connect(lambda: self.duplicate_requested.emit(self))
        layout.addWidget(self.dup_btn)

        # 6. Delete Action Button (Delete)
        self.del_btn = QPushButton("Delete")
        self.del_btn.setProperty("class", "rowDelBtn")
        self.del_btn.setFixedWidth(54)
        self.del_btn.setToolTip("Remove this gesture rule")
        self.del_btn.clicked.connect(lambda: self.delete_requested.emit(self))
        layout.addWidget(self.del_btn)

    def enterEvent(self, event):
        self.hovered.emit(self.gesture_type, self.fingers, self.direction or "", self.title_text)
        super().enterEvent(event)

    def _on_enable_toggled(self, checked: bool):
        if not checked:
            self.combo.setCurrentIndex(0)
        elif self.combo.currentIndex() == 0 and self.combo.count() > 2:
            self.combo.setCurrentIndex(2)
        self.action_changed.emit()

    def _on_combo_changed(self, idx: int):
        data = self.combo.currentData()
        self.enable_cb.blockSignals(True)
        self.enable_cb.setChecked(data is not None)
        self.enable_cb.blockSignals(False)
        self.action_changed.emit()
        self.hovered.emit(self.gesture_type, self.fingers, self.direction or "", self.title_text)

    def _on_custom_clicked(self):
        curr_action = self.get_action()
        dlg = ActionEditorDialog(initial_action=curr_action, parent=self)
        if dlg.exec() == QDialog.Accepted:
            new_action = dlg.get_action()
            set_combo_action(self.combo, new_action)
            self.enable_cb.setChecked(True)
            self.action_changed.emit()

    def get_action(self) -> Optional[GestureAction]:
        data = self.combo.currentData()
        if not data or not isinstance(data, (tuple, list)) or len(data) != 2:
            return None
        kind, target = data
        return GestureAction(kind=str(kind), target=str(target))

    def to_rule(self) -> Optional[GestureRule]:
        act = self.get_action()
        if not act:
            return None
        return GestureRule(
            gesture_type=self.gesture_type,
            fingers=self.fingers,
            direction=self.direction,
            instant=self.instant,
            actions=[act],
        )


class AddGestureDialog(QDialog):
    """macOS-styled modal dialog to add an arbitrary custom gesture rule."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("Add Gesture Rule")
        self.resize(440, 360)
        self.setStyleSheet("""
            QDialog { background-color: #252528; }
            QLabel { color: #f5f5f7; font-size: 12px; }
            QComboBox { background-color: #2c2c2e; color: #f5f5f7; border: 1px solid #3a3a3c; border-radius: 6px; padding: 6px; }
            QPushButton { background-color: #2c2c2e; color: #f5f5f7; border: 1px solid #3a3a3c; border-radius: 6px; padding: 6px 14px; }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(14)
        form = QFormLayout()
        form.setSpacing(10)

        self.fingers_combo = QComboBox()
        for f in [2, 3, 4, 5]:
            self.fingers_combo.addItem(f"{f} Fingers", f)
        self.fingers_combo.setCurrentIndex(1)
        form.addRow("Fingers:", self.fingers_combo)

        self.type_combo = QComboBox()
        for t in ["swipe", "pinch", "hold"]:
            self.type_combo.addItem(t.capitalize(), t)
        self.type_combo.currentIndexChanged.connect(self._on_type_changed)
        form.addRow("Gesture Type:", self.type_combo)

        self.dir_combo = QComboBox()
        self.direction_combo = self.dir_combo
        form.addRow("Direction:", self.dir_combo)
        self._update_directions("swipe")

        self.instant_cb = QCheckBox("Instant trigger (fire immediately on threshold)")
        self.instant_checkbox = self.instant_cb
        form.addRow("Trigger:", self.instant_cb)

        self.action_combo = QComboBox()
        populate_categorized_combo(self.action_combo)
        if self.action_combo.count() > 2:
            self.action_combo.setCurrentIndex(2)
        form.addRow("Action:", self.action_combo)

        layout.addLayout(form)

        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(self.accept)
        btn_box.rejected.connect(self.reject)
        layout.addWidget(btn_box)

    def _on_type_changed(self, idx: int):
        gtype = self.type_combo.currentData()
        self._update_directions(gtype)

    def _update_directions(self, gtype: str):
        self.dir_combo.clear()
        for label, val in DIRECTION_OPTIONS.get(gtype, []):
            self.dir_combo.addItem(label, val)
        self.dir_combo.setEnabled(self.dir_combo.count() > 1)

    def get_rule(self) -> Optional[GestureRule]:
        fingers = int(self.fingers_combo.currentData())
        gtype = str(self.type_combo.currentData())
        direction = self.dir_combo.currentData()
        instant = self.instant_cb.isChecked()

        action_data = self.action_combo.currentData()
        if not action_data:
            return None
        kind, target = action_data

        return GestureRule(
            gesture_type=gtype,
            fingers=fingers,
            direction=direction,
            instant=instant,
            actions=[GestureAction(kind=str(kind), target=str(target))],
        )
