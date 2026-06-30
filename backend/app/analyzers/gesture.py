"""MediaPipe Hand Landmarker runner plus gesticulation rate.

Gesticulation is estimated from the wrist speed of each detected hand, tracked
by handedness across frames.
"""

from __future__ import annotations

import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

from ..config import Settings
from ..schemas import GestureResult, Landmark
from .base import Analyzer, FrameContext

WRIST = 0


def _to_landmarks(raw) -> list[Landmark]:
    return [Landmark(x=float(lm.x), y=float(lm.y), z=float(lm.z)) for lm in raw]


class GestureAnalyzer(Analyzer):
    """Detects hands and estimates how much the person is gesticulating."""

    name = "gesture"

    def __init__(self, settings: Settings):
        model = settings.model_path(settings.hand_landmarker_model)
        options = vision.HandLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(model)),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=2,
            min_hand_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self._landmarker = vision.HandLandmarker.create_from_options(options)
        self.reset()

    def reset(self) -> None:
        self._prev_wrists: dict[str, np.ndarray] = {}

    def run(self, ctx: FrameContext) -> GestureResult:
        """Runs hand inference and returns hands and gesticulation rate."""
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=ctx.rgb)
        result = self._landmarker.detect_for_video(mp_image, ctx.timestamp_ms)
        ctx.hand_result = result

        if not result.hand_landmarks:
            self._prev_wrists.clear()
            return GestureResult()

        left: list[Landmark] = []
        right: list[Landmark] = []
        speeds: list[float] = []
        wrists: dict[str, np.ndarray] = {}

        for raw, handedness in zip(result.hand_landmarks, result.handedness, strict=False):
            label = handedness[0].category_name  # "Left" or "Right"
            if label == "Left":
                left = _to_landmarks(raw)
            else:
                right = _to_landmarks(raw)

            wrist = np.array([raw[WRIST].x, raw[WRIST].y])
            wrists[label] = wrist
            prev = self._prev_wrists.get(label)
            if prev is not None and ctx.dt > 0:
                speeds.append(float(np.linalg.norm(wrist - prev) / ctx.dt))

        self._prev_wrists = wrists
        rate = float(np.mean(speeds)) if speeds else 0.0
        return GestureResult(
            left_hand=left,
            right_hand=right,
            hands_count=len(result.hand_landmarks),
            gesticulation_rate=rate,
            activity=self._activity(rate),
        )

    @staticmethod
    def _activity(rate: float) -> str:
        if rate < 0.05:
            return "still"
        if rate < 0.2:
            return "low"
        if rate < 0.5:
            return "moderate"
        return "high"

    def close(self) -> None:
        self._landmarker.close()
