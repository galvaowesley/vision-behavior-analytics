"""Screen attention from head pose and gaze.

Estimates where on the screen the person is looking (uncalibrated), whether they
are on-screen, and rolling attention/dispersion scores. The frontend renders the
heatmap from the per-frame screen points.
"""

from __future__ import annotations

from collections import deque

import numpy as np

from ..config import Settings
from ..schemas import AttentionResult, Point2D
from .base import Analyzer, FrameContext

YAW_LIMIT = 35.0  # degrees beyond which the head is considered turned away
PITCH_LIMIT = 30.0


def _head_angles(matrix: np.ndarray) -> tuple[float, float, float]:
    """Decomposes a 4x4 transform into (yaw, pitch, roll) degrees."""
    r = matrix[:3, :3]
    sy = float(np.hypot(r[0, 0], r[1, 0]))
    if sy < 1e-6:
        pitch = float(np.arctan2(-r[1, 2], r[1, 1]))
        yaw = float(np.arctan2(-r[2, 0], sy))
        roll = 0.0
    else:
        pitch = float(np.arctan2(r[2, 1], r[2, 2]))
        yaw = float(np.arctan2(-r[2, 0], sy))
        roll = float(np.arctan2(r[1, 0], r[0, 0]))
    return np.degrees([yaw, pitch, roll])


class AttentionAnalyzer(Analyzer):
    """Estimates on-screen attention and gaze dispersion over a rolling window."""

    name = "attention"

    def __init__(self, settings: Settings):
        self.reset()

    def reset(self) -> None:
        self._history: deque[tuple[bool, float, float]] = deque(maxlen=90)

    def run(self, ctx: FrameContext, gaze_x: float, gaze_y: float) -> AttentionResult:
        """Computes the attention result.

        Args:
            ctx: Current frame context (uses the facial transform matrix).
            gaze_x: Horizontal iris offset from the gaze analyzer, in [-1, 1].
            gaze_y: Vertical iris offset from the gaze analyzer, in [-1, 1].
        """
        if not ctx.has_face() or ctx.transform_matrix is None:
            self._history.append((False, 0.5, 0.5))
            return AttentionResult(attention_score=self._attention(), dispersion_score=self._dispersion())

        yaw, pitch, roll = _head_angles(ctx.transform_matrix)
        yaw_n = float(np.clip(yaw / 40.0, -1.0, 1.0))
        pitch_n = float(np.clip(pitch / 30.0, -1.0, 1.0))

        screen_x = float(np.clip(0.5 + 0.5 * (0.6 * yaw_n + 0.4 * gaze_x), 0.0, 1.0))
        screen_y = float(np.clip(0.5 + 0.5 * (0.6 * pitch_n + 0.4 * gaze_y), 0.0, 1.0))
        on_screen = abs(yaw) < YAW_LIMIT and abs(pitch) < PITCH_LIMIT

        self._history.append((on_screen, screen_x, screen_y))
        return AttentionResult(
            screen_point=Point2D(x=screen_x, y=screen_y),
            on_screen=on_screen,
            attention_score=self._attention(),
            dispersion_score=self._dispersion(),
            head_yaw=float(yaw),
            head_pitch=float(pitch),
            head_roll=float(roll),
        )

    def _attention(self) -> float:
        """Returns the fraction of recent frames that were on-screen."""
        if not self._history:
            return 0.0
        return sum(1 for on, _, _ in self._history if on) / len(self._history)

    def _dispersion(self) -> float:
        """Returns the normalized spread of recent gaze points in [0, 1]."""
        if len(self._history) < 4:
            return 0.0
        pts = np.array([[x, y] for _, x, y in self._history])
        spread = float(pts[:, 0].std() + pts[:, 1].std())
        return float(np.clip(spread * 2.0, 0.0, 1.0))
