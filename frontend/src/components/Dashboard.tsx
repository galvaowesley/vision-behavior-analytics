// Temporal statistics panel: headline KPI gauges, secondary metric cards and trend charts.

import { Gauge } from "./Gauge";
import { Sparkline } from "./Sparkline";
import {
  IconActivity,
  IconBars,
  IconCrosshair,
  IconEye,
  IconGauge,
  IconMoon,
  IconSmile,
  IconTarget,
  IconUser,
  type IconProps,
} from "../icons";
import type { FrameResult } from "../types";

interface Props {
  result: FrameResult | null;
  history: FrameResult[];
}

type Tone = "good" | "warn" | "bad" | "neutral";

// CSS variables so the gauges recolor with the active theme.
const TONE_COLOR: Record<Tone, string> = {
  good: "var(--success)",
  warn: "var(--warning)",
  bad: "var(--danger)",
  neutral: "var(--primary)",
};

function pct(v: number): string {
  return `${Math.round(v * 100)}%`;
}

function Badge({ tone, children }: { tone: Tone; children: string }) {
  return <span className={`badge tone-${tone}`}>{children}</span>;
}

function HeroCard({
  icon: Icon,
  label,
  value,
  tone,
  badge,
  hint,
}: {
  icon: (props: IconProps) => JSX.Element;
  label: string;
  value: number;
  tone: Tone;
  badge: string;
  hint: string;
}) {
  return (
    <div className={`hero-card tone-${tone}`}>
      <Gauge value={value} color={TONE_COLOR[tone]} />
      <div className="hero-body">
        <span className="hero-label">
          <Icon size={14} />
          {label}
        </span>
        <Badge tone={tone}>{badge}</Badge>
        <span className="hero-hint">{hint}</span>
      </div>
    </div>
  );
}

function MetricCard({
  icon: Icon,
  label,
  value,
  hint,
  progress,
  progressColor = "var(--primary)",
}: {
  icon: (props: IconProps) => JSX.Element;
  label: string;
  value: string;
  hint?: string;
  progress?: number;
  progressColor?: string;
}) {
  return (
    <div className="metric-card">
      <div className="metric-head">
        <span className="metric-icon">
          <Icon size={15} />
        </span>
        <span className="metric-label">{label}</span>
      </div>
      <span className="metric-value">{value}</span>
      {progress !== undefined && (
        <div className="metric-track" role="presentation">
          <span
            className="metric-track-fill"
            style={{ width: `${Math.max(0, Math.min(1, progress)) * 100}%`, background: progressColor }}
          />
        </div>
      )}
      {hint && <span className="metric-hint">{hint}</span>}
    </div>
  );
}

function Trend({
  label,
  current,
  data,
  color,
  min,
  max,
}: {
  label: string;
  current: string;
  data: number[];
  color: string;
  min?: number;
  max?: number;
}) {
  return (
    <div className="chart">
      <div className="chart-head">
        <span className="chart-label">{label}</span>
        <span className="chart-current">{current}</span>
      </div>
      <Sparkline data={data} color={color} min={min} max={max} />
    </div>
  );
}

export function Dashboard({ result, history }: Props) {
  if (!result) {
    return (
      <div className="dashboard-empty">
        <IconGauge size={30} />
        <span className="dashboard-empty-title">No statistics yet</span>
        <span className="dashboard-empty-hint">
          Start a session to see live gaze, drowsiness, attention and pose metrics here.
        </span>
      </div>
    );
  }

  const r = result;
  const movement = history.map((h) => h.gaze.movement_rate);
  const attention = history.map((h) => h.attention.attention_score);
  const drowsiness = history.map((h) => h.drowsiness.score);
  const gesticulation = history.map((h) => h.gesture.gesticulation_rate);

  const drowsyTone: Tone = r.drowsiness.level === "drowsy" ? "bad" : r.drowsiness.level === "mild" ? "warn" : "good";
  const attnTone: Tone = r.attention.on_screen && r.attention.attention_score >= 0.6 ? "good" : r.attention.on_screen ? "warn" : "bad";

  return (
    <div className="dashboard">
      <header className="dashboard-head">
        <div>
          <h2 className="section-title">Behavioral signals</h2>
          <p className="section-sub">Live per-frame analysis</p>
        </div>
        <div className="session-stats">
          <span className="session-stat">
            <IconGauge size={13} />
            <b>{r.fps.toFixed(0)}</b> fps
          </span>
          <span className="session-stat">
            <b>{r.process_ms.toFixed(0)}</b> ms
          </span>
          <span className="session-stat">
            frame <b>#{r.frame_index}</b>
          </span>
        </div>
      </header>

      <div className="kpi-row">
        <HeroCard
          icon={IconTarget}
          label="Attention"
          value={r.attention.attention_score}
          tone={attnTone}
          badge={r.attention.on_screen ? "On screen" : "Off screen"}
          hint={`Dispersion ${pct(r.attention.dispersion_score)}`}
        />
        <HeroCard
          icon={IconMoon}
          label="Drowsiness"
          value={r.drowsiness.score}
          tone={drowsyTone}
          badge={r.drowsiness.level}
          hint={`PERCLOS ${pct(r.drowsiness.perclos)} · ${r.drowsiness.blink_rate.toFixed(0)} blinks/min`}
        />
      </div>

      <div className="metrics-grid">
        <MetricCard icon={IconSmile} label="Emotion" value={r.emotion.dominant} hint={r.emotion.source} />
        <MetricCard
          icon={IconEye}
          label="Gaze"
          value={r.gaze.behavior}
          hint={`${r.gaze.state}${r.gaze.blink ? " · blink" : ""}`}
        />
        <MetricCard
          icon={IconUser}
          label="Recognition"
          value={r.recognition.name ?? "—"}
          hint={r.recognition.recognized ? `similarity ${r.recognition.similarity.toFixed(2)}` : "not enrolled"}
        />
        <MetricCard icon={IconActivity} label="Posture" value={r.pose.posture} hint={`motion ${r.pose.motion_energy.toFixed(2)}`} />
        <MetricCard
          icon={IconBars}
          label="Gesticulation"
          value={r.gesture.activity}
          hint={`${r.gesture.hands_count} hand(s)`}
        />
        <MetricCard
          icon={IconCrosshair}
          label="Head dispersion"
          value={pct(r.attention.dispersion_score)}
          progress={r.attention.dispersion_score}
          progressColor="var(--info)"
          hint={`yaw ${r.attention.head_yaw.toFixed(0)}° · pitch ${r.attention.head_pitch.toFixed(0)}°`}
        />
      </div>

      <div className="charts-section">
        <h3 className="section-title section-title-sm">Trends</h3>
        <div className="charts">
          <Trend label="Eye movement rate" current={r.gaze.movement_rate.toFixed(2)} data={movement} color="#0ea5e9" />
          <Trend label="Attention" current={pct(r.attention.attention_score)} data={attention} color="#6366f1" min={0} max={1} />
          <Trend label="Drowsiness" current={pct(r.drowsiness.score)} data={drowsiness} color="#f59e0b" min={0} max={1} />
          <Trend
            label="Gesticulation"
            current={r.gesture.gesticulation_rate.toFixed(2)}
            data={gesticulation}
            color="#8b5cf6"
          />
        </div>
      </div>
    </div>
  );
}
