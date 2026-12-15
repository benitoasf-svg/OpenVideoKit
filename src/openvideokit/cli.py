"""Command line entry point."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .core import ManifestError, build_srt, load_manifest, resolve_media
from .render import render


def main() -> None:
    parser = argparse.ArgumentParser(prog="openvideokit", description="Render short videos from a JSON manifest.")
    parser.add_argument("--version", action="version", version=f"OpenVideoKit {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate_parser = subparsers.add_parser("validate", help="check a manifest and its media files")
    validate_parser.add_argument("manifest")
    render_parser = subparsers.add_parser("render", help="render a manifest to an MP4 file")
    render_parser.add_argument("manifest")
    render_parser.add_argument("-o", "--output", required=True)
    args = parser.parse_args()
    try:
        manifest = load_manifest(args.manifest)
        root = Path(manifest["_root"])
        for scene in manifest["scenes"]:
            resolve_media(root, scene["media"])
        if manifest.get("audio"):
            resolve_media(root, manifest["audio"])
        if args.command == "validate":
            print(f"Valid manifest: {len(manifest['scenes'])} scene(s), {sum(float(s['duration']) for s in manifest['scenes']):g}s total")
        else:
            output = render(manifest, args.output)
            print(f"Rendered: {output}")
    except ManifestError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc


if __name__ == "__main__":
    main()
