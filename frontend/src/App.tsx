// App shell: feature picker, recognition enrollment, and live/upload views.

import { useEffect, useState } from "react";
import { FeaturePicker } from "./components/FeaturePicker";
import { LiveView } from "./components/LiveView";
import { RecognitionPanel } from "./components/RecognitionPanel";
import { UploadView } from "./components/UploadView";
import { fetchFeatures } from "./api";
import { IconCamera, IconLogoMark, IconMoon, IconSun, IconUploadCloud } from "./icons";
import type { FeatureInfo } from "./types";

type Theme = "light" | "dark";

export default function App() {
  const [features, setFeatures] = useState<FeatureInfo[]>([]);
  const [enabled, setEnabled] = useState<Set<string>>(new Set());
  const [mode, setMode] = useState<"live" | "upload">("live");
  const [theme, setTheme] = useState<Theme>(
    () => (document.documentElement.dataset.theme as Theme) || "light",
  );

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("theme", theme);
    } catch {
      /* storage unavailable — ignore */
    }
  }, [theme]);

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
      <a className="skip-link" href="#main-content">
        Skip to content
      </a>

      <header className="header">
        <div className="brand">
          <span className="brand-mark">
            <IconLogoMark size={18} />
          </span>
          Vision Behavior Analysis
          <span className="brand-sub">Real-time computer-vision analytics</span>
        </div>
        <div className="header-actions">
          <div className="tabs" role="tablist" aria-label="Input source">
            <button
              role="tab"
              id="tab-live"
              aria-selected={mode === "live"}
              aria-controls="main-content"
              className={mode === "live" ? "tab active" : "tab"}
              onClick={() => setMode("live")}
            >
              <IconCamera size={15} />
              Live webcam
            </button>
            <button
              role="tab"
              id="tab-upload"
              aria-selected={mode === "upload"}
              aria-controls="main-content"
              className={mode === "upload" ? "tab active" : "tab"}
              onClick={() => setMode("upload")}
            >
              <IconUploadCloud size={15} />
              Upload video
            </button>
          </div>
          <button
            className="icon-btn"
            onClick={() => setTheme((t) => (t === "light" ? "dark" : "light"))}
            aria-label={theme === "light" ? "Switch to dark mode" : "Switch to light mode"}
            title={theme === "light" ? "Dark mode" : "Light mode"}
          >
            {theme === "light" ? <IconMoon size={17} /> : <IconSun size={17} />}
          </button>
        </div>
      </header>

      <div className="config">
        <div className="field-group">
          <span className="field-group-label">Features</span>
          <FeaturePicker features={features} enabled={enabled} onToggle={toggle} />
        </div>
        <RecognitionPanel />
      </div>

      <div id="main-content" role="tabpanel" aria-labelledby={mode === "live" ? "tab-live" : "tab-upload"}>
        {mode === "live" ? <LiveView enabled={enabled} /> : <UploadView enabled={enabled} />}
      </div>
    </div>
  );
}
