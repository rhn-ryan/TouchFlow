"""System dependency diagnostics, XDG desktop integration, and first-run setup."""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional

from touch_flow.backend.conflict_detector import ConflictDetector
from touch_flow.backend.detector import detect_desktop_environment, detect_touchpads


PACKAGE_MANAGER_HINTS: Dict[str, Dict[str, str]] = {
    "pacman": {
        "name": "pacman (Arch / EndeavourOS)",
        "system_deps": "sudo pacman -S --needed python python-pyside6 python-yaml qt6-tools",
        "inputactions": "yay -S inputactions-kwin  # or paru -S inputactions-kwin",
    },
    "apt": {
        "name": "apt (Debian / Ubuntu)",
        "system_deps": "sudo apt update && sudo apt install -y python3 python3-pyside6 python3-yaml qt6-tools-dev-tools",
        "inputactions": "Build or install inputactions-kwin from KDE/GitHub releases.",
    },
    "dnf": {
        "name": "dnf (Fedora)",
        "system_deps": "sudo dnf install -y python3 python3-pyside6 python3-pyyaml qt6-qttools",
        "inputactions": "Install inputactions-kwin from COPR or build from source.",
    },
    "unknown": {
        "name": "Unknown package manager",
        "system_deps": "pip install PySide6 pyyaml (and install qt6-tools / qdbus6 via your distro)",
        "inputactions": "Install inputactions-kwin for KDE Plasma Wayland.",
    },
}


def detect_package_manager(which_fn: Callable[[str], Optional[str]] = shutil.which) -> str:
    """Detect the host Linux distribution package manager."""
    if which_fn("pacman"):
        return "pacman"
    if which_fn("apt-get") or which_fn("apt"):
        return "apt"
    if which_fn("dnf"):
        return "dnf"
    return "unknown"


@dataclass
class DependencyCheck:
    """Single environment or dependency diagnostic result."""

    id: str
    name: str
    ok: bool
    detail: str
    fix_hint: str = ""


@dataclass
class DoctorReport:
    """Aggregated system health and dependency diagnostic report."""

    package_manager: str
    checks: List[DependencyCheck] = field(default_factory=list)

    @property
    def all_ok(self) -> bool:
        return all(c.ok for c in self.checks)

    @property
    def missing_count(self) -> int:
        return sum(1 for c in self.checks if not c.ok)


