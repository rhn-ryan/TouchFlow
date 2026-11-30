"""Main CLI and GUI entry point for TouchFlow."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

# Ensure package root is in sys.path when executed directly
pkg_root = str(Path(__file__).resolve().parent.parent)
if pkg_root not in sys.path:
    sys.path.insert(0, pkg_root)

from typing import Optional

from touch_flow.backend.conflict_detector import ConflictDetector
from touch_flow.backend.detector import detect_desktop_environment, detect_touchpads
from touch_flow.backend.profile_manager import ProfileManager
from touch_flow.backend.setup_manager import PACKAGE_MANAGER_HINTS, SystemSetupManager


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="touch-flow",
        description="Universal Linux Multi-Touch Gesture Manager",
    )
    parser.add_argument(
        "--list-presets",
        action="store_true",
        help="List available built-in and saved gesture profiles",
    )
    parser.add_argument(
        "--apply-preset",
        metavar="PRESET",
        help="Apply a specific preset (e.g., 'macos', 'windows11', 'tiling')",
    )
    parser.add_argument(
        "--scan-conflicts",
        action="store_true",
        help="Scan system for conflicting background gesture services",
    )
    parser.add_argument(
        "--neutralize-conflicts",
        action="store_true",
        help="Neutralize any detected conflicting gesture services",
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Print detected touchpad and desktop environment information",
    )
    parser.add_argument(
        "--doctor",
        action="store_true",
        help="Run system dependency, compositor, and conflict diagnostics",
    )
    parser.add_argument(
        "--setup",
        action="store_true",
        help="Install desktop entry, icon, and systemd user service integration",
    )
    parser.add_argument(
        "--gui",
        action="store_true",
        help="Launch graphical configuration interface (default if no args)",
    )

    args = parser.parse_args()
    pm = ProfileManager()
    cd = ConflictDetector()
    setup_mgr = SystemSetupManager()

    if args.doctor:
        report = setup_mgr.run_doctor()
        pm_info = PACKAGE_MANAGER_HINTS.get(report.package_manager, PACKAGE_MANAGER_HINTS["unknown"])
        print(f"TouchFlow Doctor (Package Manager: {pm_info['name']})")
        for chk in report.checks:
            tag = "OK" if chk.ok else "WARN"
            print(f"  [{tag}] {chk.name}: {chk.detail}")
            if not chk.ok and chk.fix_hint:
                print(f"         Fix: {chk.fix_hint}")
        return 0 if report.all_ok else 1

    if args.setup:
        paths = setup_mgr.install_desktop_integration()
        print("TouchFlow desktop integration installed:")
        print(f"  Desktop Entry: {paths['desktop']}")
        print(f"  Icon:          {paths['icon']}")
        print(f"  Systemd Unit:  {paths['service']}")
        return 0

    if args.status:
        env = detect_desktop_environment()
        tps = detect_touchpads()
        print(f"Desktop Environment: {env.details}")
        print(f"KWin D-Bus Support: {env.has_kwin_dbus}")
        print(f"InputActions Support: {env.has_inputactions_kwin}")
        print(f"Detected Touchpads: {len(tps)}")
        for tp in tps:
            print(f"  - {tp.name} (event: {tp.event_node})")
        return 0

    if args.list_presets:
        profiles = pm.list_profiles()
        print("Available TouchFlow Profiles:")
        for p in profiles:
            tag = "[Preset]" if p.is_preset else "[Custom]"
            print(f"  {tag} {p.name}: {p.description} ({len(p.rules)} rules)")
        return 0

    if args.scan_conflicts:
        issues = cd.scan_all()
        print("Conflict Scanner Report:")
        for i in issues:
            state = "CONFLICT ACTIVE" if i.has_conflict else "CLEAN"
            print(f"  [{state}] {i.name}: {i.recommendation}")
        return 0

    if args.neutralize_conflicts:
        issues = cd.scan_all()
        neutralized = 0
        for i in issues:
            if i.has_conflict:
                if cd.neutralize(i.id):
                    print(f"Successfully neutralized {i.name}")
                    neutralized += 1
        if neutralized == 0:
            print("No conflicting services detected to neutralize.")
        return 0

    if args.apply_preset:
        profiles = pm.list_profiles()
        match = next(
            (p for p in profiles if args.apply_preset.lower() in p.name.lower()),
            None,
        )
        if not match:
            print(f"Error: preset '{args.apply_preset}' not found.")
            return 1
        ok = pm.apply_profile(match, reload_compositor=True)
        if ok:
            print(f"Successfully applied profile '{match.name}' to system.")
            return 0
        else:
            print(f"Failed to apply profile '{match.name}'.")
            return 1

    # Default to GUI
    try:
        from PySide6.QtWidgets import QApplication
        from touch_flow.gui.main_window import TouchFlowMainWindow

        app = QApplication(sys.argv)
        app.setApplicationName("TouchFlow")
        window = TouchFlowMainWindow()
        window.show()
        return app.exec()
    except ImportError:
        print("PySide6 is required for the GUI. Run: pip install PySide6")
        return 1


if __name__ == "__main__":
    sys.exit(main())
