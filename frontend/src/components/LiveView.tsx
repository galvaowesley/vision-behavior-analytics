// Live webcam mode: stream frames to the backend and show overlays + stats.

import { useEffect, useMemo, useState } from "react";
import { Dashboard } from "./Dashboard";
import { VideoPanel } from "./VideoPanel";
import { useLiveSession } from "../useLiveSession";
import type { FrameResult } from "../types";

const MAX_HISTORY = 150;

export function LiveView({ enabled }: { enabled: Set<string> }) {
  const { status, result, start, stop, videoRef } = useLiveSession();
  const [history, setHistory] = useState<FrameResult[]>([]);

  useEffect(() => {
    if (!result) return;
    setHistory((h) => {
      const next = [...h, result];
      return next.length > MAX_HISTORY ? next.slice(next.length - MAX_HISTORY) : next;
    });
  }, [result]);

  const layers = useMemo(
    () => ({
      faceMesh: enabled.has("face_mesh"),
      pose: enabled.has("pose"),
      hands: enabled.has("gesture"),
      gaze: enabled.has("gaze"),
      faceBox: enabled.has("face_detection"),
    }),
    [enabled],
  );

  return (
    <main className="main">
      <section className="left">
        <Dashboard result={result} history={history} />
      </section>
      <section className="right">
        <div className="toolbar">
          {status !== "running" ? (
            <button
              className="btn primary"
              onClick={() => {
                setHistory([]);
                start([...enabled]);
              }}
            >
              Start webcam
            </button>
          ) : (
            <button className="btn" onClick={stop}>
              Stop
            </button>
          )}
          <span className="status-pill">{status}</span>
        </div>
        <VideoPanel videoRef={videoRef} result={result} layers={layers} />
      </section>
    </main>
  );
}
