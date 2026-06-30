"""Face recognition via ArcFace embeddings.

The face is aligned to the ArcFace template using five points derived from the
MediaPipe landmarks (already computed by the face mesh), embedded with a shared
ONNX ArcFace model, and matched against the enrolled gallery by cosine
similarity. The embedder is a process-wide singleton; if the model file is
absent, recognition degrades gracefully to "not recognized".
"""

from __future__ import annotations

import cv2
import numpy as np

from ..config import Settings
from ..recognition_store import get_gallery
from ..schemas import RecognitionResult
from .base import Analyzer, FrameContext

# ArcFace 5-point reference template for a 112x112 aligned face.
ARCFACE_TEMPLATE = np.array(
    [
        [38.2946, 51.6963],  # image-left eye
        [73.5318, 51.5014],  # image-right eye
        [56.0252, 71.7366],  # nose tip
        [41.5493, 92.3655],  # image-left mouth corner
        [70.7299, 92.2041],  # image-right mouth corner
    ],
    dtype=np.float32,
)


def _five_points(landmarks, width: int, height: int) -> np.ndarray:
    """Extracts the ArcFace alignment points (in pixels) from face landmarks."""

    def px(idx: int) -> np.ndarray:
        return np.array([landmarks[idx].x * width, landmarks[idx].y * height])

    image_left_eye = (px(33) + px(133)) / 2.0  # person's right eye
    image_right_eye = (px(263) + px(362)) / 2.0  # person's left eye
    return np.array(
        [image_left_eye, image_right_eye, px(1), px(61), px(291)], dtype=np.float32
    )


def align_face(rgb: np.ndarray, landmarks, width: int, height: int) -> np.ndarray | None:
    """Warps the face to a 112x112 ArcFace-aligned crop."""
    src = _five_points(landmarks, width, height)
    matrix, _ = cv2.estimateAffinePartial2D(src, ARCFACE_TEMPLATE, method=cv2.LMEDS)
    if matrix is None:
        return None
    return cv2.warpAffine(rgb, matrix, (112, 112), borderValue=0.0)


class ArcFaceEmbedder:
    """ONNX ArcFace model producing L2-normalized 512-d embeddings."""

    def __init__(self, model_path: str):
        import onnxruntime as ort

        self._session = ort.InferenceSession(model_path, providers=["CPUExecutionProvider"])
        self._input = self._session.get_inputs()[0].name

    def embed(self, face_rgb: np.ndarray) -> np.ndarray:
        blob = ((face_rgb.astype(np.float32) - 127.5) / 127.5).transpose(2, 0, 1)[None]
        vec = self._session.run(None, {self._input: blob})[0][0]
        return vec / (np.linalg.norm(vec) + 1e-9)


_embedder: ArcFaceEmbedder | None = None


def get_embedder(settings: Settings) -> ArcFaceEmbedder | None:
    """Returns the shared ArcFace embedder, or None if the model is missing."""
    global _embedder
    if _embedder is None:
        path = settings.model_path(settings.arcface_model)
        if not path.exists():
            return None
        _embedder = ArcFaceEmbedder(str(path))
    return _embedder


def embed_face(rgb, landmarks, width, height, embedder: ArcFaceEmbedder) -> np.ndarray | None:
    """Aligns and embeds a single face; returns None if alignment fails."""
    face = align_face(rgb, landmarks, width, height)
    if face is None:
        return None
    return embedder.embed(face)


def compute_enrollment_embedding(
    bgr: np.ndarray, settings: Settings, embedder: ArcFaceEmbedder
) -> np.ndarray | None:
    """Runs the face mesh on a base image and returns its embedding, or None.

    Returns None when no face is detected in the image.
    """
    from ..frame_utils import prepare
    from .face_mesh import FaceMeshAnalyzer

    rgb, width, height = prepare(bgr, settings)
    face_mesh = FaceMeshAnalyzer(settings)
    try:
        ctx = FrameContext(rgb, width, height, 0, 0, 1.0 / settings.target_fps)
        face_mesh.run(ctx)
    finally:
        face_mesh.close()
    if not ctx.has_face():
        return None
    return embed_face(rgb, ctx.face_landmarks, width, height, embedder)


class RecognitionAnalyzer(Analyzer):
    """Matches the current face against the enrolled gallery."""

    name = "recognition"

    def __init__(self, settings: Settings):
        self._settings = settings
        self._embedder = get_embedder(settings)
        self._gallery = get_gallery()

    def run(self, ctx: FrameContext) -> RecognitionResult:
        if self._embedder is None or not ctx.has_face() or self._gallery.is_empty():
            return RecognitionResult()
        embedding = embed_face(ctx.rgb, ctx.face_landmarks, ctx.width, ctx.height, self._embedder)
        if embedding is None:
            return RecognitionResult()
        name, similarity = self._gallery.identify(
            embedding, self._settings.recognition_threshold
        )
        return RecognitionResult(recognized=name is not None, name=name, similarity=similarity)
