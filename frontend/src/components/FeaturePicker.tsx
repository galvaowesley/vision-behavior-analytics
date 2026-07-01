// Lets the user enable only the features that make sense for their use.

import { IconCheck } from "../icons";
import type { FeatureInfo } from "../types";

interface Props {
  features: FeatureInfo[];
  enabled: Set<string>;
  disabled?: boolean;
  onToggle: (id: string) => void;
}

export function FeaturePicker({ features, enabled, disabled, onToggle }: Props) {
  return (
    <div className="feature-picker">
      {features.map((f) => (
        <label key={f.id} className="feature-chip" title={f.description}>
          <input
            type="checkbox"
            checked={enabled.has(f.id)}
            disabled={disabled}
            onChange={() => onToggle(f.id)}
          />
          <span className="feature-chip-box">
            <IconCheck size={11} strokeWidth={2.5} />
          </span>
          {f.label}
        </label>
      ))}
    </div>
  );
}
