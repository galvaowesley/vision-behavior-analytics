"""Pydantic schemas for the vision service I/O.

These form the contract between backend and webapp. Coordinates are normalized
(0-1) so the frontend can draw overlays independently of the processed frame
resolution.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from .features import Feature


class Point2D(BaseModel):
    x: float
    y: float


class Landmark(BaseModel):
    x: float
    y: float
    z: float = 0.0
    visibility: float | None = None


class BoundingBox(BaseModel):
    x: float
    y: float
    width: float
    height: float


# --------------------------------------------------------------------------- #
# Per-analyzer results
# --------------------------------------------------------------------------- #
class FaceDetectionResult(BaseModel):
    detected: bool = False
    boxes: list[BoundingBox] = Field(default_factory=list)
    count: int = 0


class GazeResult(BaseModel):
    """Eye tracking / gaze output."""

    left_iris: Point2D | None = None
    right_iris: Point2D | None = None
    # iris offset within the eye, normalized to [-1, 1]: x>0 looks right.
    gaze_x: float = 0.0
    gaze_y: float = 0.0
    # eye movement rate (normalized units per second)
    movement_rate: float = 0.0
    state: str = "unknown"  # fixation | saccade | blink | unknown
    blink: bool = False
    ear: float = 0.0  # eye aspect ratio
    # gaze behavior heuristic
    behavior: str = "unknown"  # reading | scanning | dispersed | focused | unknown


class RecognitionResult(BaseModel):
    """Face recognition against the enrolled gallery (ArcFace embeddings)."""

    recognized: bool = False
    name: str | None = None
    similarity: float = 0.0  # cosine similarity to the best gallery match


class DrowsinessResult(BaseModel):
    """Drowsiness / fatigue indicators derived from eye and mouth dynamics."""

    drowsy: bool = False
    level: str = "alert"  # alert | mild | drowsy
    score: float = 0.0  # 0-1 aggregate drowsiness score
    perclos: float = 0.0  # fraction of recent time with eyes closed
    blink_rate: float = 0.0  # blinks per minute
    eye_closure_ms: float = 0.0  # current continuous eye-closure duration
    microsleep: bool = False  # eyes closed beyond the microsleep threshold
    yawning: bool = False


class PoseResult(BaseModel):
    landmarks: list[Landmark] = Field(default_factory=list)
    detected: bool = False
    posture: str = "unknown"  # upright | leaning | slouching | unknown
    # body motion energy (normalized per second)
    motion_energy: float = 0.0


class GestureResult(BaseModel):
    left_hand: list[Landmark] = Field(default_factory=list)
    right_hand: list[Landmark] = Field(default_factory=list)
    hands_count: int = 0
    # gesticulation rate (hand motion energy per second)
    gesticulation_rate: float = 0.0
    activity: str = "still"  # still | low | moderate | high


class EmotionScore(BaseModel):
    label: str
    score: float


class EmotionResult(BaseModel):
    dominant: str = "neutral"
    scores: list[EmotionScore] = Field(default_factory=list)
    source: str = "blendshapes"  # blendshapes | onnx
    # most salient raw expressions (from blendshapes)
    expressions: list[EmotionScore] = Field(default_factory=list)


class AttentionResult(BaseModel):
    # estimated gaze point on the screen plane, normalized [0, 1]
    screen_point: Point2D | None = None
    on_screen: bool = False
    attention_score: float = 0.0  # 0-1, fraction of recent attention on screen
    dispersion_score: float = 0.0  # 0-1, gaze dispersion
    head_yaw: float = 0.0
    head_pitch: float = 0.0
    head_roll: float = 0.0


# --------------------------------------------------------------------------- #
# Full per-frame package
# --------------------------------------------------------------------------- #
class FrameResult(BaseModel):
    timestamp_ms: int
    frame_index: int = 0
    fps: float = 0.0
    process_ms: float = 0.0

    face: FaceDetectionResult = Field(default_factory=FaceDetectionResult)
    face_landmarks: list[Landmark] = Field(default_factory=list)
    gaze: GazeResult = Field(default_factory=GazeResult)
    drowsiness: DrowsinessResult = Field(default_factory=DrowsinessResult)
    recognition: RecognitionResult = Field(default_factory=RecognitionResult)
    pose: PoseResult = Field(default_factory=PoseResult)
    gesture: GestureResult = Field(default_factory=GestureResult)
    emotion: EmotionResult = Field(default_factory=EmotionResult)
    attention: AttentionResult = Field(default_factory=AttentionResult)


class SessionConfig(BaseModel):
    """Optional config the client may send when opening a WS session."""

    features: list[Feature] | None = None
    use_onnx_emotion: bool | None = None


class HealthResponse(BaseModel):
    status: str
    version: str
    models_ready: bool
    missing_models: list[str] = Field(default_factory=list)
