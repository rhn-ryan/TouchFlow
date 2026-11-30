"""Profile manager for saving, loading, and switching gesture configurations."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from touch_flow.backend.kwin_engine import GestureAction, GestureRule, KWinInputActionsEngine
from touch_flow.backend.presets import BUILTIN_PRESETS


@dataclass
class GestureProfile:
    """Represents a named gesture profile."""

    name: str
    description: str = ""
    rules: List[GestureRule] = field(default_factory=list)
    is_preset: bool = False

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "is_preset": self.is_preset,
            "rules": [r.to_dict() for r in self.rules],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "GestureProfile":
        rules = [GestureRule.from_dict(r) for r in data.get("rules", [])]
        return cls(
            name=data.get("name", "Unnamed Profile"),
            description=data.get("description", ""),
            rules=rules,
            is_preset=data.get("is_preset", False),
        )


class ProfileManager:
    """Manages built-in and user-created gesture profiles."""

    DEFAULT_PROFILES_DIR = Path.home() / ".config" / "touchflow" / "profiles"

    def __init__(
        self,
        profiles_dir: Optional[Path] = None,
        kwin_engine: Optional[KWinInputActionsEngine] = None,
    ):
        self.profiles_dir = profiles_dir or self.DEFAULT_PROFILES_DIR
        self.kwin_engine = kwin_engine or KWinInputActionsEngine()

    def list_profiles(self) -> List[GestureProfile]:
        """List all available presets and saved user profiles."""
        profiles: List[GestureProfile] = []

        # 1. Built-in presets
        for key, preset in BUILTIN_PRESETS.items():
            profiles.append(
                GestureProfile(
                    name=preset["name"],
                    description=preset["description"],
                    rules=preset["generator"](),
                    is_preset=True,
                )
            )

        # 2. Saved user profiles
        if self.profiles_dir.exists():
            for p_file in sorted(self.profiles_dir.glob("*.json")):
                try:
                    data = json.loads(p_file.read_text(encoding="utf-8"))
                    profiles.append(GestureProfile.from_dict(data))
                except Exception:
                    pass

        return profiles

    def save_profile(self, profile: GestureProfile) -> bool:
        """Save a custom user profile to disk."""
        try:
            self.profiles_dir.mkdir(parents=True, exist_ok=True)
            safe_filename = "".join(c for c in profile.name if c.isalnum() or c in ("-", "_")).lower()
            file_path = self.profiles_dir / f"{safe_filename}.json"
            file_path.write_text(json.dumps(profile.to_dict(), indent=2), encoding="utf-8")
            return True
        except Exception:
            return False

    def get_current_active_profile(self) -> GestureProfile:
        """Load currently active rules from the system."""
        rules = self.kwin_engine.load_rules()
        return GestureProfile(
            name="Current Active",
            description="Currently active gesture bindings in system.",
            rules=rules,
            is_preset=False,
        )

    def apply_profile(self, profile: GestureProfile, reload_compositor: bool = True) -> bool:
        """Write profile rules to the system and reload compositor."""
        saved = self.kwin_engine.save_rules(profile.rules, backup=True)
        if saved and reload_compositor:
            self.kwin_engine.reload_kwin()
        return saved

    def export_profile(self, profile: GestureProfile, dest_path: Path) -> bool:
        """Export a GestureProfile to a standalone JSON file."""
        try:
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            payload = profile.to_dict()
            payload["is_preset"] = False
            dest_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            return True
        except Exception:
            return False

    def import_profile(self, src_path: Path) -> Optional[GestureProfile]:
        """Import and validate a GestureProfile from a JSON file."""
        if not src_path.exists():
            return None
        try:
            data = json.loads(src_path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or "rules" not in data or not isinstance(data["rules"], list):
                return None
            profile = GestureProfile.from_dict(data)
            profile.is_preset = False
            return profile
        except Exception:
            return None
