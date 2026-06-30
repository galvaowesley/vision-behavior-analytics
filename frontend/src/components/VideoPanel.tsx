// Renders the video with the vision overlays on top and a magnified eye view.

import { useEffect, useRef, type RefObject } from "react";
import { drawOverlay, eyeRegion, type OverlayLayers } from "../overlay";
import type { FrameResult } from "../types";

interface Props {
  videoRef: RefObject<HTMLVideoElement>;
  result: FrameResult | null;
  layers: OverlayLayers;
  controls?: boolean;
}

export function VideoPanel({ videoRef, result, layers, controls = false }: Props) {
  const overlayRef = useRef<HTMLCanvasElement | null>(null);
  const zoomRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const video = videoRef.current;
    const overlay = overlayRef.current;
    if (!video || !overlay || !result) return;

    const w = video.clientWidth;
    const h = video.clientHeight;
    if (overlay.width !== w || overlay.height !== h) {
      overlay.width = w;
      overlay.height = h;
    }
    const ctx = overlay.getContext("2d");
    if (ctx) drawOverlay(ctx, result, w, h, layers);

    // Magnified eye region cropped from the live video pixels.
    const zoom = zoomRef.current;
    const region = eyeRegion(result);
    if (zoom && region && video.videoWidth) {
      const zctx = zoom.getContext("2d");
      if (zctx) {
        zctx.clearRect(0, 0, zoom.width, zoom.height);
        zctx.drawImage(
          video,
          region.x * video.videoWidth,
          region.y * video.videoHeight,
          region.w * video.videoWidth,
          region.h * video.videoHeight,
          0,
          0,
          zoom.width,
          zoom.height,
        );
      }
    }
  }, [result, layers, videoRef]);

  return (
    <div className="video-panel">
      <div className="video-stage">
        <video ref={videoRef} className="video" playsInline muted controls={controls} />
        <canvas ref={overlayRef} className="overlay" />
      </div>
      <div className="eye-zoom">
        <span className="eye-zoom-label">Eye tracking</span>
        <canvas ref={zoomRef} width={260} height={130} className="eye-zoom-canvas" />
      </div>
    </div>
  );
}
