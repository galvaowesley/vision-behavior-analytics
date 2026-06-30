"""Central configuration for the vision service.

Values are read from environment variables (prefix ``VBA_``) or a ``.env`` file.
Defaults favor CPU execution: moderate resolution and FPS, with heavy models
(pose, hands) optionally throttled via ``pose_every_n`` / ``hands_every_n``.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BACKEND_DIR / "app" / "models"


class Settings(BaseSettings):
    """Runtime parameters for the framework."""

    model_config = SettingsConfigDict(env_prefix="VBA_", env_file=".env", extra="ignore")

    # --- Server ---
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])

    # --- Frame processing ---
    target_fps: int = 12  # pipeline throttle target for live sessions
    max_width: int = 640  # downscale frames before inference
    max_height: int = 480
    jpeg_quality: int = 70  # quality the client uses when sending frames

    # --- Enabled analyzers ---
    enable_face_detection: bool = True
    enable_face_mesh: bool = True
    enable_gaze: bool = True
    enable_pose: bool = True
    enable_gesture: bool = True
    enable_emotion: bool = True
    enable_attention: bool = True

    # Run heavy models every N frames (1 = every frame) to save CPU.
    pose_every_n: int = 1
    hands_every_n: int = 1

    # --- Emotion ---
    use_onnx_emotion: bool = False  # optional layer; requires a downloaded FER model
    onnx_emotion_model: str = "fer_emotion.onnx"

    # --- Face recognition (ArcFace) ---
    arcface_model: str = "arcface.onnx"
    recognition_threshold: float = 0.35  # cosine similarity for a positive match
    recognition_every_n: int = 10  # identity is stable; run ArcFace every N frames

    # --- Temporal metrics ---
    metrics_window_seconds: float = 5.0

    # --- Models ---
    models_dir: Path = MODELS_DIR
    face_landmarker_model: str = "face_landmarker.task"
    pose_landmarker_model: str = "pose_landmarker_lite.task"
    hand_landmarker_model: str = "hand_landmarker.task"
    face_detector_model: str = "blaze_face_short_range.tflite"

    def model_path(self, filename: str) -> Path:
        """Returns the absolute path to a model asset under ``models_dir``."""
        return self.models_dir / filename


@lru_cache
def get_settings() -> Settings:
    """Returns a cached ``Settings`` instance."""
    return Settings()
