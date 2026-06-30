"""Frame decoding and preparation shared by the live and video paths."""

from __future__ import annotations

import cv2
import numpy as np

from .config import Settings


def decode_jpeg(data: bytes) -> np.ndarray | None:
    """Decodes JPEG/PNG bytes into a BGR image, or None if invalid."""
    buf = np.frombuffer(data, dtype=np.uint8)
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)


def prepare(bgr: np.ndarray, settings: Settings) -> tuple[np.ndarray, int, int]:
    """Downscales to the inference resolution and converts BGR to RGB.

    Args:
        bgr: Source BGR image.
        settings: Runtime settings (``max_width`` / ``max_height``).

    Returns:
        A tuple ``(rgb, width, height)`` at the inference resolution.
    """
    h, w = bgr.shape[:2]
    scale = min(settings.max_width / w, settings.max_height / h, 1.0)
    if scale < 1.0:
        bgr = cv2.resize(bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    return np.ascontiguousarray(rgb), rgb.shape[1], rgb.shape[0]
