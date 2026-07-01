// Compact SVG radial progress gauge used for the dashboard's headline KPIs.

interface Props {
  /** 0..1 */
  value: number;
  size?: number;
  stroke?: number;
  /** Any CSS color, including a var() reference so it can be theme-aware. */
  color: string;
  /** Text rendered in the center (defaults to a percentage of `value`). */
  centerLabel?: string;
}

export function Gauge({ value, size = 92, stroke = 8, color, centerLabel }: Props) {
  const clamped = Math.max(0, Math.min(1, value));
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const offset = c * (1 - clamped);
  const center = size / 2;
  const label = centerLabel ?? `${Math.round(clamped * 100)}%`;

  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} className="gauge" aria-hidden>
      <circle className="gauge-track" cx={center} cy={center} r={r} fill="none" strokeWidth={stroke} />
      <circle
        className="gauge-progress"
        cx={center}
        cy={center}
        r={r}
        fill="none"
        strokeWidth={stroke}
        strokeLinecap="round"
        transform={`rotate(-90 ${center} ${center})`}
        style={{
          stroke: color,
          strokeDasharray: c,
          strokeDashoffset: offset,
          transition: "stroke-dashoffset 400ms cubic-bezier(0.16,1,0.3,1)",
        }}
      />
      <text className="gauge-text" x={center} y={center} dominantBaseline="central" textAnchor="middle">
        {label}
      </text>
    </svg>
  );
}
