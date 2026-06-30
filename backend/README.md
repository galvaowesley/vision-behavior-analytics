# Vision Behavior Analysis — Backend

Decoupled FastAPI service for video-based human behavior analysis. All vision
inference runs in Python on CPU using MediaPipe Tasks; clients select only the
features they need.

## Features

| Feature | Description |
|---|---|
| `face_detection` | Face bounding boxes (count and position). |
| `face_mesh` | 478 facial landmarks with iris (base for gaze, emotion, drowsiness, attention, recognition). |
| `gaze` | Iris-based gaze offset, eye movement rate, reading/dispersion behavior. |
| `drowsiness` | PERCLOS, blink rate, microsleep and yawning. |
| `pose` | 33 body landmarks, posture and motion energy. |
| `gesture` | Hand landmarks and gesticulation rate. |
| `emotion` | Expression from blendshapes, with an optional ONNX FER model. |
| `attention` | On-screen gaze point, attention/dispersion scores (heatmap rendered client-side). |
| `recognition` | Identifies the person against an enrolled gallery (ArcFace). |

## Setup

### System libraries (Linux)

MediaPipe needs OpenGL/EGL runtime libraries. On Debian/Ubuntu:

```bash
sudo apt-get install -y libgl1 libegl1 libgles2 libglib2.0-0
```

macOS and Windows wheels bundle what they need — no extra step.

### Python environment

The dependencies are declared in `pyproject.toml` (single source of truth).
Pick **one** environment workflow:

```bash
# uv (recommended)
uv python pin 3.12
uv sync --extra dev

# conda / mamba
conda env create -f environment.yml   # or: mamba env create -f environment.yml
conda activate vision-behavior-analysis
pip install -e ".[dev]"

# plain venv
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

Download the model assets (MediaPipe `.task`/`.tflite` plus the ArcFace model):

```bash
uv run python scripts/download_models.py   # or: python scripts/download_models.py
```

## Run

```bash
uv run uvicorn app.main:app --reload       # or: uvicorn app.main:app --reload
```

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Service status and model readiness. |
| GET | `/api/features` | Catalog of selectable features. |
| POST | `/api/analyze/{feature}` | Stateless single-image analysis (temporal metrics need a stream). |
| WS | `/ws/live` | Live webcam stream; send a JSON config then binary JPEG frames. |
| POST | `/api/videos` | Upload a video for background analysis (form field `features`). |
| GET | `/api/videos/{job_id}` | Job status and progress. |
| GET | `/api/videos/{job_id}/results` | Per-frame results when done. |
| POST | `/api/recognition/enroll` | Enroll a person (`name` + base `image`). |
| GET | `/api/recognition` | List enrolled names. |
| DELETE | `/api/recognition/{name}` | Remove a person. |

### Live WebSocket protocol

1. Connect to `/ws/live`.
2. Send a JSON text message: `{"features": ["gaze", "emotion"], "use_onnx_emotion": false}`
   (omit `features` to enable all). The server replies with a `ready` message.
3. Send binary JPEG frames; receive one `FrameResult` JSON per frame.

## Configuration

Settings come from environment variables (prefix `VBA_`) or a `.env` file —
see `app/config.py`. Examples: `VBA_TARGET_FPS`, `VBA_MAX_WIDTH`,
`VBA_USE_ONNX_EMOTION`, `VBA_RECOGNITION_THRESHOLD`, `VBA_POSE_EVERY_N`.

## Tests

```bash
uv run pytest        # or: pytest
```
