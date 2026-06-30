"""MediaPipe Face Landmarker runner (478 landmarks + iris + 52 blendshapes).

Runs the model **once** per frame and publishes the raw results on the
``FrameContext`` so gaze, emotion and attention can reuse them (CPU efficiency).
"""

from __future__ import annotations

import numpy as np

import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

from ..config import Settings
from ..schemas import Landmark
from .base import Analyzer, FrameContext


class FaceMeshAnalyzer(Analyzer):
    """Runs the Face Landmarker and shares its output via the frame context."""

    name = "face_mesh"

    def __init__(self, settings: Settings):
        model = settings.model_path(settings.face_landmarker_model)
        options = vision.FaceLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(model)),
            running_mode=vision.RunningMode.VIDEO,
            num_faces=1,
            min_face_detection_confidence=0.5,
            min_tracking_confidence=0.5,
            output_face_blendshapes=True,
            output_facial_transformation_matrixes=True,
        )
        self._landmarker = vision.FaceLandmarker.create_from_options(options)

    def run(self, ctx: FrameContext) -> list[Landmark]:
        """Runs inference, populates the shared context and returns landmarks.

        Args:
            ctx: The current frame context (mutated in place).

        Returns:
            The face landmarks as serializable schema objects.
        """
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=ctx.rgb)
        result = self._landmarker.detect_for_video(mp_image, ctx.timestamp_ms)
        ctx.face_result = result

        if result.face_landmarks:
            ctx.face_landmarks = result.face_landmarks[0]
        if result.face_blendshapes:
            ctx.blendshapes = result.face_blendshapes[0]
        if result.facial_transformation_matrixes:
            ctx.transform_matrix = np.array(
                result.facial_transformation_matrixes[0]
            ).reshape(4, 4)

        return [
            Landmark(x=float(lm.x), y=float(lm.y), z=float(lm.z)) for lm in ctx.face_landmarks
        ]

    def close(self) -> None:
        self._landmarker.close()
