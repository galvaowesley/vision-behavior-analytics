// Upload mode: analyze a video file, then play it back with synced overlays.

import { useEffect, useMemo, useRef, useState } from "react";
import { Dashboard } from "./Dashboard";
import { VideoPanel } from "./VideoPanel";
import { getVideoJob, getVideoResults, uploadVideo, type VideoJob } from "../api";
import { IconGauge, IconUploadCloud } from "../icons";
import type { FrameResult } from "../types";

export function UploadView({ enabled }: { enabled: Set<string> }) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [job, setJob] = useState<VideoJob | null>(null);
  const [results, setResults] = useState<FrameResult[]>([]);
  const [idx, setIdx] = useState(0);
  const [videoLoaded, setVideoLoaded] = useState(false);

  const analyze = async () => {
    if (!file) return;
    setResults([]);
    if (videoRef.current) videoRef.current.src = URL.createObjectURL(file);
    setVideoLoaded(true);

    const jobId = await uploadVideo(file, [...enabled]);
    let current = await getVideoJob(jobId);
    setJob(current);
    while (current.status === "queued" || current.status === "processing") {
      await new Promise((r) => setTimeout(r, 500));
      current = await getVideoJob(jobId);
      setJob(current);
    }
    if (current.status === "done") setResults(await getVideoResults(jobId));
  };

  // Sync the displayed frame result to the video playback position.
  useEffect(() => {
    if (!results.length) return;
    let raf = 0;
    const tick = () => {
      const v = videoRef.current;
      if (v) {
        const tMs = v.currentTime * 1000;
        let i = 0;
        while (i + 1 < results.length && results[i + 1].timestamp_ms <= tMs) i++;
        setIdx(i);
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [results]);

  const current = results[idx] ?? null;
  const history = useMemo(() => results.slice(0, idx + 1), [results, idx]);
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
        <Dashboard result={current} history={history} />
      </section>
      <section className="right">
        <div className="toolbar">
          <label className="btn file-btn">
            <IconUploadCloud size={15} />
            <span className="file-name">{file ? file.name : "Choose video"}</span>
            <input
              type="file"
              accept="video/*"
              aria-label="Video file"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </label>
          <button className="btn primary" onClick={analyze} disabled={!file}>
            <IconGauge size={14} />
            Analyze
          </button>
          {job && (
            <span
              className={`status-pill ${job.status === "error" ? "is-error" : job.status === "processing" ? "is-connecting" : job.status === "done" ? "is-done" : "is-idle"}`}
              role="status"
              aria-live="polite"
            >
              <span className="status-dot" />
              {job.status}
              {job.status === "processing" ? ` ${Math.round(job.progress * 100)}%` : ""}
            </span>
          )}
        </div>
        <VideoPanel videoRef={videoRef} result={current} layers={layers} controls active={videoLoaded} />
      </section>
    </main>
  );
}
