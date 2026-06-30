// Tiny dependency-free canvas sparkline for a numeric time series.

import { useEffect, useRef } from "react";

interface Props {
  data: number[];
  color?: string;
  min?: number;
  max?: number;
  height?: number;
}

export function Sparkline({ data, color = "#34d399", min, max, height = 44 }: Props) {
  const ref = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const w = canvas.clientWidth;
    const h = height;
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.clearRect(0, 0, w, h);
    if (data.length < 2) return;

    const lo = min ?? Math.min(...data);
    const hi = max ?? Math.max(...data);
    const range = hi - lo || 1;
    const stepX = w / (data.length - 1);

    ctx.beginPath();
    data.forEach((v, i) => {
      const x = i * stepX;
      const y = h - ((v - lo) / range) * (h - 4) - 2;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.5;
    ctx.stroke();
  }, [data, color, min, max, height]);

  return <canvas ref={ref} className="sparkline" style={{ height }} />;
}
