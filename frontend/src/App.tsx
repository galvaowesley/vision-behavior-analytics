// App shell: feature picker, recognition enrollment, and live/upload views.

import { useEffect, useState } from "react";
import { FeaturePicker } from "./components/FeaturePicker";
import { LiveView } from "./components/LiveView";
import { RecognitionPanel } from "./components/RecognitionPanel";
import { UploadView } from "./components/UploadView";
import { fetchFeatures } from "./api";
import type { FeatureInfo } from "./types";

export default function App() {
  const [features, setFeatures] = useState<FeatureInfo[]>([]);
  const [enabled, setEnabled] = useState<Set<string>>(new Set());
  const [mode, setMode] = useState<"live" | "upload">("live");

  useEffect(() => {
    fetchFeatures()
      .then((f) => {
        setFeatures(f);
        setEnabled(new Set(f.map((x) => x.id)));
      })
      .catch(() => setFeatures([]));
  }, []);

  const toggle = (id: string) =>
    setEnabled((prev) => {
      const next = new Set(prev);
      next.has(id) ? next.delete(id) : next.add(id);
      return next;
    });

  return (
    <div className="app">
      <header className="header">
        <div className="brand">
          <span className="brand-dot" /> Vision Behavior Analysis
        </div>
        <div className="tabs">
          <button className={mode === "live" ? "tab active" : "tab"} onClick={() => setMode("live")}>
            Live webcam
          </button>
          <button className={mode === "upload" ? "tab active" : "tab"} onClick={() => setMode("upload")}>
            Upload video
          </button>
        </div>
      </header>

      <div className="config">
        <FeaturePicker features={features} enabled={enabled} onToggle={toggle} />
        <RecognitionPanel />
      </div>

      {mode === "live" ? <LiveView enabled={enabled} /> : <UploadView enabled={enabled} />}
    </div>
  );
}
