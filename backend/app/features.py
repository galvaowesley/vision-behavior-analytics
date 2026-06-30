"""Feature registry.

Each vision capability is an independently selectable feature. Clients query the
catalog (``GET /api/features``) and enable only the subset that fits their app.
Some features depend on others (e.g. gaze needs the face mesh); ``resolve`` adds
those dependencies automatically.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel


class Feature(StrEnum):
    FACE_DETECTION = "face_detection"
    FACE_MESH = "face_mesh"
    GAZE = "gaze"
    DROWSINESS = "drowsiness"
    POSE = "pose"
    GESTURE = "gesture"
    EMOTION = "emotion"
    ATTENTION = "attention"
    RECOGNITION = "recognition"


class FeatureInfo(BaseModel):
    """Catalog entry describing a single feature."""

    id: Feature
    label: str
    description: str
    depends_on: list[Feature] = []
    output_field: str  # corresponding field in FrameResult


CATALOG: list[FeatureInfo] = [
    FeatureInfo(
        id=Feature.FACE_DETECTION,
        label="Face detection",
        description="Detects face bounding boxes (count and position).",
        output_field="face",
    ),
    FeatureInfo(
        id=Feature.FACE_MESH,
        label="Face mesh",
        description="478 facial landmarks with iris; base for gaze, emotion, drowsiness and attention.",
        output_field="face_landmarks",
    ),
    FeatureInfo(
        id=Feature.GAZE,
        label="Eye tracking",
        description="Iris-based gaze offset, eye movement rate and reading/dispersion behavior.",
        depends_on=[Feature.FACE_MESH],
        output_field="gaze",
    ),
    FeatureInfo(
        id=Feature.DROWSINESS,
        label="Drowsiness",
        description="Fatigue indicators: PERCLOS, blink rate, microsleep and yawning.",
        depends_on=[Feature.FACE_MESH],
        output_field="drowsiness",
    ),
    FeatureInfo(
        id=Feature.POSE,
        label="Pose estimation",
        description="33 body landmarks, posture classification and motion energy.",
        output_field="pose",
    ),
    FeatureInfo(
        id=Feature.GESTURE,
        label="Gesticulation",
        description="Hand landmarks and gesticulation rate.",
        output_field="gesture",
    ),
    FeatureInfo(
        id=Feature.EMOTION,
        label="Emotion",
        description="Facial expression from blendshapes, with an optional ONNX FER model.",
        depends_on=[Feature.FACE_MESH],
        output_field="emotion",
    ),
    FeatureInfo(
        id=Feature.ATTENTION,
        label="Screen attention",
        description="Estimated on-screen gaze point, attention/dispersion scores and heatmap.",
        depends_on=[Feature.FACE_MESH, Feature.GAZE],
        output_field="attention",
    ),
    FeatureInfo(
        id=Feature.RECOGNITION,
        label="Face recognition",
        description="Identifies the person against an enrolled gallery using ArcFace embeddings.",
        depends_on=[Feature.FACE_MESH],
        output_field="recognition",
    ),
]

_BY_ID: dict[Feature, FeatureInfo] = {f.id: f for f in CATALOG}

DEFAULT_FEATURES: set[Feature] = set(Feature)


def info(feature: Feature) -> FeatureInfo:
    """Returns the catalog entry for a feature."""
    return _BY_ID[feature]


def resolve(requested: set[Feature]) -> set[Feature]:
    """Expands a requested set to include all transitive dependencies."""
    resolved: set[Feature] = set()
    stack = list(requested)
    while stack:
        feature = stack.pop()
        if feature in resolved:
            continue
        resolved.add(feature)
        stack.extend(_BY_ID[feature].depends_on)
    return resolved
