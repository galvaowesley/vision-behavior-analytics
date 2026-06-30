"""MediaPipe Pose Landmarker runner (33 landmarks) plus posture and motion."""

from __future__ import annotations

import numpy as np

import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

from ..config import Settings
from ..schemas import Landmark, PoseResult
from .base import Analyzer, FrameContext

# BlazePose indices: shoulders 11/12, hips 23/24.
L_SHOULDER, R_SHOULDER = 11, 12
L_HIP, R_HIP = 23, 24


class PoseAnalyzer(Analyzer):
    """Estimates body pose, posture and motion energy."""

    name = "pose"

    def __init__(self, settings: Settings):
        model = settings.model_path(settings.pose_landmarker_model)
        options = vision.PoseLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(model)),
            running_mode=vision.RunningMode.VIDEO,
            num_poses=1,
            min_pose_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self._landmarker = vision.PoseLandmarker.create_from_options(options)
        self.reset()

    def reset(self) -> None:
        self._prev: np.ndarray | None = None

    def run(self, ctx: FrameContext) -> PoseResult:
        """Runs pose inference and returns posture and motion energy."""
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=ctx.rgb)
        result = self._landmarker.detect_for_video(mp_image, ctx.timestamp_ms)
        ctx.pose_result = result

        if not result.pose_landmarks:
            self._prev = None
            return PoseResult(detected=False, posture="unknown")

        raw = result.pose_landmarks[0]
        landmarks = [
            Landmark(
                x=float(lm.x),
                y=float(lm.y),
                z=float(lm.z),
                visibility=float(getattr(lm, "visibility", 0.0)),
            )
            for lm in raw
        ]
        return PoseResult(
            landmarks=landmarks,
            detected=True,
            posture=self._classify_posture(raw),
            motion_energy=self._motion_energy(raw, ctx.dt),
        )

    def _motion_energy(self, raw, dt: float) -> float:
        """Returns the mean per-landmark displacement speed since last frame."""
        pts = np.array([[lm.x, lm.y] for lm in raw], dtype=np.float64)
        energy = 0.0
        if self._prev is not None and dt > 0 and self._prev.shape == pts.shape:
            energy = float(np.linalg.norm(pts - self._prev, axis=1).mean() / dt)
        self._prev = pts
        return energy

    @staticmethod
    def _classify_posture(raw) -> str:
        """Classifies posture as upright, leaning or slouching."""
        ls = np.array([raw[L_SHOULDER].x, raw[L_SHOULDER].y])
        rs = np.array([raw[R_SHOULDER].x, raw[R_SHOULDER].y])
        lh = np.array([raw[L_HIP].x, raw[L_HIP].y])
        rh = np.array([raw[R_HIP].x, raw[R_HIP].y])
        shoulder_mid = (ls + rs) / 2.0
        hip_mid = (lh + rh) / 2.0

        lean = abs(shoulder_mid[0] - hip_mid[0])  # horizontal trunk offset
        shoulder_tilt = abs(ls[1] - rs[1])  # shoulder height difference

        if lean > 0.08:
            return "leaning"
        if shoulder_tilt > 0.06:
            return "slouching"
        return "upright"

    def close(self) -> None:
        self._landmarker.close()
