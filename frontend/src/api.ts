// REST helpers for the vision backend. The Vite dev server proxies these paths.

import type { FeatureInfo, FrameResult } from "./types";

export async function fetchFeatures(): Promise<FeatureInfo[]> {
  const res = await fetch("/api/features");
  if (!res.ok) throw new Error("failed to load features");
  return res.json();
}

export async function enrollFace(name: string, image: Blob): Promise<void> {
  const form = new FormData();
  form.append("name", name);
  form.append("image", image, "enroll.jpg");
  const res = await fetch("/api/recognition/enroll", { method: "POST", body: form });
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw new Error(detail.detail ?? "enrollment failed");
  }
}

export async function listEnrolled(): Promise<string[]> {
  const res = await fetch("/api/recognition");
  if (!res.ok) return [];
  return (await res.json()).names ?? [];
}

export interface VideoJob {
  job_id: string;
  status: string;
  progress: number;
  error: string | null;
  frames: number;
}

export async function uploadVideo(file: File, features: string[]): Promise<string> {
  const form = new FormData();
  form.append("video", file);
  form.append("features", features.join(","));
  const res = await fetch("/api/videos", { method: "POST", body: form });
  if (!res.ok) throw new Error("upload failed");
  return (await res.json()).job_id;
}

export async function getVideoJob(jobId: string): Promise<VideoJob> {
  const res = await fetch(`/api/videos/${jobId}`);
  if (!res.ok) throw new Error("job not found");
  return res.json();
}

export async function getVideoResults(jobId: string): Promise<FrameResult[]> {
  const res = await fetch(`/api/videos/${jobId}/results`);
  if (!res.ok) throw new Error("results not ready");
  return res.json();
}
