# Vision Behavior Analysis

A decoupled framework for **video-based human behavior analysis** — from a live
webcam or an uploaded video. The vision service is a standalone **FastAPI**
backend that runs all inference in Python on **CPU** using MediaPipe Tasks; web
applications consume it as a set of **composable features**, enabling only the
ones that make sense for them.

It is built as an ally for **video-based assessments**: eye tracking, attention,
drowsiness, emotion, pose, gesticulation and face recognition.

> Status: the **backend** and the **React dashboard** are both implemented and
> verified — live video on the right with vision overlays and an eye-tracking
> zoom, temporal statistics on the left, and a feature picker.

---

## Capabilities

Each capability is an independently selectable **feature**. A client queries the
catalog and turns on only what it needs.

| Feature | id | What it produces |
|---|---|---|
| Face detection | `face_detection` | Face bounding boxes (count, position). |
| Face mesh | `face_mesh` | 478 facial landmarks + iris. Base for the features below. |
| Eye tracking | `gaze` | Iris gaze offset, **eye movement rate**, blink, and behavior (reading / scanning / dispersed / focused). |
| Drowsiness | `drowsiness` | **PERCLOS**, blink rate, microsleep, yawning, fatigue level. |
| Pose estimation | `pose` | 33 body landmarks, posture (upright / leaning / slouching), motion energy. |
| Gesticulation | `gesture` | Hand landmarks and a gesticulation rate (still → high). |
| Emotion | `emotion` | Expression from 52 blendshapes, with an **optional ONNX FER** model. |
| Screen attention | `attention` | Estimated on-screen gaze point, **attention** and **dispersion** scores, head pose (heatmap is rendered client-side). |
| Face recognition | `recognition` | Identifies the person against an **enrolled gallery** (ArcFace embeddings). |

---

## Architecture

### Principles

- **Decoupled service.** The backend owns all vision; the webapp is only an
  interface. They talk over HTTP/WebSocket and can be deployed independently.
- **Backend-side inference.** In live mode the browser sends webcam frames over a
  WebSocket; the backend runs MediaPipe and returns landmarks + metrics as JSON.
  The browser draws overlays from those numbers (cheap, no images sent back) and
  crops the eye region locally for the zoom view.
- **CPU efficiency by design.** The **Face Landmarker runs once per frame** and
  its result is shared by gaze, drowsiness, emotion, attention and recognition —
  never re-run per feature. Heavy models (pose, hands, ArcFace) can be throttled
  to every _N_ frames. Frames are downscaled to an inference resolution.
- **Composability.** Features are a registry with dependencies. Requesting
  `attention` automatically pulls in `gaze` and `face_mesh`.

### Per-frame pipeline

```
                       ┌──────────────────── Pipeline.process(frame) ─────────────────────┐
 JPEG frame ─ decode ─►│  FaceLandmarker (478 lm + iris + blendshapes + head pose) ──┐    │
 (downscaled, RGB)     │      runs ONCE, shared via FrameContext                      │    │
                       │  FaceDetector ─► face boxes                                  ▼    │
                       │  PoseLandmarker (throttled) ─► posture, motion          ┌─────────┐
                       │  HandLandmarker (throttled) ─► gesticulation            │ shared  │
                       │                                                         │ context │
                       │  Transformers (consume the shared context):            └────┬────┘
                       │    gaze · drowsiness · emotion · attention · recognition     │    │
                       └──────────────────────────────────────────────────────────────────┘
                                                     │
                                          FrameResult (JSON) ─► client
```

### Request flows

- **Live webcam** — `WS /ws/live`: client sends a config message then binary JPEG
  frames; receives one `FrameResult` per frame. One pipeline (and its model
  instances) per connection, processed on a dedicated worker thread.
- **Uploaded video** — `POST /api/videos`: the file is sampled at the target FPS
  and analyzed in the background; the client polls status and fetches per-frame
  results.
- **Single image (stateless)** — `POST /api/analyze/{feature}`: run one feature on
  one image. Temporal metrics need a stream, so they come back at their initial
  value here.
- **Recognition** — `POST /api/recognition/enroll` registers a person from a base
  image; the `recognition` feature then annotates live/video/photo frames.

### Tech stack & rationale

