// Canvas drawing of the vision overlays from a FrameResult. All landmark
// coordinates are normalized [0, 1] and scaled to the canvas size here.

import type { FrameResult, Landmark } from "./types";

// BlazePose skeleton connections (torso, arms, legs).
const POSE_CONNECTIONS: [number, number][] = [
  [11, 12], [11, 13], [13, 15], [12, 14], [14, 16],
  [11, 23], [12, 24], [23, 24], [23, 25], [25, 27], [24, 26], [26, 28],
];

// Hand skeleton connections (21-landmark MediaPipe hand).
const HAND_CONNECTIONS: [number, number][] = [
  [0, 1], [1, 2], [2, 3], [3, 4], [0, 5], [5, 6], [6, 7], [7, 8],
  [5, 9], [9, 10], [10, 11], [11, 12], [9, 13], [13, 14], [14, 15], [15, 16],
  [13, 17], [17, 18], [18, 19], [19, 20], [0, 17],
];

function line(ctx: CanvasRenderingContext2D, a: Landmark, b: Landmark, w: number, h: number) {
  ctx.beginPath();
  ctx.moveTo(a.x * w, a.y * h);
  ctx.lineTo(b.x * w, b.y * h);
  ctx.stroke();
}

export interface OverlayLayers {
  faceMesh: boolean;
  pose: boolean;
  hands: boolean;
  gaze: boolean;
  faceBox: boolean;
}

export function drawOverlay(
  ctx: CanvasRenderingContext2D,
  result: FrameResult,
  w: number,
  h: number,
  layers: OverlayLayers,
) {
  ctx.clearRect(0, 0, w, h);

  if (layers.faceBox) {
    ctx.strokeStyle = "#22d3ee";
    ctx.lineWidth = 2;
    for (const box of result.face.boxes) {
      ctx.strokeRect(box.x * w, box.y * h, box.width * w, box.height * h);
    }
  }

  if (layers.faceMesh && result.face_landmarks.length) {
    ctx.fillStyle = "rgba(120, 220, 160, 0.55)";
    for (const lm of result.face_landmarks) {
      ctx.fillRect(lm.x * w - 0.6, lm.y * h - 0.6, 1.2, 1.2);
    }
  }

  if (layers.pose && result.pose.detected) {
    const lm = result.pose.landmarks;
    ctx.strokeStyle = "#f59e0b";
    ctx.lineWidth = 3;
    for (const [a, b] of POSE_CONNECTIONS) if (lm[a] && lm[b]) line(ctx, lm[a], lm[b], w, h);
    ctx.fillStyle = "#fbbf24";
    for (const p of lm) ctx.fillRect(p.x * w - 2, p.y * h - 2, 4, 4);
  }

  if (layers.hands) {
    ctx.strokeStyle = "#a78bfa";
    ctx.lineWidth = 2;
    for (const hand of [result.gesture.left_hand, result.gesture.right_hand]) {
      if (!hand.length) continue;
      for (const [a, b] of HAND_CONNECTIONS) if (hand[a] && hand[b]) line(ctx, hand[a], hand[b], w, h);
    }
  }

  if (layers.gaze) {
    for (const iris of [result.gaze.left_iris, result.gaze.right_iris]) {
      if (!iris) continue;
      ctx.beginPath();
      ctx.arc(iris.x * w, iris.y * h, 4, 0, Math.PI * 2);
      ctx.strokeStyle = result.gaze.blink ? "#ef4444" : "#34d399";
      ctx.lineWidth = 2;
      ctx.stroke();
    }
  }
}

// Bounding box (normalized) around both eyes, for the zoom view.
export function eyeRegion(result: FrameResult): { x: number; y: number; w: number; h: number } | null {
  const { left_iris, right_iris } = result.gaze;
  if (!left_iris || !right_iris) return null;
  const cx = (left_iris.x + right_iris.x) / 2;
  const cy = (left_iris.y + right_iris.y) / 2;
  const span = Math.max(Math.abs(left_iris.x - right_iris.x), 0.06) * 1.9;
  const halfW = span / 2;
  const halfH = span / 4;
  return { x: cx - halfW, y: cy - halfH, w: halfW * 2, h: halfH * 2 };
}
