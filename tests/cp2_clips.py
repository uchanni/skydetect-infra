"""Coordinates are defined on the original MOV. Translate them exactly once."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREFLIGHT = ROOT / "evidence/20261204_cp2_preflight"


def load_clip(key):
    fixture = json.loads((PREFLIGHT / "clips.json").read_text())[key]
    path = Path(fixture["path"]).expanduser()
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != fixture["sha256"]:
            raise ValueError(f"Clip {key} does not match the approved file")
    return path, fixture


def upload_geometry(fixture, upload):
    stream = fixture["stream"]
    md = upload["metadata"]
    if int(md["frame_count"]) != int(stream["nb_frames"]):
        raise ValueError("Frame count changed during upload")
    width, height = md["width"], md["height"]
    if not (
        width > 0
        and height > 0
        and width * stream["height"] == height * stream["width"]
    ):
        raise ValueError("Unexpected upload aspect ratio")
    sx, sy = width / stream["width"], height / stream["height"]
    return [
        value * scale for value, scale in zip(fixture["roi_xywh"], (sx, sy, sx, sy))
    ]
