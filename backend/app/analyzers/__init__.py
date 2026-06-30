"""Vision analyzers. Each one consumes the shared per-frame context.

Model *runners* (FaceMesh, Pose, Hands, FaceDetector) execute MediaPipe
inference; *transformers* (gaze, emotion, attention, gesture) derive metrics
from the raw results while keeping temporal state.
"""
