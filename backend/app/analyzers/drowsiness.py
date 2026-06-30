"""Drowsiness detection from eye and mouth dynamics (Face Landmarker).

Combines several fatigue cues over a rolling window:
    - PERCLOS: fraction of recent time with the eyes closed (primary signal);
    - microsleep: a continuous eye closure beyond a short threshold;
    - blink rate: blinks per minute;
    - yawning: a sustained wide-open jaw via the ``jawOpen`` blendshape.
"""

from __future__ import annotations

from collections import deque

from ..config import Settings
from ..schemas import DrowsinessResult
from .base import (
    EAR_CLOSED_THRESHOLD,
    LEFT_EYE,
    RIGHT_EYE,
    Analyzer,
    FrameContext,
    blendshape_scores,
    eye_aspect_ratio,
)

WINDOW_SECONDS = 30.0  # PERCLOS / blink-rate window
MICROSLEEP_MS = 500.0  # continuous closure above this counts as a microsleep
MAX_BLINK_MS = 400.0  # closures longer than this are not counted as blinks
YAWN_JAW_OPEN = 0.5  # jawOpen blendshape threshold


class DrowsinessAnalyzer(Analyzer):
    """Stateful fatigue estimator over a rolling time window."""

    name = "drowsiness"

    def __init__(self, settings: Settings):
        self.reset()

    def reset(self) -> None:
        self._elapsed = 0.0
        self._window: deque[tuple[float, bool]] = deque()  # (time_s, eyes_closed)
        self._blinks: deque[float] = deque()  # blink timestamps
        self._closed_since: float | None = None  # start of current closure
        self._was_closed = False

    def run(self, ctx: FrameContext) -> DrowsinessResult:
        """Computes drowsiness indicators for the current frame."""
        if not ctx.has_face():
            self._closed_since = None
            self._was_closed = False
            return DrowsinessResult(level="alert")

        self._elapsed += ctx.dt
        now = self._elapsed
        lms = ctx.face_landmarks

        ear = (eye_aspect_ratio(lms, RIGHT_EYE) + eye_aspect_ratio(lms, LEFT_EYE)) / 2.0
        closed = ear < EAR_CLOSED_THRESHOLD

        self._window.append((now, closed))
        self._evict(now)

        closure_ms = self._track_closure(now, closed)
        perclos = self._perclos()
        blink_rate = self._blink_rate()
        microsleep = closure_ms >= MICROSLEEP_MS
        yawning = blendshape_scores(ctx.blendshapes).get("jawOpen", 0.0) > YAWN_JAW_OPEN

        score = min(1.0, 2.0 * perclos + (0.4 if microsleep else 0.0) + (0.2 if yawning else 0.0))
        level = "drowsy" if score >= 0.6 else "mild" if score >= 0.3 else "alert"

        return DrowsinessResult(
            drowsy=level == "drowsy",
            level=level,
            score=score,
            perclos=perclos,
            blink_rate=blink_rate,
            eye_closure_ms=closure_ms,
            microsleep=microsleep,
            yawning=yawning,
        )

    def _evict(self, now: float) -> None:
        """Drops samples older than the rolling window."""
        cutoff = now - WINDOW_SECONDS
        while self._window and self._window[0][0] < cutoff:
            self._window.popleft()
        while self._blinks and self._blinks[0] < cutoff:
            self._blinks.popleft()

    def _track_closure(self, now: float, closed: bool) -> float:
        """Updates closure state and records completed blinks.

        Returns:
            The current continuous eye-closure duration in milliseconds.
        """
        if closed:
            if self._closed_since is None:
                self._closed_since = now
            self._was_closed = True
            return (now - self._closed_since) * 1000.0

        if self._was_closed and self._closed_since is not None:
            duration_ms = (now - self._closed_since) * 1000.0
            if duration_ms <= MAX_BLINK_MS:
                self._blinks.append(now)
        self._closed_since = None
        self._was_closed = False
        return 0.0

    def _perclos(self) -> float:
        """Returns the fraction of windowed samples with eyes closed."""
        if not self._window:
            return 0.0
        closed = sum(1 for _, c in self._window if c)
        return closed / len(self._window)

    def _blink_rate(self) -> float:
        """Returns blinks per minute over the observed window span."""
        if not self._window:
            return 0.0
        span = max(self._window[-1][0] - self._window[0][0], 1e-3)
        return len(self._blinks) / span * 60.0
