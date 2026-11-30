"""Tests for ProfileManager."""

from pathlib import Path
from touch_flow.backend.kwin_engine import GestureAction, GestureRule, KWinInputActionsEngine
from touch_flow.backend.profile_manager import GestureProfile, ProfileManager


def test_profile_manager_presets(tmp_path: Path):
    pm = ProfileManager(profiles_dir=tmp_path)
    profiles = pm.list_profiles()
    names = [p.name for p in profiles]
    assert "macOS Precision" in names
    assert "Windows 11 Precision" in names
    assert "Power Tiling" in names


def test_profile_manager_save_and_apply(tmp_path: Path):
    config_file = tmp_path / "config.yaml"
    profiles_dir = tmp_path / "profiles"

    engine = KWinInputActionsEngine(config_path=config_file)
    pm = ProfileManager(profiles_dir=profiles_dir, kwin_engine=engine)

    custom_profile = GestureProfile(
        name="Custom Workflow",
        description="My custom rules",
        rules=[
            GestureRule(
                gesture_type="swipe",
                fingers=3,
                direction="up",
                actions=[GestureAction(kind="plasma_shortcut", target="kwin,Overview")],
            )
        ],
    )

    # Save profile
    saved = pm.save_profile(custom_profile)
    assert saved is True

    # List should now include custom profile
    listed = pm.list_profiles()
    assert any(p.name == "Custom Workflow" for p in listed)

    # Apply profile without reloading live compositor in unit test
    applied = pm.apply_profile(custom_profile, reload_compositor=False)
    assert applied is True
    assert config_file.exists()

    loaded_rules = engine.load_rules()
    assert len(loaded_rules) == 1
    assert loaded_rules[0].actions[0].target == "kwin,Overview"


def test_profile_export_and_import(tmp_path: Path):
    pm = ProfileManager(profiles_dir=tmp_path / "profiles")
    profile = GestureProfile(
        name="Shareable Setup",
        description="Exported test profile",
        rules=[
            GestureRule(
                gesture_type="pinch",
                fingers=5,
                direction="in",
                instant=True,
                actions=[GestureAction(kind="command", target="kitty")],
            )
        ],
        is_preset=True,
    )

    export_file = tmp_path / "exported" / "setup.json"
    assert pm.export_profile(profile, export_file) is True
    assert export_file.exists()

    imported = pm.import_profile(export_file)
    assert imported is not None
    assert imported.name == "Shareable Setup"
    assert imported.is_preset is False
    assert len(imported.rules) == 1
    assert imported.rules[0].fingers == 5
    assert imported.rules[0].instant is True
    assert imported.rules[0].actions[0] == GestureAction(kind="command", target="kitty")

    # Invalid / missing files return None
    bad_file = tmp_path / "bad.json"
    bad_file.write_text("{not valid json", encoding="utf-8")
    assert pm.import_profile(bad_file) is None
    assert pm.import_profile(tmp_path / "missing.json") is None