| Concern | Choice | Why |
|---|---|---|
| Vision engine | **MediaPipe Tasks** (`0.10.x`) | CPU-efficient; covers face/iris/pose/hands/blendshapes natively. |
| Python | **3.12** (pinned) | MediaPipe supports 3.9–3.12 (not 3.13 yet). |
| Video I/O | **OpenCV** (headless) | Frame decode, resize, alignment warps. |
| Recognition | **ArcFace ONNX** (MobileFaceNet) via **onnxruntime** | Lightweight (~13 MB), reuses our face mesh for alignment — no heavy extra dependency. |
| API | **FastAPI** + WebSocket | Decoupled, streams metrics, OpenAPI docs. |

---

## Repository layout

```
backend/
├── app/
│   ├── main.py            FastAPI app and routes
│   ├── config.py          settings (env prefix VBA_)
│   ├── features.py        feature registry + dependency resolution
│   ├── schemas.py         Pydantic I/O models (FrameResult, ...)
│   ├── pipeline.py        per-frame orchestration (shared face mesh, throttling)
│   ├── frame_utils.py     JPEG decode + downscale to RGB
│   ├── recognition_store.py  in-memory enrolled gallery
│   ├── analyzers/         model runners + metric transformers
│   └── streaming/         live WebSocket session + video job manager
├── scripts/download_models.py
└── tests/
frontend/                  React + TypeScript dashboard
├── src/components/        VideoPanel (overlays + eye zoom), Dashboard, ...
├── src/useLiveSession.ts  webcam capture → WebSocket frames
└── src/overlay.ts         canvas drawing of face mesh / pose / gaze
docker-compose.yml         backend + frontend
```

---

## Quickstart (backend)

**1. System libraries (Linux):**

```bash
sudo apt-get install -y libgl1 libegl1 libgles2 libglib2.0-0
```

**2. Python environment** (`pyproject.toml` is the single source of truth — pick one):

```bash
# uv (recommended)
cd backend && uv python pin 3.12 && uv sync --extra dev

# conda / mamba
cd backend && conda env create -f environment.yml && conda activate vision-behavior-analysis && pip install -e ".[dev]"

# plain venv
cd backend && python3.12 -m venv .venv && source .venv/bin/activate && pip install -e ".[dev]"
```

**3. Download models** (MediaPipe assets + ArcFace, into `app/models/`):

```bash
uv run python scripts/download_models.py
```

**4. Run:**

```bash
uv run uvicorn app.main:app --reload
```

Open **http://localhost:8000/docs** for interactive Swagger docs.

## Quickstart (frontend)

```bash
cd frontend && npm install && npm run dev
```

Open **http://localhost:5173**. The dev server proxies `/api` and `/ws` to the
backend at `http://localhost:8000` (override with `VBA_BACKEND`).

## Run both with Docker

```bash
docker compose up --build      # backend on :8000, frontend on :5173
```

---

## API reference

Base URL: `http://localhost:8000`

### `GET /health`

```json
{ "status": "ok", "version": "0.1.0", "models_ready": true, "missing_models": [] }
```

### `GET /api/features`

Returns the catalog so a UI can render a feature picker.

```json
[
  { "id": "gaze", "label": "Eye tracking",
    "description": "Iris-based gaze offset, eye movement rate ...",
    "depends_on": ["face_mesh"], "output_field": "gaze" },
  { "id": "attention", "label": "Screen attention",
    "depends_on": ["face_mesh", "gaze"], "output_field": "attention" }
]
```

### `POST /api/analyze/{feature}`

Run a single feature on one image. `{feature}` is a feature id.

```bash
curl -F "image=@portrait.jpg" http://localhost:8000/api/analyze/emotion
```

```json
{ "emotion": { "dominant": "happy", "source": "blendshapes",
  "scores": [ { "label": "happy", "score": 0.94 }, { "label": "neutral", "score": 0.06 } ] } }
```

> Temporal metrics (movement rate, PERCLOS, motion energy, attention) require a
> stream and are returned at their initial value here.

### `WS /ws/live`

1. Connect to `ws://localhost:8000/ws/live`.
2. Send a JSON **text** message to choose features (omit `features` for all):

   ```json
   { "features": ["face_mesh", "gaze", "emotion", "attention"], "use_onnx_emotion": false }
   ```

   The server replies with `{ "type": "ready", "features": [...], "jpeg_quality": 70, ... }`.
3. Send **binary** JPEG frames; receive one `FrameResult` JSON per frame.

```javascript
const ws = new WebSocket("ws://localhost:8000/ws/live");
ws.onopen = () => ws.send(JSON.stringify({ features: ["face_mesh", "gaze", "emotion"] }));
ws.onmessage = (ev) => {
  const msg = JSON.parse(ev.data);
  if (msg.type === "ready") return startSendingFrames(ws); // canvas.toBlob('image/jpeg') → ws.send(blob)
  render(msg); // FrameResult: draw overlays + update charts
};
```

