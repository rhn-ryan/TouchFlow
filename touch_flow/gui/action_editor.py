"""Dialog for creating and editing custom gesture actions."""

from __future__ import annotations

from typing import Optional
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QKeySequenceEdit,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from touch_flow.backend.kwin_engine import GestureAction

ACTION_KINDS = [
    (
        "command",
        "Shell Command",
        "e.g., konsole or /usr/bin/firefox",
        "Execute a shell command or launch an application.",
    ),
    (
        "plasma_shortcut",
        "Plasma Shortcut",
        "e.g., kwin,Overview",
        "Trigger a KDE Plasma global shortcut in 'component,action' format.",
    ),
    (
        "dbus",
        "D-Bus Call",
        "e.g., org.kde.KWin /KWin org.kde.KWin.showOverview",
        "Invoke a D-Bus method on the session bus.",
    ),
    (
        "shortcut",
        "Keyboard Shortcut",
        "e.g., Ctrl+Alt+T",
        "Record or enter a keyboard shortcut combination.",
    ),
]


class ActionEditorDialog(QDialog):
    """Modal dialog for binding a custom command, D-Bus call, or shortcut."""

    def __init__(
        self,
        gesture_label: str = "Gesture Rule",
        current_action: Optional[GestureAction] = None,
        initial_action: Optional[GestureAction] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.setWindowTitle(f"Custom Action — {gesture_label}")
        self.setMinimumWidth(440)

        action = initial_action or current_action

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        header = QLabel(f"Configure custom action for <b>{gesture_label}</b>")
        layout.addWidget(header)

        form = QFormLayout()
        form.setSpacing(8)

        self.kind_combo = QComboBox()
        for kind, label, _, _ in ACTION_KINDS:
            self.kind_combo.addItem(label, kind)
        form.addRow("Action Type:", self.kind_combo)

        self.target_input = QLineEdit()
        form.addRow("Target:", self.target_input)

        self.key_edit = QKeySequenceEdit()
        self.key_edit.keySequenceChanged.connect(self._on_key_sequence_changed)
        self.key_row_label = QLabel("Record Keys:")
        form.addRow(self.key_row_label, self.key_edit)

        layout.addLayout(form)

        self.hint_label = QLabel()
        self.hint_label.setWordWrap(True)
        self.hint_label.setStyleSheet("color: #94a3b8; font-size: 12px;")
        layout.addWidget(self.hint_label)

        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        layout.addWidget(self.button_box)

        self.kind_combo.currentIndexChanged.connect(self._on_kind_changed)
        self.target_input.textChanged.connect(self._update_ok_state)

        # Pre-populate if an existing action was provided
        if action is not None:
            idx = self.kind_combo.findData(action.kind)
            if idx >= 0:
                self.kind_combo.setCurrentIndex(idx)
            self.target_input.setText(action.target)
            if action.kind == "shortcut" and action.target:
                self.key_edit.setKeySequence(QKeySequence(action.target))

        self._on_kind_changed()
        self._update_ok_state()

    def _on_kind_changed(self) -> None:
        kind = self.kind_combo.currentData()
        meta = next((item for item in ACTION_KINDS if item[0] == kind), ACTION_KINDS[0])
        _, _, placeholder, hint = meta

        self.target_input.setPlaceholderText(placeholder)
        self.hint_label.setText(hint)

        is_shortcut = kind == "shortcut"
        self.key_row_label.setVisible(is_shortcut)
        self.key_edit.setVisible(is_shortcut)

    def _on_key_sequence_changed(self, seq: QKeySequence) -> None:
        text = seq.toString(QKeySequence.PortableText)
        if text:
            self.target_input.setText(text)

    def _update_ok_state(self) -> None:
        ok_btn = self.button_box.button(QDialogButtonBox.Ok)
        if ok_btn is not None:
            ok_btn.setEnabled(bool(self.target_input.text().strip()))

    def get_action(self) -> Optional[GestureAction]:
        """Return the configured GestureAction, or None if target is empty."""
        target = self.target_input.text().strip()
        if not target:
            return None
        kind = self.kind_combo.currentData() or "command"
        return GestureAction(kind=kind, target=target)
