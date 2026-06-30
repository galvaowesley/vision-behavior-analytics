"""Pipeline smoke test on a synthetic frame (requires the model files)."""

from __future__ import annotations

import numpy as np
import pytest

from app.config import get_settings
from app.features import Feature
from app.schemas import FrameResult

settings = get_settings()
_models_present = all(
    settings.model_path(m).exists()
    for m in (
        settings.face_landmarker_model,
        settings.pose_landmarker_model,
        settings.hand_landmarker_model,
        settings.face_detector_model,
    )
)
pytestmark = pytest.mark.skipif(
    not _models_present, reason="model files not downloaded (run scripts/download_models.py)"
)


def test_no_face_frame_is_handled():
    from app.pipeline import Pipeline

    pipeline = Pipeline(settings, set(Feature))
    try:
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        result = pipeline.process(frame, 640, 480, 0)
    finally:
        pipeline.close()

    assert isinstance(result, FrameResult)
    assert result.face_landmarks == []
    assert result.gaze.state == "unknown"
    assert result.recognition.recognized is False
    assert result.process_ms >= 0
