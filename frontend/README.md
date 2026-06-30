# Vision Behavior Analysis — Frontend

React + TypeScript dashboard for the vision backend. Live webcam on the right
with vision overlays and an eye-tracking zoom; temporal statistics on the left.
A feature picker lets you enable only the features you need.

## Develop

```bash
npm install
npm run dev      # http://localhost:5173 (proxies /api and /ws to the backend)
```

The dev server proxies API and WebSocket calls to `http://localhost:8000` by
default. Point it elsewhere with `VBA_BACKEND`:

```bash
VBA_BACKEND=http://localhost:9000 npm run dev
```

Make sure the backend is running (see `../backend/README.md`).

## Build

```bash
npm run build    # type-checks and outputs to dist/
npm run preview  # serve the production build
```

## What it shows

- **Live webcam** — streams JPEG frames to `/ws/live`, draws face mesh, pose,
  hands and gaze overlays, magnifies the eyes, and updates the live dashboard.
- **Upload video** — sends a file to `/api/videos`, then plays it back with the
  overlays and statistics synced to the playback position.
- **Recognition** — enroll a person from a base image; enable the `recognition`
  feature to identify them.
