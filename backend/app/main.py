"""FastAPI application exposing the vision features.

Endpoints:
    GET  /health                      service and model readiness
    GET  /api/features                feature catalog
    POST /api/analyze/{feature}       stateless single-image analysis
    WS   /ws/live                     live webcam stream (feature-selectable)
    POST /api/videos                  upload a video for background analysis
    GET  /api/videos/{job_id}         job status / progress
    GET  /api/videos/{job_id}/results per-frame results when done
"""

from __future__ import annotations

import os
import tempfile
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Form, HTTPException, UploadFile, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool

from . import __version__
from .analyzers.recognition import compute_enrollment_embedding, get_embedder
from .config import get_settings
from .features import CATALOG, DEFAULT_FEATURES, Feature, FeatureInfo, info, resolve
from .frame_utils import decode_jpeg, prepare
from .pipeline import Pipeline
from .recognition_store import get_gallery
from .schemas import HealthResponse
from .streaming.video_job import VideoJobManager
from .streaming.ws_session import handle_live_session

settings = get_settings()
REQUIRED_MODELS = [
    settings.face_landmarker_model,
    settings.pose_landmarker_model,
    settings.hand_landmarker_model,
    settings.face_detector_model,
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.jobs = VideoJobManager(settings)
    yield


app = FastAPI(
    title="Vision Behavior Analysis",
    version=__version__,
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _parse_features(raw: str | None) -> set[Feature]:
    """Parses a comma-separated feature list, defaulting to all features."""
    if not raw:
        return set(DEFAULT_FEATURES)
    try:
        return {Feature(token.strip()) for token in raw.split(",") if token.strip()}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"unknown feature: {exc}") from exc


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Reports service status and whether the model files are present."""
    missing = [m for m in REQUIRED_MODELS if not settings.model_path(m).exists()]
    return HealthResponse(
        status="ok",
        version=__version__,
        models_ready=not missing,
        missing_models=missing,
    )


@app.get("/api/features", response_model=list[FeatureInfo])
def list_features() -> list[FeatureInfo]:
    """Returns the catalog of selectable vision features."""
    return CATALOG


@app.post("/api/analyze/{feature}")
async def analyze(feature: Feature, image: UploadFile = File(...)) -> dict:
    """Runs a single feature on one image and returns its result.

    Temporal metrics (movement rate, PERCLOS, motion energy, attention) require
    a stream and are returned at their initial value here.
    """
    bgr = decode_jpeg(await image.read())
    if bgr is None:
        raise HTTPException(status_code=400, detail="invalid image")

    def run():
        rgb, w, h = prepare(bgr, settings)
        pipeline = Pipeline(settings, {feature})
        try:
            result = pipeline.process(rgb, w, h, 0)
        finally:
            pipeline.close()
        return getattr(result, info(feature).output_field)

    value = await run_in_threadpool(run)
    return {feature.value: value}


@app.post("/api/videos")
async def upload_video(
    video: UploadFile = File(...), features: str | None = Form(default=None)
) -> dict:
    """Uploads a video and starts background analysis. Returns a job id."""
    feats = resolve(_parse_features(features))
    suffix = os.path.splitext(video.filename or "")[1] or ".mp4"
    fd, path = tempfile.mkstemp(suffix=suffix)
    with os.fdopen(fd, "wb") as f:
        f.write(await video.read())
    job = app.state.jobs.create(path, feats)
    return {"job_id": job.id, "status": job.status}


@app.get("/api/videos/{job_id}")
def video_status(job_id: str) -> dict:
    """Returns the status and progress of a video job."""
    job = app.state.jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job not found")
    return {
        "job_id": job.id,
        "status": job.status,
        "progress": job.progress,
        "error": job.error,
        "frames": len(job.results),
    }


@app.get("/api/videos/{job_id}/results")
def video_results(job_id: str):
    """Returns the per-frame results once the job is done."""
    job = app.state.jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job not found")
    if job.status != "done":
        raise HTTPException(status_code=409, detail=f"job {job.status}")
    return job.results


@app.post("/api/recognition/enroll")
async def enroll(name: str = Form(...), image: UploadFile = File(...)) -> dict:
    """Enrolls a person from a base image into the recognition gallery."""
    embedder = get_embedder(settings)
    if embedder is None:
        raise HTTPException(status_code=503, detail="recognition model not available")
    bgr = decode_jpeg(await image.read())
    if bgr is None:
        raise HTTPException(status_code=400, detail="invalid image")

    embedding = await run_in_threadpool(compute_enrollment_embedding, bgr, settings, embedder)
    if embedding is None:
        raise HTTPException(status_code=422, detail="no face detected in image")
    get_gallery().enroll(name, embedding)
    return {"name": name, "enrolled": True}


@app.get("/api/recognition")
def list_enrolled() -> dict:
    """Returns the names currently enrolled in the gallery."""
    return {"names": get_gallery().names()}


@app.delete("/api/recognition/{name}")
def remove_enrolled(name: str) -> dict:
    """Removes a person from the gallery."""
    if not get_gallery().remove(name):
        raise HTTPException(status_code=404, detail="name not enrolled")
    return {"name": name, "removed": True}


@app.websocket("/ws/live")
async def ws_live(websocket: WebSocket) -> None:
    """Live webcam session: receives JPEG frames, returns per-frame results."""
    await handle_live_session(websocket, settings)
