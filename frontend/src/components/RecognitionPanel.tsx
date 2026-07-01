// Enroll a person from a base image so the recognition feature can identify them.

import { useEffect, useState } from "react";
import { enrollFace, listEnrolled } from "../api";
import { IconAlertTriangle, IconCheckCircle, IconUser, IconUploadCloud } from "../icons";

type StatusTone = "idle" | "busy" | "good" | "bad";

export function RecognitionPanel() {
  const [name, setName] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [names, setNames] = useState<string[]>([]);
  const [status, setStatus] = useState<string>("");
  const [tone, setTone] = useState<StatusTone>("idle");

  const refresh = () => listEnrolled().then(setNames).catch(() => setNames([]));
  useEffect(() => { refresh(); }, []);

  const submit = async () => {
    if (!name || !file) return;
    setTone("busy");
    setStatus("Enrolling…");
    try {
      await enrollFace(name, file);
      setTone("good");
      setStatus(`Enrolled ${name}`);
      setName("");
      setFile(null);
      refresh();
    } catch (err) {
      setTone("bad");
      setStatus((err as Error).message);
    }
  };

  return (
    <div className="recognition-panel">
      <span className="field-group-label">Face recognition</span>
      <div className="row">
        <div className="recognition-field">
          <label className="field-label visually-hidden" htmlFor="recognition-name">
            Person name
          </label>
          <input
            id="recognition-name"
            className="text-input"
            placeholder="Person name"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        </div>
        <label className="btn file-btn">
          <IconUploadCloud size={15} />
          <span className="file-name">{file ? file.name : "Choose photo"}</span>
          <input
            type="file"
            accept="image/*"
            aria-label="Enrollment photo"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
        </label>
        <button className="btn primary" onClick={submit} disabled={!name || !file}>
          Enroll
        </button>
      </div>

      {status && (
        <div className={`hint ${tone === "good" ? "tone-good" : tone === "bad" ? "tone-bad" : ""}`} role="status" aria-live="polite">
          {tone === "good" && <IconCheckCircle size={13} />}
          {tone === "bad" && <IconAlertTriangle size={13} />}
          {status}
        </div>
      )}

      {names.length > 0 && (
        <div className="enrolled-list">
          {names.map((n) => (
            <span key={n} className="enrolled-pill">
              <IconUser size={12} />
              {n}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
