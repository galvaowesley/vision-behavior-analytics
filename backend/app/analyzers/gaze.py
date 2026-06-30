"""Eye tracking / gaze from the Face Landmarker iris points.

Derives:
    - gaze offset (iris relative to eye corners), normalized to [-1, 1];
    - eye movement rate (gaze velocity per second);
    - state: fixation | saccade | blink (via EAR);
    - behavior: reading | scanning | dispersed | focused, from a heuristic over
      the recent gaze history.
"""

from __future__ import annotations

from collections import deque

import numpy as np

from ..config import Settings
from ..schemas import GazeResult, Point2D
from .base import (
    EAR_CLOSED_THRESHOLD,
    LEFT_EYE,
    LEFT_IRIS,
    LEFT_IRIS_CENTER,
    RIGHT_EYE,
    RIGHT_IRIS,
    RIGHT_IRIS_CENTER,
    Analyzer,
    FrameContext,
    eye_aspect_ratio,
    iris_center,
    lm_xy,
)

SACCADE_RATE_THRESHOLD = 1.2  # normalized offset per second


def _eye_offset(landmarks, eye: dict[str, int], iris: np.ndarray) -> np.ndarray:
    """Returns the iris offset within an eye, normalized to roughly [-1, 1]."""
    outer = lm_xy(landmarks, eye["outer"])
    inner = lm_xy(landmarks, eye["inner"])
    top = lm_xy(landmarks, eye["top"])
    bottom = lm_xy(landmarks, eye["bottom"])
    center = (outer + inner) / 2.0
    half_w = (np.linalg.norm(outer - inner) / 2.0) + 1e-6
    half_h = (np.linalg.norm(top - bottom) / 2.0) + 1e-6
    return np.array([(iris[0] - center[0]) / half_w, (iris[1] - center[1]) / half_h])


class GazeAnalyzer(Analyzer):
    """Stateful gaze tracker: movement rate, state and behavior classification."""

    name = "gaze"

    def __init__(self, settings: Settings):
        self.reset()

    def reset(self) -> None:
        self._prev_gaze: np.ndarray | None = None
        self._history: deque[tuple[float, float, float]] = deque(maxlen=60)
        self._elapsed = 0.0

    def run(self, ctx: FrameContext) -> GazeResult:
        """Computes the gaze result for the current frame."""
        if not ctx.has_face():
            self._prev_gaze = None
            return GazeResult(state="unknown", behavior="unknown")

        lms = ctx.face_landmarks
        self._elapsed += ctx.dt

        r_iris = iris_center(lms, RIGHT_IRIS_CENTER, RIGHT_IRIS)
        l_iris = iris_center(lms, LEFT_IRIS_CENTER, LEFT_IRIS)
        gaze = (_eye_offset(lms, RIGHT_EYE, r_iris) + _eye_offset(lms, LEFT_EYE, l_iris)) / 2.0
        gaze = np.clip(gaze, -1.5, 1.5)

        ear = (eye_aspect_ratio(lms, RIGHT_EYE) + eye_aspect_ratio(lms, LEFT_EYE)) / 2.0
        blink = ear < EAR_CLOSED_THRESHOLD

        movement_rate = 0.0
        if self._prev_gaze is not None and ctx.dt > 0:
            movement_rate = float(np.linalg.norm(gaze - self._prev_gaze) / ctx.dt)
        self._prev_gaze = gaze.copy()

        if blink:
            state = "blink"
        elif movement_rate > SACCADE_RATE_THRESHOLD:
            state = "saccade"
        else:
            state = "fixation"

        if not blink:
            self._history.append((self._elapsed, float(gaze[0]), float(gaze[1])))

        return GazeResult(
            left_iris=Point2D(x=float(l_iris[0]), y=float(l_iris[1])),
            right_iris=Point2D(x=float(r_iris[0]), y=float(r_iris[1])),
            gaze_x=float(gaze[0]),
            gaze_y=float(gaze[1]),
            movement_rate=movement_rate,
            state=state,
            blink=blink,
            ear=ear,
            behavior=self._classify_behavior(),
        )

    def _classify_behavior(self) -> str:
        """Classifies gaze behavior from the recent history.

        Returns:
            ``focused`` (still gaze), ``reading`` (horizontal sweeps with
            returns), ``dispersed`` (erratic, high variance), ``scanning``
            (broad movement), or ``unknown`` if there is not enough history.
        """
        if len(self._history) < 8:
            return "unknown"
        arr = np.array(self._history, dtype=np.float64)
        xs, ys = arr[:, 1], arr[:, 2]
        var_x, var_y = float(xs.var()), float(ys.var())
        amp_x, amp_y = float(xs.max() - xs.min()), float(ys.max() - ys.min())
        sign_changes = int(np.sum(np.diff(np.sign(np.diff(xs))) != 0))

        if var_x < 0.02 and var_y < 0.02:
            return "focused"
        if amp_x > 0.4 and amp_y < 0.25 and sign_changes >= 3:
            return "reading"
        if var_x > 0.12 or var_y > 0.12 or (amp_x > 0.6 and amp_y > 0.5):
            return "dispersed"
        return "scanning"
