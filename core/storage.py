"""Local JSON storage for demo profiles, user state, and export/import bundles."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
DEMO_DIR = BASE_DIR / "data" / "demo"
USER_DIR = BASE_DIR / "data" / "user"


def load_demo_profiles(demo_dir: Path = DEMO_DIR) -> list[dict[str, Any]]:
    """Load all synthetic demo student profiles sorted by filename."""
    profiles: list[dict[str, Any]] = []
    if not demo_dir.exists():
        return profiles
    for path in sorted(demo_dir.glob("*.json")):
        with path.open("r", encoding="utf-8") as f:
            profiles.append(json.load(f))
    return profiles


def read_json_safe(path: Path, default: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    """Read JSON safely; if corrupt, rename to .bak and return default with a warning."""
    if not path.exists():
        return dict(default), None
    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("Expected JSON object")
        return data, None
    except Exception:
        bak_path = path.with_suffix(path.suffix + ".bak")
        try:
            if bak_path.exists():
                bak_path.unlink()
            path.rename(bak_path)
            return dict(default), f"Corrupt {path.name} was backed up to {bak_path.name}; started fresh."
        except OSError:
            return dict(default), f"Corrupt {path.name} could not be read; started fresh."


def save_user_state(
    profile: dict[str, Any],
    progress: dict[str, Any],
    user_dir: Path | None = None,
) -> None:
    """Persist local profile.json and progress.json in git-ignored data/user/."""
    target_dir = user_dir or USER_DIR
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
        with (target_dir / "profile.json").open("w", encoding="utf-8") as f:
            json.dump(profile, f, indent=2)
        with (target_dir / "progress.json").open("w", encoding="utf-8") as f:
            json.dump(progress, f, indent=2)
    except OSError:
        # Gracefully skip disk persistence on read-only cloud filesystems
        pass


def load_user_state(user_dir: Path | None = None) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    """Load local profile.json and progress.json with corrupt-file protection."""
    target_dir = user_dir or USER_DIR
    warnings: list[str] = []
    profile, w1 = read_json_safe(target_dir / "profile.json", {})
    progress, w2 = read_json_safe(target_dir / "progress.json", {})
    if w1:
        warnings.append(w1)
    if w2:
        warnings.append(w2)
    return profile, progress, warnings


def export_bundle(profile: dict[str, Any], progress: dict[str, Any]) -> str:
    """Serialize profile + progress into a single downloadable CareerPath AI JSON bundle."""
    bundle = {
        "app": "CareerPath AI",
        "version": "1.0",
        "profile": profile,
        "progress": progress,
    }
    return json.dumps(bundle, indent=2)


def import_bundle(raw_text: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """Parse and validate an exported CareerPath AI JSON bundle."""
    data = json.loads(raw_text)
    if not isinstance(data, dict) or data.get("app") != "CareerPath AI":
        raise ValueError("Not a valid CareerPath AI export file.")
    profile = data.get("profile")
    progress = data.get("progress")
    if not isinstance(profile, dict) or not isinstance(progress, dict):
        raise ValueError("Missing profile or progress section.")
    return profile, progress
