"""Uploaded-video processing: background frame-by-frame analysis.

A job samples the video at the target FPS, runs the pipeline over the sampled
frames and keeps the per-frame results in memory for the client to fetch.
"""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field

import cv2

from ..config import Settings
from ..features import Feature
from ..frame_utils import prepare
from ..pipeline import Pipeline
from ..schemas import FrameResult


@dataclass
class VideoJob:
    """State of a single video-processing job."""

    id: str
    status: str = "queued"  # queued | processing | done | error
    progress: float = 0.0
    error: str | None = None
    results: list[FrameResult] = field(default_factory=list)


def _process_video(path: str, settings: Settings, features: set[Feature], job: VideoJob) -> None:
    """Samples and analyzes a video file, updating ``job`` in place."""
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise RuntimeError("could not open video")

    src_fps = cap.get(cv2.CAP_PROP_FPS) or settings.target_fps
    total = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
    stride = max(1, round(src_fps / settings.target_fps))
    pipeline = Pipeline(settings, features)

    try:
        idx = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if idx % stride == 0:
                rgb, w, h = prepare(frame, settings)
                ts = int(idx / src_fps * 1000)
                job.results.append(pipeline.process(rgb, w, h, ts))
                if total:
                    job.progress = min(idx / total, 1.0)
            idx += 1
        job.progress = 1.0
    finally:
        cap.release()
        pipeline.close()


class VideoJobManager:
    """Creates and tracks background video-processing jobs (in memory)."""

    def __init__(self, settings: Settings):
        self._settings = settings
        self._jobs: dict[str, VideoJob] = {}

    def create(self, path: str, features: set[Feature]) -> VideoJob:
        """Registers a job and schedules its background processing."""
        job = VideoJob(id=uuid.uuid4().hex)
        self._jobs[job.id] = job
        asyncio.create_task(self._run(path, features, job))
        return job

    async def _run(self, path: str, features: set[Feature], job: VideoJob) -> None:
        job.status = "processing"
        try:
            await asyncio.to_thread(_process_video, path, self._settings, features, job)
            job.status = "done"
        except Exception as exc:  # noqa: BLE001 - surfaced to the client
            job.status = "error"
            job.error = str(exc)

    def get(self, job_id: str) -> VideoJob | None:
        return self._jobs.get(job_id)