### `POST /api/videos`

Upload a video for background analysis. Optional form field `features`
(comma-separated). Returns a job id.

```bash
curl -F "video=@clip.mp4" -F "features=face_mesh,gaze,drowsiness" http://localhost:8000/api/videos
# { "job_id": "a1b2c3...", "status": "queued" }
```

- `GET /api/videos/{job_id}` → `{ "status": "processing", "progress": 0.42, "frames": 120 }`
- `GET /api/videos/{job_id}/results` → array of `FrameResult` (HTTP 409 until done).

### Face recognition

```bash
# Enroll a person from a base image
curl -F "name=Alice" -F "image=@alice.jpg" http://localhost:8000/api/recognition/enroll
# { "name": "Alice", "enrolled": true }

curl http://localhost:8000/api/recognition          # { "names": ["Alice"] }
curl -X DELETE http://localhost:8000/api/recognition/Alice
```

Once enrolled, enable the `recognition` feature in a live or video session and
each frame's `recognition` field carries `{ recognized, name, similarity }`.

---

## `FrameResult` payload

Every frame (live or video) returns this shape (fields populated only for the
enabled features). Coordinates are normalized to `[0, 1]`.

```jsonc
{
  "timestamp_ms": 1000, "frame_index": 12, "fps": 12.0, "process_ms": 26.4,
  "face":  { "detected": true, "count": 1, "boxes": [ { "x": 0.3, "y": 0.2, "width": 0.4, "height": 0.5 } ] },
  "face_landmarks": [ { "x": 0.51, "y": 0.42, "z": -0.01 } /* ...478 */ ],
  "gaze":  { "gaze_x": 0.01, "gaze_y": -0.59, "movement_rate": 0.12,
             "state": "fixation", "blink": false, "ear": 0.19, "behavior": "focused" },
  "drowsiness": { "drowsy": false, "level": "alert", "score": 0.0, "perclos": 0.0,
                  "blink_rate": 0.0, "eye_closure_ms": 0.0, "microsleep": false, "yawning": false },
  "recognition": { "recognized": true, "name": "Alice", "similarity": 0.71 },
  "pose":  { "detected": true, "posture": "upright", "motion_energy": 0.03, "landmarks": [ /* 33 */ ] },
  "gesture": { "hands_count": 1, "gesticulation_rate": 0.02, "activity": "still", "left_hand": [], "right_hand": [] },
  "emotion": { "dominant": "happy", "source": "blendshapes", "scores": [], "expressions": [] },
  "attention": { "screen_point": { "x": 0.52, "y": 0.55 }, "on_screen": true,
                 "attention_score": 1.0, "dispersion_score": 0.05,
                 "head_yaw": 1.7, "head_pitch": 4.8, "head_roll": -0.3 }
}
```

---

## Configuration

Settings come from environment variables (prefix `VBA_`) or a `.env` file
(`backend/app/config.py`).

| Variable | Default | Purpose |
|---|---|---|
| `VBA_TARGET_FPS` | `12` | Live throttle / video sampling rate. |
| `VBA_MAX_WIDTH` / `VBA_MAX_HEIGHT` | `640` / `480` | Inference resolution (downscale). |
| `VBA_JPEG_QUALITY` | `70` | Quality hint the client uses to send frames. |
| `VBA_POSE_EVERY_N` / `VBA_HANDS_EVERY_N` | `1` | Run heavy models every N frames. |
| `VBA_RECOGNITION_EVERY_N` | `10` | Run ArcFace every N frames (identity is stable). |
| `VBA_RECOGNITION_THRESHOLD` | `0.35` | Cosine similarity for a positive match. |
| `VBA_USE_ONNX_EMOTION` | `false` | Use the ONNX FER model instead of blendshapes. |
| `VBA_CORS_ORIGINS` | `["*"]` | Allowed CORS origins. |

---

## Performance notes

- All 9 features on a single 640×480 frame run in ~25–80 ms on CPU (≈12–15 FPS
  single-threaded). Disable unused features and/or raise the `*_EVERY_N` throttles
  to lower the cost per client.
- Each live connection holds its own model instances and is processed
  sequentially on a worker thread, so the event loop never blocks. Inference is
  CPU-bound **per client** — scale horizontally for many concurrent sessions.

## Tests

```bash
cd backend && uv run pytest
```
