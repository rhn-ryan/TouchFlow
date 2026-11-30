"""First-Run Onboarding & System Health Diagnostics Wizard for TouchFlow."""

from __future__ import annotations

from typing import Optional
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from touch_flow.backend.conflict_detector import ConflictDetector
from touch_flow.backend.profile_manager import GestureProfile, ProfileManager
from touch_flow.backend.setup_manager import PACKAGE_MANAGER_HINTS, SystemSetupManager


class SetupWizardDialog(QDialog):
    """Interactive onboarding and system health diagnostics dialog."""

    def __init__(
        self,
        setup_manager: SystemSetupManager,
        profile_manager: ProfileManager,
        conflict_detector: ConflictDetector,
        is_first_run: bool = False,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.setup_manager = setup_manager
        self.profile_manager = profile_manager
        self.conflict_detector = conflict_detector
        self.is_first_run = is_first_run
        self.applied_profile: Optional[GestureProfile] = None

        title = (
            "Welcome to TouchFlow — First-Run Setup"
            if is_first_run
            else "TouchFlow — System Health & Diagnostics"
        )
        self.setWindowTitle(title)
        self.setMinimumWidth(560)

        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        header = QLabel(
            "Let's verify your system prerequisites and configure your initial gesture profile."
            if is_first_run
            else "System dependency, hardware, compositor, and conflict diagnostics."
        )
        header.setWordWrap(True)
        header.setStyleSheet("font-size: 13px; color: #cbd5e1;")
        layout.addWidget(header)

        # Diagnostics container
        self.checks_frame = QFrame()
        self.checks_frame.setStyleSheet(
            "background: #18181b; border: 1px solid #27272a; border-radius: 10px; padding: 10px;"
        )
        self.checks_layout = QVBoxLayout(self.checks_frame)
        self.checks_layout.setSpacing(6)
        layout.addWidget(self.checks_frame)

        # Quick remediation row
        remediation_row = QHBoxLayout()
        self.rescan_btn = QPushButton("Re-run Diagnostics")
        self.rescan_btn.clicked.connect(self.refresh_diagnostics)
        remediation_row.addWidget(self.rescan_btn)

        self.neutralize_btn = QPushButton("Resolve Conflicts")
        self.neutralize_btn.setStyleSheet(
            "background: #d97706; color: white; border: none; border-radius: 6px; padding: 6px 12px; font-weight: 600;"
        )
        self.neutralize_btn.clicked.connect(self._on_neutralize_conflicts)
        remediation_row.addWidget(self.neutralize_btn)

        self.integrate_btn = QPushButton("Install Desktop Integration")
        self.integrate_btn.clicked.connect(self._on_install_integration)
        remediation_row.addWidget(self.integrate_btn)
        remediation_row.addStretch()
        layout.addLayout(remediation_row)

        # Preset quick-apply section
        preset_box = QFrame()
        preset_box.setStyleSheet(
            "background: #111827; border: 1px solid #1f2937; border-radius: 10px; padding: 10px;"
        )
        preset_layout = QVBoxLayout(preset_box)
        preset_lbl = QLabel("Initial Gesture Preset (Recommended):")
        preset_lbl.setStyleSheet("font-weight: 600; color: #f4f4f5; background: transparent;")
        preset_layout.addWidget(preset_lbl)

        preset_row = QHBoxLayout()
        self.preset_combo = QComboBox()
        for p in self.profile_manager.list_profiles():
            if p.is_preset:
                self.preset_combo.addItem(f"{p.name} — {p.description}", p)
        preset_row.addWidget(self.preset_combo, 1)
        preset_layout.addLayout(preset_row)
        layout.addWidget(preset_box)

        # Status & Action Buttons
        self.status_lbl = QLabel("")
        self.status_lbl.setStyleSheet("color: #38bdf8; font-size: 12px;")
        layout.addWidget(self.status_lbl)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.close_btn = QPushButton("Skip" if is_first_run else "Close")
        self.close_btn.clicked.connect(self.reject)
        btn_row.addWidget(self.close_btn)

        self.apply_finish_btn = QPushButton("Apply Preset & Finish")
        self.apply_finish_btn.setStyleSheet(
            "background: #0284c7; color: white; border: none; border-radius: 6px; padding: 8px 16px; font-weight: bold;"
        )
        self.apply_finish_btn.clicked.connect(self._on_apply_and_finish)
        btn_row.addWidget(self.apply_finish_btn)
        layout.addLayout(btn_row)

        self.refresh_diagnostics()

    def refresh_diagnostics(self) -> None:
        """Re-run doctor checks and update the diagnostic rows."""
        while self.checks_layout.count():
            item = self.checks_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        report = self.setup_manager.run_doctor()
        pm_info = PACKAGE_MANAGER_HINTS.get(report.package_manager, PACKAGE_MANAGER_HINTS["unknown"])
        pm_lbl = QLabel(f"Package Manager: {pm_info['name']}")
        pm_lbl.setStyleSheet("color: #94a3b8; font-weight: 600; background: transparent;")
        self.checks_layout.addWidget(pm_lbl)

        has_conflict = False
        for chk in report.checks:
            row_lbl = QLabel(
                f"{'✅' if chk.ok else '⚠️'} <b>{chk.name}</b>: {chk.detail}"
                + (f"<br><span style='color:#fbbf24;'>Fix: {chk.fix_hint}</span>" if (not chk.ok and chk.fix_hint) else "")
            )
            row_lbl.setWordWrap(True)
            row_lbl.setStyleSheet("background: transparent; color: #e4e4e7;")
            self.checks_layout.addWidget(row_lbl)
            if chk.id == "conflicts" and not chk.ok:
                has_conflict = True

        self.neutralize_btn.setVisible(has_conflict)

    def _on_neutralize_conflicts(self) -> None:
        for issue in self.conflict_detector.scan_all():
            if issue.has_conflict:
                self.conflict_detector.neutralize(issue.id)
        self.refresh_diagnostics()
        self.status_lbl.setText("Conflicting gesture services neutralized.")

    def _on_install_integration(self) -> None:
        paths = self.setup_manager.install_desktop_integration()
        self.status_lbl.setText(f"Installed desktop entry at {paths['desktop']}")

    def _on_apply_and_finish(self) -> None:
        profile = self.preset_combo.currentData()
        if isinstance(profile, GestureProfile):
            if self.profile_manager.apply_profile(profile, reload_compositor=True):
                self.applied_profile = profile
                self.accept()
                return
            self.status_lbl.setText("Failed to apply preset profile.")
            return
        self.accept()
