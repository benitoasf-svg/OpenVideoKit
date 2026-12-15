"""FFmpeg command construction and rendering."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from .core import ManifestError, build_srt, resolve_media, safe_subtitle_text


def build_command(manifest: dict[str, Any], output: str | Path, subtitle_file: Path | None = None) -> list[str]:
    """Build an FFmpeg command that normalizes and concatenates still scenes."""
    root = Path(manifest["_root"])
    width, height, fps = (manifest["profile"][key] for key in ("width", "height", "fps"))
    command = ["ffmpeg", "-hide_banner", "-y"]
    for scene in manifest["scenes"]:
        command += ["-loop", "1", "-t", str(scene["duration"]), "-i", str(resolve_media(root, scene["media"]))]
    audio_path = None
    if manifest.get("audio"):
        audio_path = resolve_media(root, manifest["audio"])
        command += ["-i", str(audio_path)]
    filters: list[str] = []
    for index in range(len(manifest["scenes"])):
        filters.append(
            f"[{index}:v]scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},format=yuv420p,"
            f"trim=duration={manifest['scenes'][index]['duration']},setpts=PTS-STARTPTS[v{index}]"
        )
    labels = "".join(f"[v{i}]" for i in range(len(manifest["scenes"])))
    filters.append(f"{labels}concat=n={len(manifest['scenes'])}:v=1:a=0[vout]")
    if subtitle_file:
        filters.append(f"[vout]subtitles='{safe_subtitle_text(subtitle_file)}'[vfinal]")
        video_label = "vfinal"
    else:
        video_label = "vout"
    command += ["-filter_complex", ";".join(filters), "-map", f"[{video_label}]"]
    if audio_path:
        audio_index = len(manifest["scenes"])
        total = sum(float(scene["duration"]) for scene in manifest["scenes"])
        command += ["-map", f"{audio_index}:a:0", "-t", str(total), "-shortest", "-c:a", "aac", "-b:a", "192k"]
    else:
        command += ["-an"]
    command += ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-movflags", "+faststart", str(output)]
    return command


def render(manifest: dict[str, Any], output: str | Path) -> Path:
    """Render a manifest to MP4 using the local FFmpeg executable."""
    executable = shutil.which("ffmpeg")
    if not executable:
        raise ManifestError("FFmpeg was not found. Install FFmpeg and ensure it is on PATH.")
    target = Path(output).expanduser().resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="openvideokit-") as temp_dir:
        subtitle_file = Path(temp_dir) / "captions.srt"
        subtitle_text = build_srt(manifest["scenes"])
        subtitle_path = subtitle_file if subtitle_text else None
        if subtitle_path:
            subtitle_path.write_text(subtitle_text, encoding="utf-8")
        command = build_command(manifest, target, subtitle_path)
        command[0] = executable
        result = subprocess.run(command, check=False, capture_output=True, text=True)
        if result.returncode:
            message = result.stderr[-3000:].strip() or "FFmpeg failed without an error message"
            raise ManifestError(message)
    return target
