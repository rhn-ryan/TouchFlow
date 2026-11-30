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
