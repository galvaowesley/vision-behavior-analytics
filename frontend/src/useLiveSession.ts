// Hook that drives a live session: webcam capture -> JPEG frames over WebSocket
// -> per-frame results. The backend runs all the vision; we just send frames.

import { useCallback, useRef, useState } from "react";
import type { FrameResult, ReadyMessage } from "./types";

type Status = "idle" | "connecting" | "running" | "error";

function wsUrl(): string {
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${location.host}/ws/live`;
}

export function useLiveSession() {
  const [status, setStatus] = useState<Status>("idle");
  const [result, setResult] = useState<FrameResult | null>(null);

  const videoRef = useRef<HTMLVideoElement>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const timerRef = useRef<number | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const cfgRef = useRef({ width: 640, height: 480, fps: 12, quality: 0.7 });

  const stop = useCallback(() => {
    if (timerRef.current) window.clearInterval(timerRef.current);
    timerRef.current = null;
    wsRef.current?.close();
    wsRef.current = null;
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    setStatus("idle");
  }, []);

  const sendFrame = useCallback(() => {
    const video = videoRef.current;
    const ws = wsRef.current;
    if (!video || !ws || ws.readyState !== WebSocket.OPEN) return;
    if (ws.bufferedAmount > 1_000_000) return; // backpressure: skip if congested

    const { width, height, quality } = cfgRef.current;
    let canvas = canvasRef.current;
    if (!canvas) {
      canvas = document.createElement("canvas");
      canvasRef.current = canvas;
    }
    const vw = video.videoWidth || width;
    const vh = video.videoHeight || height;
    const scale = Math.min(width / vw, height / vh, 1);
    canvas.width = Math.round(vw * scale);
    canvas.height = Math.round(vh * scale);
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob(
      (blob) => {
        if (blob && ws.readyState === WebSocket.OPEN) {
          blob.arrayBuffer().then((buf) => ws.send(buf));
        }
      },
      "image/jpeg",
      quality,
    );
  }, []);

  const start = useCallback(
    async (features: string[]) => {
      setStatus("connecting");
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
        streamRef.current = stream;
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          await videoRef.current.play();
        }

        const ws = new WebSocket(wsUrl());
        ws.binaryType = "arraybuffer";
        wsRef.current = ws;

        ws.onopen = () => ws.send(JSON.stringify({ features }));
        ws.onerror = () => setStatus("error");
        ws.onclose = () => {
          if (timerRef.current) window.clearInterval(timerRef.current);
          timerRef.current = null;
        };
        ws.onmessage = (ev) => {
          const msg = JSON.parse(ev.data) as ReadyMessage | FrameResult;
          if ((msg as ReadyMessage).type === "ready") {
            const ready = msg as ReadyMessage;
            cfgRef.current = {
              width: ready.max_width ?? 640,
              height: ready.max_height ?? 480,
              fps: ready.target_fps ?? 12,
              quality: (ready.jpeg_quality ?? 70) / 100,
            };
            setStatus("running");
            timerRef.current = window.setInterval(sendFrame, 1000 / cfgRef.current.fps);
          } else {
            setResult(msg as FrameResult);
          }
        };
      } catch (err) {
        console.error(err);
        setStatus("error");
      }
    },
    [sendFrame],
  );

  return { status, result, start, stop, videoRef };
}
