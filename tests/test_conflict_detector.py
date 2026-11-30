"""Tests for ConflictDetector."""

from pathlib import Path
from touch_flow.backend.conflict_detector import ConflictDetector


def test_conflict_detector_scan():
    detector = ConflictDetector()
    issues = detector.scan_all()
    assert len(issues) >= 3
    ids = [i.id for i in issues]
    assert "touchegg" in ids
    assert "libinput-gestures" in ids
    assert "fusuma" in ids


def test_neutralize_autostart_override(tmp_path: Path):
    detector = ConflictDetector()
    user_autostart = tmp_path / "touchegg.desktop"

    # Mock the user_autostart path for touchegg
    for d in detector.KNOWN_DAEMONS:
        if d["id"] == "touchegg":
            d["user_autostart"] = user_autostart

    ok = detector.neutralize("touchegg")
    assert ok is True
    assert user_autostart.exists()
    content = user_autostart.read_text(encoding="utf-8")
    assert "Hidden=true" in content
