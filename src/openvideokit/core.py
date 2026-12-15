"""Validation and SRT helpers for OpenVideoKit manifests."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


class ManifestError(ValueError):
    """Raised when a project manifest is invalid."""


def load_manifest(path: str | Path) -> dict[str, Any]:
    """Load a JSON manifest and resolve its media paths relative to the file."""
    manifest_path = Path(path).expanduser().resolve()
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ManifestError(f"Cannot read manifest: {exc}") from exc
    validate_manifest(data)
    data["_root"] = str(manifest_path.parent)
    return data


def validate_manifest(data: Any) -> None:
    """Validate the supported manifest schema and local media references."""
    if not isinstance(data, dict):
        raise ManifestError("Manifest must be a JSON object")
    if data.get("version") != 1:
        raise ManifestError("'version' must be 1")
    if not isinstance(data.get("title"), str) or not data["title"].strip():
        raise ManifestError("'title' must be a non-empty string")
    profile = data.get("profile")
    if not isinstance(profile, dict):
        raise ManifestError("'profile' must be an object")
    width, height, fps = profile.get("width"), profile.get("height"), profile.get("fps")
    if not all(isinstance(v, int) and v > 0 for v in (width, height, fps)):
        raise ManifestError("profile width, height, and fps must be positive integers")
    if not isinstance(data.get("scenes"), list) or not data["scenes"]:
        raise ManifestError("'scenes' must be a non-empty array")
    for index, scene in enumerate(data["scenes"], 1):
        if not isinstance(scene, dict):
            raise ManifestError(f"scene {index} must be an object")
        duration = scene.get("duration")
        if not isinstance(duration, (int, float)) or duration <= 0:
            raise ManifestError(f"scene {index} duration must be greater than zero")
        media = scene.get("media")
        if not isinstance(media, str) or not media.strip():
            raise ManifestError(f"scene {index} needs a media path")
        if scene.get("caption") is not None and not isinstance(scene["caption"], str):
            raise ManifestError(f"scene {index} caption must be a string")
    audio = data.get("audio")
    if audio is not None and not isinstance(audio, str):
        raise ManifestError("'audio' must be a path string")


def resolve_media(root: str | Path, relative_path: str) -> Path:
    """Resolve a manifest media path and require that it points to a file."""
    path = (Path(root) / relative_path).resolve()
    if not path.is_file():
        raise ManifestError(f"Media file does not exist: {relative_path}")
    return path


def srt_timestamp(seconds: float) -> str:
    """Convert seconds to an SRT timestamp, rounded to milliseconds."""
    milliseconds = round(seconds * 1000)
    hours, milliseconds = divmod(milliseconds, 3_600_000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    whole_seconds, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02}:{minutes:02}:{whole_seconds:02},{milliseconds:03}"


def build_srt(scenes: list[dict[str, Any]]) -> str:
    """Build one caption cue per scene that has non-empty caption text."""
    blocks: list[str] = []
    cursor = 0.0
    cue = 1
    for scene in scenes:
        duration = float(scene["duration"])
        caption = scene.get("caption", "")
        if caption and caption.strip():
            blocks.append(
                f"{cue}\n{srt_timestamp(cursor)} --> {srt_timestamp(cursor + duration)}\n{caption.strip()}"
            )
            cue += 1
        cursor += duration
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def safe_subtitle_text(path: Path) -> str:
    """Return an FFmpeg subtitles filter path with special chars escaped."""
    value = str(path.resolve()).replace("\\", "\\\\")
    value = value.replace(":", r"\:").replace("'", r"\'")
    return re.sub(r"([,\[\]])", r"\\\1", value)
