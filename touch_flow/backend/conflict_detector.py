"""Conflict detector and remediation engine for Linux gesture daemons."""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional


@dataclass
class ConflictIssue:
    """Represents a detected conflicting gesture software or daemon."""

    id: str
    name: str
    is_running: bool
    is_autostart_active: bool
    is_service_active: bool
    description: str
    recommendation: str

    @property
    def has_conflict(self) -> bool:
        return self.is_running or self.is_autostart_active or self.is_service_active


class ConflictDetector:
    """Scans and safely neutralizes competing or legacy gesture daemons."""

    KNOWN_DAEMONS = [
        {
            "id": "touchegg",
            "name": "Touchégg",
            "process_name": "touchegg",
            "service_name": "touchegg.service",
            "system_autostart": "/etc/xdg/autostart/touchegg.desktop",
            "user_autostart": Path.home() / ".config" / "autostart" / "touchegg.desktop",
            "desc": "Legacy X11/Wayland gesture daemon. Conflicts with KWin Wayland libinput gestures.",
        },
        {
            "id": "libinput-gestures",
            "name": "libinput-gestures",
            "process_name": "libinput-gestures",
            "service_name": "libinput-gestures.service",
            "system_autostart": "/etc/xdg/autostart/libinput-gestures.desktop",
            "user_autostart": Path.home() / ".config" / "autostart" / "libinput-gestures.desktop",
            "desc": "Custom libinput parser daemon. Can cause double gesture dispatch.",
        },
        {
            "id": "fusuma",
            "name": "Fusuma",
            "process_name": "fusuma",
            "service_name": "fusuma.service",
            "system_autostart": None,
            "user_autostart": Path.home() / ".config" / "autostart" / "fusuma.desktop",
            "desc": "Ruby-based multi-touch gesture engine.",
        },
    ]

    def scan_all(self) -> List[ConflictIssue]:
        """Scan system for all known conflicting services."""
        issues: List[ConflictIssue] = []

        for item in self.KNOWN_DAEMONS:
            proc_name = item["process_name"]
            is_running = self._check_process(proc_name)

            # Check service status
            srv_name = item.get("service_name")
            is_srv = self._check_service(srv_name) if srv_name else False

            # Check autostart
            is_autostart = self._check_autostart(
                system_path=item.get("system_autostart"),
                user_path=item.get("user_autostart"),
            )

            rec = (
                f"Neutralize {item['name']} by disabling user autostart and stopping process."
                if (is_running or is_autostart or is_srv)
                else "Clean; no active conflict."
            )

            issue = ConflictIssue(
                id=item["id"],
                name=item["name"],
                is_running=is_running,
                is_autostart_active=is_autostart,
                is_service_active=is_srv,
                description=item["desc"],
                recommendation=rec,
            )
            issues.append(issue)

        return issues

    def neutralize(self, conflict_id: str) -> bool:
        """Safely neutralize a conflicting daemon without deleting system files."""
        matched = next((d for d in self.KNOWN_DAEMONS if d["id"] == conflict_id), None)
        if not matched:
            return False

        success = True

        # 1. Kill running process if active
        proc_name = matched["process_name"]
        if self._check_process(proc_name):
            try:
                subprocess.run(["pkill", "-9", "-f", proc_name], check=False)
            except Exception:
                success = False

        # 2. Disable user autostart by writing override with Hidden=true
        user_autostart = matched.get("user_autostart")
        if isinstance(user_autostart, Path):
            try:
                user_autostart.parent.mkdir(parents=True, exist_ok=True)
                override_content = (
                    "[Desktop Entry]\n"
                    "Type=Application\n"
                    f"Name={matched['name']}\n"
                    "Hidden=true\n"
                    "X-GNOME-Autostart-enabled=false\n"
                    "X-KDE-autostart-after=none\n"
                )
                user_autostart.write_text(override_content, encoding="utf-8")
            except Exception:
                success = False

        # 3. Disable user service if active
        srv_name = matched.get("service_name")
        if srv_name:
            try:
                subprocess.run(
                    ["systemctl", "--user", "stop", srv_name],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                )
            except Exception:
                pass

        return success

    def _check_process(self, proc_name: str) -> bool:
        try:
            res = subprocess.run(
                ["pgrep", "-f", proc_name],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )
            return res.returncode == 0 and bool(res.stdout.strip())
        except Exception:
            return False

    def _check_service(self, srv_name: str) -> bool:
        try:
            res = subprocess.run(
                ["systemctl", "is-active", srv_name],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )
            if res.returncode == 0:
                return True
            res_user = subprocess.run(
                ["systemctl", "--user", "is-active", srv_name],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )
            return res_user.returncode == 0
        except Exception:
            return False

    def _check_autostart(self, system_path: Optional[str], user_path: Optional[Path]) -> bool:
        # Check user override first
        if user_path and user_path.exists():
            try:
                text = user_path.read_text(encoding="utf-8", errors="replace")
                if "Hidden=true" in text or "X-GNOME-Autostart-enabled=false" in text:
                    return False
                return True
            except Exception:
                pass

        # Check system autostart
        if system_path and Path(system_path).exists():
            return True

        return False
