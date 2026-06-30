"""Shared per-frame context and facial landmark indices.

``FrameContext`` carries the image and the raw MediaPipe model outputs. Runners
fill the ``*_raw`` fields; transformers consume them. This lets the Face
Landmarker run **once** per frame and feed gaze, emotion and attention.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

# --------------------------------------------------------------------------- #
# Landmark indices (MediaPipe Face Mesh / Face Landmarker, 478 points)
# --------------------------------------------------------------------------- #
# Iris points exist when the model includes refine landmarks (face_landmarker.task).
RIGHT_IRIS_CENTER = 468
LEFT_IRIS_CENTER = 473
RIGHT_IRIS = (469, 470, 471, 472)
LEFT_IRIS = (474, 475, 476, 477)

# Eye corners and top/bottom (for gaze offset and EAR).
RIGHT_EYE = {"outer": 33, "inner": 133, "top": 159, "bottom": 145, "top2": 158, "bottom2": 153}
LEFT_EYE = {"outer": 263, "inner": 362, "top": 386, "bottom": 374, "top2": 385, "bottom2": 380}

# EAR below this means the eye is considered closed (shared by gaze and drowsiness).
EAR_CLOSED_THRESHOLD = 0.18


@dataclass
class FrameContext:
    """Everything passed between analyzers for a single frame.

    Attributes:
        rgb: RGB image (H, W, 3) already resized to inference resolution.
        width: Frame width in pixels.
        height: Frame height in pixels.
        timestamp_ms: Strictly increasing timestamp for MediaPipe VIDEO mode.
        frame_index: Sequential frame counter within the session.
        dt: Seconds elapsed since the previous frame (always > 0).
        face_result: Raw FaceLandmarker result.
        face_detection_result: Raw FaceDetector result.
        pose_result: Raw PoseLandmarker result.
        hand_result: Raw HandLandmarker result.
        face_landmarks: Convenience list of the first face's landmarks.
        blendshapes: Convenience list of the first face's blendshape categories.
        transform_matrix: 4x4 facial transformation matrix (head pose).
    """

    rgb: np.ndarray
    width: int
    height: int
    timestamp_ms: int
    frame_index: int
    dt: float

    face_result: Any | None = None
    face_detection_result: Any | None = None
    pose_result: Any | None = None
    hand_result: Any | None = None

    face_landmarks: list[Any] = field(default_factory=list)
    blendshapes: list[Any] = field(default_factory=list)
    transform_matrix: np.ndarray | None = None

    def has_face(self) -> bool:
        """Returns True if a face mesh was detected this frame."""
        return bool(self.face_landmarks)


def lm_xy(landmarks: list[Any], idx: int) -> np.ndarray:
    """Returns the normalized (x, y) coordinate of a landmark."""
    lm = landmarks[idx]
    return np.array([lm.x, lm.y], dtype=np.float64)


def iris_center(landmarks: list[Any], center_idx: int, ring: tuple[int, ...]) -> np.ndarray:
    """Returns the iris center, falling back to the ring mean if needed.

    Args:
        landmarks: Face landmark list.
        center_idx: Index of the iris center point.
        ring: Indices of the iris boundary points.

    Returns:
        Normalized (x, y) iris center.
    """
    if center_idx < len(landmarks):
        return lm_xy(landmarks, center_idx)
    pts = np.array([[landmarks[i].x, landmarks[i].y] for i in ring])
    return pts.mean(axis=0)


def eye_aspect_ratio(landmarks: list[Any], eye: dict[str, int]) -> float:
    """Computes the eye aspect ratio (vertical opening over horizontal width).

    Args:
        landmarks: Face landmark list.
        eye: Mapping with keys ``outer``, ``inner``, ``top``, ``bottom``,
            ``top2``, ``bottom2``.

    Returns:
        The EAR value; lower means a more closed eye.
    """
    top = lm_xy(landmarks, eye["top"])
    bottom = lm_xy(landmarks, eye["bottom"])
    top2 = lm_xy(landmarks, eye["top2"])
    bottom2 = lm_xy(landmarks, eye["bottom2"])
    outer = lm_xy(landmarks, eye["outer"])
    inner = lm_xy(landmarks, eye["inner"])
    horizontal = np.linalg.norm(outer - inner) + 1e-6
    vertical = (np.linalg.norm(top - bottom) + np.linalg.norm(top2 - bottom2)) / 2.0
    return float(vertical / horizontal)


def blendshape_scores(blendshapes: list[Any]) -> dict[str, float]:
    """Maps blendshape category names to their scores."""
    return {b.category_name: b.score for b in blendshapes}


class Analyzer:
    """Common interface. ``reset`` clears temporal state between sessions."""

    name: str = "analyzer"

    def reset(self) -> None:  # pragma: no cover - default no-op
        pass

    def close(self) -> None:  # pragma: no cover - default no-op
        pass
