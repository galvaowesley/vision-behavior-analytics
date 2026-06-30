"""Download the model assets into ``app/models/``.

Run with ``uv run python scripts/download_models.py`` (or inside an active env).
Existing files are skipped. The optional ONNX FER emotion model is not
downloaded here; see the README to enable ``VBA_USE_ONNX_EMOTION``.
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import httpx

MODELS_DIR = Path(__file__).resolve().parent.parent / "app" / "models"
BASE = "https://storage.googleapis.com/mediapipe-models"

# Required MediaPipe models.
MODELS = {
    "face_landmarker.task": f"{BASE}/face_landmarker/face_landmarker/float16/1/face_landmarker.task",
    "pose_landmarker_lite.task": f"{BASE}/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task",
    "hand_landmarker.task": f"{BASE}/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
    "blaze_face_short_range.tflite": f"{BASE}/face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite",
}

# ArcFace embedding model for face recognition. Extracted from the InsightFace
# "buffalo_s" pack (lightweight MobileFaceNet, ~13 MB).
ARCFACE_DEST = "arcface.onnx"
ARCFACE_ZIP_URL = "https://github.com/deepinsight/insightface/releases/download/v0.7/buffalo_s.zip"
ARCFACE_ZIP_MEMBER = "w600k_mbf.onnx"


def _download(name: str, url: str) -> None:
    dest = MODELS_DIR / name
    if dest.exists():
        print(f"[skip] {name} already present")
        return
    print(f"[download] {name}")
    with httpx.stream("GET", url, follow_redirects=True, timeout=120) as response:
        response.raise_for_status()
        with open(dest, "wb") as fh:
            for chunk in response.iter_bytes():
                fh.write(chunk)


def _download_arcface() -> None:
    dest = MODELS_DIR / ARCFACE_DEST
    if dest.exists():
        print(f"[skip] {ARCFACE_DEST} already present")
        return
    print(f"[download] {ARCFACE_DEST} (from buffalo_s pack)")
    response = httpx.get(ARCFACE_ZIP_URL, follow_redirects=True, timeout=240)
    response.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        member = next(n for n in archive.namelist() if n.endswith(ARCFACE_ZIP_MEMBER))
        dest.write_bytes(archive.read(member))


def main() -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    for name, url in MODELS.items():
        _download(name, url)
    try:
        _download_arcface()
    except Exception as exc:  # noqa: BLE001 - recognition is optional
        print(f"[warn] could not fetch {ARCFACE_DEST}: {exc}. Face recognition will be disabled.")
    print(f"Models ready in {MODELS_DIR}")


if __name__ == "__main__":
    main()
