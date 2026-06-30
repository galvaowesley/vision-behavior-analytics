"""Live WebSocket session: receives JPEG frames, returns per-frame results.

Each connection owns its own pipeline (and MediaPipe model instances) and a
single-worker executor, so frames are processed sequentially off the event loop.
"""

from __future__ import annotations

import asyncio
import time
from concurrent.futures import ThreadPoolExecutor

from fastapi import WebSocket, WebSocketDisconnect

from ..config import Settings
from ..features import DEFAULT_FEATURES, Feature
from ..frame_utils import decode_jpeg, prepare
from ..pipeline import Pipeline
from ..schemas import FrameResult, SessionConfig


def _process(pipeline: Pipeline, data: bytes, settings: Settings) -> FrameResult | None:
    """Decodes a frame and runs the pipeline (executed in the worker thread)."""
    bgr = decode_jpeg(data)
    if bgr is None:
        return None
    rgb, width, height = prepare(bgr, settings)
    return pipeline.process(rgb, width, height, int(time.perf_counter() * 1000))


async def handle_live_session(websocket: WebSocket, settings: Settings) -> None:
    """Handles a single live WebSocket connection until it disconnects."""
    await websocket.accept()
    loop = asyncio.get_running_loop()
    executor = ThreadPoolExecutor(max_workers=1)
    pipeline: Pipeline | None = None
    features = set(DEFAULT_FEATURES)

    try:
        while True:
            message = await websocket.receive()

            if message.get("text") is not None:
                cfg = SessionConfig.model_validate_json(message["text"])
                if cfg.features:
                    features = set(cfg.features)
                if cfg.use_onnx_emotion is not None:
                    settings = settings.model_copy(
                        update={"use_onnx_emotion": cfg.use_onnx_emotion}
                    )
                pipeline = await loop.run_in_executor(
                    executor, Pipeline, settings, features
                )
                await websocket.send_json(
                    {
                        "type": "ready",
                        "features": sorted(f.value for f in pipeline.features),
                        "jpeg_quality": settings.jpeg_quality,
                        "max_width": settings.max_width,
                        "max_height": settings.max_height,
                        "target_fps": settings.target_fps,
                    }
                )
                continue

            data = message.get("bytes")
            if data is None:
                continue
            if pipeline is None:
                pipeline = await loop.run_in_executor(executor, Pipeline, settings, features)
                await websocket.send_json({"type": "ready", "features": sorted(f.value for f in pipeline.features)})

            result = await loop.run_in_executor(executor, _process, pipeline, data, settings)
            if result is not None:
                await websocket.send_text(result.model_dump_json())
    except WebSocketDisconnect:
        pass
    finally:
        if pipeline is not None:
            await loop.run_in_executor(executor, pipeline.close)
        executor.shutdown(wait=False)
