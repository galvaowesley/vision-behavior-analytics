"""MediaPipe Face Detector (BlazeFace) runner — fast bbox / multi-face."""

from __future__ import annotations

import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

from ..config import Settings
from ..schemas import BoundingBox, FaceDetectionResult
from .base import Analyzer, FrameContext


class FaceDetectionAnalyzer(Analyzer):
    """Detects face bounding boxes and exposes them normalized to [0, 1]."""

    name = "face_detection"

    def __init__(self, settings: Settings):
        model = settings.model_path(settings.face_detector_model)
        options = vision.FaceDetectorOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(model)),
            running_mode=vision.RunningMode.VIDEO,
            min_detection_confidence=0.5,
        )
        self._detector = vision.FaceDetector.create_from_options(options)

    def run(self, ctx: FrameContext) -> FaceDetectionResult:
        """Detects faces and returns normalized bounding boxes."""
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=ctx.rgb)
        result = self._detector.detect_for_video(mp_image, ctx.timestamp_ms)
        ctx.face_detection_result = result

        boxes = [
            BoundingBox(
                x=det.bounding_box.origin_x / ctx.width,
                y=det.bounding_box.origin_y / ctx.height,
                width=det.bounding_box.width / ctx.width,
                height=det.bounding_box.height / ctx.height,
            )
            for det in result.detections
        ]
        return FaceDetectionResult(detected=bool(boxes), boxes=boxes, count=len(boxes))

    def close(self) -> None:
        self._detector.close()
