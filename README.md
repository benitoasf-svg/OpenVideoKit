# OpenVideoKit

OpenVideoKit is a small, manifest-driven Python toolkit for turning a sequence
of still images into captioned MP4 videos with FFmpeg. It is designed as a
transparent building block for repeatable short-form video workflows.

## Features

- JSON project manifest with explicit scene durations and captions
- Manifest and local media validation before rendering
- SRT subtitle generation from scene captions
- Vertical, square, or landscape output profiles
- Optional background audio track
- CLI for validation and rendering
- No Python runtime dependencies; FFmpeg is the external renderer

## Requirements

- Python 3.10 or newer
- FFmpeg with `libx264` and the `subtitles` filter available

Install FFmpeg using the package manager for your operating system, then check
that `ffmpeg -version` works in your terminal.

## Install

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install -e .
```

For development and tests:

```bash
python -m pip install -e ".[dev]"
```

## Quick start

The repository includes a self-contained example using locally generated SVG
artwork:

```bash
openvideokit validate examples/project.json
openvideokit render examples/project.json --output build/example.mp4
```

The render command writes a 1080×1920 H.264 MP4. Captions are burned into the
video and an audio track is optional.

## Manifest format

Paths are relative to the JSON manifest. Each scene uses a still image and a
duration in seconds. Caption text is optional.

```json
{
  "version": 1,
  "title": "Demo",
  "profile": { "width": 1080, "height": 1920, "fps": 30 },
  "audio": "assets/music.wav",
  "scenes": [
    { "media": "assets/one.png", "duration": 3, "caption": "First scene" },
    { "media": "assets/two.jpg", "duration": 4, "caption": "Second scene" }
  ]
}
```

`audio` can be omitted. Supported still image formats depend on the FFmpeg
build. The renderer scales each image to fit the profile, pads empty space,
normalizes frame rate, and concatenates scenes in order.

## Python API

```python
from openvideokit.core import load_manifest, build_srt
from openvideokit.render import render

project = load_manifest("examples/project.json")
print(build_srt(project["scenes"]))
render(project, "build/example.mp4")
```

## Limitations

The first release focuses on still-image scenes. It does not synthesize voice,
create animations, fetch remote media, or provide a graphical editor. Video
clips and transitions can be added in future versions with explicit manifest
schema changes.

## Development

```bash
python -m pytest
```

GitHub Actions runs the test suite on pushes and pull requests. See
[`CONTRIBUTING.md`](CONTRIBUTING.md) for contribution guidelines.

## License

MIT. See [`LICENSE`](LICENSE).
