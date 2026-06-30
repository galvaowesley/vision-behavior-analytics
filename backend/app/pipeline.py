"""Frame processing pipeline.

Instantiates only the analyzers for the enabled features and runs them in
dependency order. The Face Landmarker runs once per frame and feeds gaze,
drowsiness, emotion and attention. Heavy models (pose, hands) can be throttled
to every N frames to save CPU.
"""

from __future__ import annotations

import time

import numpy as np

from .analyzers.attention import AttentionAnalyzer
from .analyzers.base import FrameContext
from .analyzers.drowsiness import DrowsinessAnalyzer
from .analyzers.emotion import EmotionAnalyzer
from .analyzers.face_detection import FaceDetectionAnalyzer
from .analyzers.face_mesh import FaceMeshAnalyzer
from .analyzers.gaze import GazeAnalyzer
from .analyzers.gesture import GestureAnalyzer
from .analyzers.pose import PoseAnalyzer
from .analyzers.recognition import RecognitionAnalyzer
from .config import Settings
from .features import Feature, resolve
from .schemas import FrameResult, GestureResult, PoseResult, RecognitionResult


class Pipeline:
    """Runs the enabled vision analyzers over a stream of frames."""

    def __init__(self, settings: Settings, features: set[Feature]):
        self.settings = settings
        self.features = resolve(features)
        f = self.features

        self._face_mesh = FaceMeshAnalyzer(settings) if Feature.FACE_MESH in f else None
        self._face_detection = (
            FaceDetectionAnalyzer(settings) if Feature.FACE_DETECTION in f else None
        )
        self._gaze = GazeAnalyzer(settings) if Feature.GAZE in f else None
        self._drowsiness = DrowsinessAnalyzer(settings) if Feature.DROWSINESS in f else None
        self._emotion = EmotionAnalyzer(settings) if Feature.EMOTION in f else None
        self._attention = AttentionAnalyzer(settings) if Feature.ATTENTION in f else None
        self._pose = PoseAnalyzer(settings) if Feature.POSE in f else None
        self._gesture = GestureAnalyzer(settings) if Feature.GESTURE in f else None
        self._recognition = RecognitionAnalyzer(settings) if Feature.RECOGNITION in f else None

        self._frame_index = 0
        self._last_ts: int | None = None
        self._last_pose = PoseResult()
        self._last_gesture = GestureResult()
        self._last_recognition = RecognitionResult()

    def process(self, rgb: np.ndarray, width: int, height: int, timestamp_ms: int) -> FrameResult:
        """Processes one RGB frame and returns the per-frame result.

        Args:
            rgb: RGB image at inference resolution.
            width: Frame width in pixels.
            height: Frame height in pixels.
            timestamp_ms: Frame timestamp; forced to strictly increase.
        """
        start = time.perf_counter()
        ts, dt = self._tick(timestamp_ms)
        ctx = FrameContext(rgb, width, height, ts, self._frame_index, dt)
        result = FrameResult(timestamp_ms=ts, frame_index=self._frame_index)

        if self._face_mesh is not None:
            result.face_landmarks = self._face_mesh.run(ctx)
        if self._face_detection is not None:
            result.face = self._face_detection.run(ctx)
        if self._gaze is not None:
            result.gaze = self._gaze.run(ctx)
        if self._drowsiness is not None:
            result.drowsiness = self._drowsiness.run(ctx)
        if self._emotion is not None:
            result.emotion = self._emotion.run(ctx)
        if self._attention is not None:
            result.attention = self._attention.run(ctx, result.gaze.gaze_x, result.gaze.gaze_y)
        if self._pose is not None:
            if self._frame_index % self.settings.pose_every_n == 0:
                self._last_pose = self._pose.run(ctx)
            result.pose = self._last_pose
        if self._gesture is not None:
            if self._frame_index % self.settings.hands_every_n == 0:
                self._last_gesture = self._gesture.run(ctx)
            result.gesture = self._last_gesture
        if self._recognition is not None:
            if self._frame_index % self.settings.recognition_every_n == 0:
                self._last_recognition = self._recognition.run(ctx)
            result.recognition = self._last_recognition

        result.process_ms = (time.perf_counter() - start) * 1000.0
        result.fps = 1.0 / dt if dt > 0 else 0.0
        self._frame_index += 1
        return result

    def _tick(self, timestamp_ms: int) -> tuple[int, float]:
        """Enforces monotonic timestamps and returns (timestamp, dt_seconds)."""
        ts = timestamp_ms
        if self._last_ts is not None and ts <= self._last_ts:
            ts = self._last_ts + 1
        if self._last_ts is None:
            dt = 1.0 / self.settings.target_fps
        else:
            dt = max((ts - self._last_ts) / 1000.0, 1e-3)
        self._last_ts = ts
        return ts, dt

    def close(self) -> None:
        """Releases all MediaPipe model resources."""
        for analyzer in (
            self._face_mesh,
            self._face_detection,
            self._pose,
            self._gesture,
        ):
            if analyzer is not None:
                analyzer.close()