class SystemSetupManager:
    """Manages dependency checks, XDG desktop/icon/systemd files, and first-run state."""

    def __init__(
        self,
        data_home: Optional[Path] = None,
        config_home: Optional[Path] = None,
        kwin_config_path: Optional[Path] = None,
    ):
        self.data_home = data_home or (Path.home() / ".local" / "share")
        self.config_home = config_home or (Path.home() / ".config")
        self.kwin_config_path = kwin_config_path or (self.config_home / "inputactions" / "config.yaml")

        self.applications_dir = self.data_home / "applications"
        self.icons_dir = self.data_home / "icons" / "hicolor" / "scalable" / "apps"
        self.systemd_user_dir = self.config_home / "systemd" / "user"

    def is_first_run(self) -> bool:
        """Return True if TouchFlow has not yet configured gesture rules on this system."""
        return not self.kwin_config_path.exists()

    def run_doctor(
        self,
        which_fn: Callable[[str], Optional[str]] = shutil.which,
    ) -> DoctorReport:
        """Run full dependency, hardware, compositor, and conflict diagnostics."""
        pkg_mgr = detect_package_manager(which_fn=which_fn)
        hints = PACKAGE_MANAGER_HINTS.get(pkg_mgr, PACKAGE_MANAGER_HINTS["unknown"])
        checks: List[DependencyCheck] = []

        # 1. Python PySide6
        has_pyside = importlib.util.find_spec("PySide6") is not None
        checks.append(
            DependencyCheck(
                id="pyside6",
                name="PySide6 (Qt6 GUI)",
                ok=has_pyside,
                detail="Installed" if has_pyside else "Missing PySide6 Python package",
                fix_hint="" if has_pyside else hints["system_deps"],
            )
        )

        # 2. PyYAML
        has_yaml = importlib.util.find_spec("yaml") is not None
        checks.append(
            DependencyCheck(
                id="pyyaml",
                name="PyYAML",
                ok=has_yaml,
                detail="Installed" if has_yaml else "Missing pyyaml Python package",
                fix_hint="" if has_yaml else hints["system_deps"],
            )
        )

        # 3. qdbus6 / qdbus
        qdbus_bin = which_fn("qdbus6") or which_fn("qdbus")
        checks.append(
            DependencyCheck(
                id="qdbus",
                name="KWin D-Bus CLI (qdbus6/qdbus)",
                ok=bool(qdbus_bin),
                detail=f"Found at {qdbus_bin}" if qdbus_bin else "qdbus6/qdbus not found in PATH",
                fix_hint="" if qdbus_bin else hints["system_deps"],
            )
        )

        # 4. Touchpad hardware
        touchpads = detect_touchpads()
        checks.append(
            DependencyCheck(
                id="touchpad",
                name="Touchpad Hardware",
                ok=len(touchpads) > 0,
                detail=touchpads[0].name if touchpads else "No touchpad detected in /proc/bus/input/devices",
                fix_hint="" if touchpads else "Ensure a touchpad is connected and readable.",
            )
        )

        # 5. Desktop environment & InputActions
        env = detect_desktop_environment()
        de_ok = env.desktop != "KDE" or env.has_kwin_dbus or env.has_inputactions_kwin
        checks.append(
            DependencyCheck(
                id="desktop_env",
                name="Desktop & Compositor",
                ok=de_ok,
                detail=env.details,
                fix_hint="" if de_ok else hints["inputactions"],
            )
        )

        # 6. Conflicting daemons
        conflicts = [c for c in ConflictDetector().scan_all() if c.has_conflict]
        checks.append(
            DependencyCheck(
                id="conflicts",
                name="Conflicting Gesture Daemons",
                ok=len(conflicts) == 0,
                detail=(
                    "None active"
                    if not conflicts
                    else f"Active conflicts: {', '.join(c.name for c in conflicts)}"
                ),
                fix_hint="" if not conflicts else "Run 'touch-flow --neutralize-conflicts' or use the Health Wizard.",
            )
        )

        return DoctorReport(package_manager=pkg_mgr, checks=checks)

    @staticmethod
    def generate_desktop_entry(exec_cmd: str = "touch-flow", icon_name: str = "touch-flow") -> str:
        """Generate XDG .desktop application entry content."""
        return (
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=TouchFlow\n"
            "GenericName=Multi-Touch Gesture Manager\n"
            "Comment=Universal Linux multi-touch gesture manager\n"
            f"Exec={exec_cmd}\n"
            f"Icon={icon_name}\n"
            "Terminal=false\n"
            "Categories=Settings;System;Utility;Qt;\n"
            "Keywords=touchpad;gestures;libinput;wayland;kde;\n"
            "StartupNotify=true\n"
        )

    @staticmethod
    def generate_svg_icon() -> str:
        """Generate a clean scalable SVG application icon for TouchFlow."""
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">\n'
            '  <rect x="8" y="16" width="112" height="96" rx="18" fill="#18181b" stroke="#38bdf8" stroke-width="4"/>\n'
            '  <line x1="64" y1="92" x2="64" y2="112" stroke="#3f3f46" stroke-width="3"/>\n'
            '  <circle cx="40" cy="58" r="10" fill="#38bdf8" fill-opacity="0.9"/>\n'
            '  <circle cx="64" cy="52" r="10" fill="#38bdf8"/>\n'
            '  <circle cx="88" cy="58" r="10" fill="#38bdf8" fill-opacity="0.9"/>\n'
            "</svg>\n"
        )

    @staticmethod
    def generate_systemd_service(exec_cmd: str = "touch-flow") -> str:
        """Generate a rootless systemd user service to keep conflicts neutralized on login."""
        return (
            "[Unit]\n"
            "Description=TouchFlow Gesture Environment Guard\n"
            "After=graphical-session.target\n"
            "\n"
            "[Service]\n"
            "Type=oneshot\n"
            f"ExecStart={exec_cmd} --neutralize-conflicts\n"
            "RemainAfterExit=yes\n"
            "\n"
            "[Install]\n"
            "WantedBy=graphical-session.target\n"
        )

    def install_desktop_integration(
        self,
        exec_cmd: Optional[str] = None,
        enable_systemd: bool = True,
    ) -> Dict[str, Path]:
        """Install .desktop entry, SVG icon, and systemd user unit."""
        resolved_exec = exec_cmd or shutil.which("touch-flow") or f"{sys.executable} -m touch_flow.main"

        self.applications_dir.mkdir(parents=True, exist_ok=True)
        self.icons_dir.mkdir(parents=True, exist_ok=True)
        self.systemd_user_dir.mkdir(parents=True, exist_ok=True)

        desktop_path = self.applications_dir / "touch-flow.desktop"
        icon_path = self.icons_dir / "touch-flow.svg"
        service_path = self.systemd_user_dir / "touch-flow.service"

        desktop_path.write_text(self.generate_desktop_entry(exec_cmd=resolved_exec), encoding="utf-8")
        icon_path.write_text(self.generate_svg_icon(), encoding="utf-8")
        service_path.write_text(self.generate_systemd_service(exec_cmd=resolved_exec), encoding="utf-8")

        if enable_systemd and shutil.which("systemctl"):
            try:
                subprocess.run(
                    ["systemctl", "--user", "daemon-reload"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                    timeout=3.0,
                )
                subprocess.run(
                    ["systemctl", "--user", "enable", "touch-flow.service"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                    timeout=3.0,
                )
            except Exception:
                pass

        return {
            "desktop": desktop_path,
            "icon": icon_path,
            "service": service_path,
        }
