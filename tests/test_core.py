import pytest

from openvideokit.core import ManifestError, build_srt, srt_timestamp, validate_manifest


def sample():
    return {
        "version": 1,
        "title": "Sample",
        "profile": {"width": 1080, "height": 1920, "fps": 30},
        "scenes": [
            {"media": "assets/one.png", "duration": 2, "caption": "First"},
            {"media": "assets/two.png", "duration": 1.5},
            {"media": "assets/three.png", "duration": 0.75, "caption": "Last"},
        ],
    }


def test_valid_manifest():
    validate_manifest(sample())


def test_rejects_empty_scenes():
    manifest = sample()
    manifest["scenes"] = []
    with pytest.raises(ManifestError, match="non-empty"):
        validate_manifest(manifest)


def test_rejects_non_positive_duration():
    manifest = sample()
    manifest["scenes"][0]["duration"] = 0
    with pytest.raises(ManifestError, match="greater than zero"):
        validate_manifest(manifest)


def test_srt_skips_uncaptioned_scene():
    cues = build_srt(sample()["scenes"])
    assert "00:00:00,000 --> 00:00:02,000" in cues
    assert "00:00:03,500 --> 00:00:04,250" in cues
    assert "First" in cues and "Last" in cues
    assert "00:00:02,000 --> 00:00:03,500" not in cues


def test_timestamp_rounds_milliseconds():
    assert srt_timestamp(3661.2346) == "01:01:01,235"
