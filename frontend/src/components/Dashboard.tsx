// Temporal statistics panel: current metric cards plus sparkline time series.

import { Sparkline } from "./Sparkline";
import type { FrameResult } from "../types";

interface Props {
  result: FrameResult | null;
  history: FrameResult[];
}

function pct(v: number): string {
  return `${Math.round(v * 100)}%`;
}

function Card({ label, value, hint, tone }: { label: string; value: string; hint?: string; tone?: string }) {
  return (
    <div className={`card ${tone ?? ""}`}>
      <div className="card-label">{label}</div>
      <div className="card-value">{value}</div>
      {hint && <div className="card-hint">{hint}</div>}
    </div>
  );
}

export function Dashboard({ result, history }: Props) {
  if (!result) {
    return <div className="dashboard-empty">Start a session to see live statistics.</div>;
  }

  const r = result;
  const movement = history.map((h) => h.gaze.movement_rate);
  const attention = history.map((h) => h.attention.attention_score);
  const drowsiness = history.map((h) => h.drowsiness.score);
  const gesticulation = history.map((h) => h.gesture.gesticulation_rate);

  const drowsyTone = r.drowsiness.level === "drowsy" ? "tone-bad" : r.drowsiness.level === "mild" ? "tone-warn" : "tone-good";
  const attnTone = r.attention.on_screen ? "tone-good" : "tone-warn";

  return (
    <div className="dashboard">
      <div className="status-row">
        <span>{r.fps.toFixed(0)} fps</span>
        <span>{r.process_ms.toFixed(0)} ms/frame</span>
        <span>frame #{r.frame_index}</span>
      </div>

      <div className="cards">
        <Card label="Emotion" value={r.emotion.dominant} hint={r.emotion.source} />
        <Card label="Gaze" value={r.gaze.behavior} hint={`${r.gaze.state}${r.gaze.blink ? " · blink" : ""}`} />
        <Card label="Drowsiness" value={r.drowsiness.level} tone={drowsyTone}
          hint={`PERCLOS ${pct(r.drowsiness.perclos)} · ${r.drowsiness.blink_rate.toFixed(0)} blinks/min`} />
        <Card label="Attention" value={pct(r.attention.attention_score)} tone={attnTone}
          hint={r.attention.on_screen ? "on screen" : "off screen"} />
        <Card label="Recognition" value={r.recognition.name ?? "—"}
          hint={r.recognition.recognized ? `sim ${r.recognition.similarity.toFixed(2)}` : "not enrolled"} />
        <Card label="Posture" value={r.pose.posture} hint={`motion ${r.pose.motion_energy.toFixed(2)}`} />
        <Card label="Gesticulation" value={r.gesture.activity} hint={`${r.gesture.hands_count} hand(s)`} />
        <Card label="Dispersion" value={pct(r.attention.dispersion_score)}
          hint={`yaw ${r.attention.head_yaw.toFixed(0)}° pitch ${r.attention.head_pitch.toFixed(0)}°`} />
      </div>

      <div className="charts">
        <div className="chart">
          <span className="chart-label">Eye movement rate</span>
          <Sparkline data={movement} color="#34d399" />
        </div>
        <div className="chart">
          <span className="chart-label">Attention</span>
          <Sparkline data={attention} color="#38bdf8" min={0} max={1} />
        </div>
        <div className="chart">
          <span className="chart-label">Drowsiness</span>
          <Sparkline data={drowsiness} color="#f59e0b" min={0} max={1} />
        </div>
        <div className="chart">
          <span className="chart-label">Gesticulation</span>
          <Sparkline data={gesticulation} color="#a78bfa" />
        </div>
      </div>
    </div>
  );
}
