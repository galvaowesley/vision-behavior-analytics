"""Emotion / facial expression analyzer.

Default path maps MediaPipe blendshapes to a small set of expressions (no extra
dependencies, very cheap on CPU). An optional ONNX FER model (FER+ 8 classes)
can be enabled via settings for finer-grained emotion classification.
"""

from __future__ import annotations

import numpy as np

from ..config import Settings
from ..schemas import EmotionResult, EmotionScore
from .base import Analyzer, FrameContext, blendshape_scores

# FER+ class order for the ONNX emotion-ferplus model.
FERPLUS_LABELS = [
    "neutral",
    "happy",
    "surprise",
    "sad",
    "angry",
    "disgust",
    "fear",
    "contempt",
]


def _blendshape_emotion(scores: dict[str, float]) -> EmotionResult:
    """Maps blendshape activations to coarse emotion scores."""
    smile = (scores.get("mouthSmileLeft", 0.0) + scores.get("mouthSmileRight", 0.0)) / 2.0
    frown = (scores.get("mouthFrownLeft", 0.0) + scores.get("mouthFrownRight", 0.0)) / 2.0
    brow_down = (scores.get("browDownLeft", 0.0) + scores.get("browDownRight", 0.0)) / 2.0
    brow_up = scores.get("browInnerUp", 0.0)
    eye_wide = (scores.get("eyeWideLeft", 0.0) + scores.get("eyeWideRight", 0.0)) / 2.0
    jaw_open = scores.get("jawOpen", 0.0)

    emotions = {
        "happy": smile,
        "surprise": (eye_wide + jaw_open + brow_up) / 3.0,
        "angry": brow_down,
        "sad": (frown + brow_up) / 2.0,
    }
    emotions["neutral"] = max(0.0, 1.0 - max(emotions.values(), default=0.0))

    ranked = sorted(emotions.items(), key=lambda kv: kv[1], reverse=True)
    top_expressions = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:5]
    return EmotionResult(
        dominant=ranked[0][0],
        scores=[EmotionScore(label=k, score=float(v)) for k, v in ranked],
        source="blendshapes",
        expressions=[EmotionScore(label=k, score=float(v)) for k, v in top_expressions],
    )


class _OnnxFer:
    """Thin wrapper around an ONNX FER+ session (grayscale 64x64 input)."""

    def __init__(self, model_path: str):
        import onnxruntime as ort

        self._session = ort.InferenceSession(model_path, providers=["CPUExecutionProvider"])
        self._input = self._session.get_inputs()[0].name

    def predict(self, face_gray: np.ndarray) -> EmotionResult:
        blob = face_gray.astype(np.float32).reshape(1, 1, 64, 64)
        logits = self._session.run(None, {self._input: blob})[0][0]
        exp = np.exp(logits - logits.max())
        probs = exp / exp.sum()
        ranked = sorted(
            zip(FERPLUS_LABELS, probs, strict=False), key=lambda kv: kv[1], reverse=True
        )
        return EmotionResult(
            dominant=ranked[0][0],
            scores=[EmotionScore(label=k, score=float(v)) for k, v in ranked],
            source="onnx",
        )


def _face_crop_gray(ctx: FrameContext) -> np.ndarray | None:
    """Crops and resizes the face region to a 64x64 grayscale image."""
    import cv2

    xs = [lm.x for lm in ctx.face_landmarks]
    ys = [lm.y for lm in ctx.face_landmarks]
    x0 = max(int(min(xs) * ctx.width), 0)
    x1 = min(int(max(xs) * ctx.width), ctx.width)
    y0 = max(int(min(ys) * ctx.height), 0)
    y1 = min(int(max(ys) * ctx.height), ctx.height)
    if x1 <= x0 or y1 <= y0:
        return None
    crop = ctx.rgb[y0:y1, x0:x1]
    gray = cv2.cvtColor(crop, cv2.COLOR_RGB2GRAY)
    return cv2.resize(gray, (64, 64))


class EmotionAnalyzer(Analyzer):
    """Produces emotion scores from blendshapes, optionally via an ONNX model."""

    name = "emotion"

    def __init__(self, settings: Settings):
        self._onnx: _OnnxFer | None = None
        if settings.use_onnx_emotion:
            model = settings.model_path(settings.onnx_emotion_model)
            if model.exists():
                self._onnx = _OnnxFer(str(model))

    def run(self, ctx: FrameContext) -> EmotionResult:
        """Returns the emotion result for the current frame."""
        if not ctx.has_face():
            return EmotionResult()
        if self._onnx is not None:
            face = _face_crop_gray(ctx)
            if face is not None:
                return self._onnx.predict(face)
        return _blendshape_emotion(blendshape_scores(ctx.blendshapes))
