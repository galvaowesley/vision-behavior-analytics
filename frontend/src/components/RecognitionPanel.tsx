// Enroll a person from a base image so the recognition feature can identify them.

import { useEffect, useState } from "react";
import { enrollFace, listEnrolled } from "../api";

export function RecognitionPanel() {
  const [name, setName] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [names, setNames] = useState<string[]>([]);
  const [status, setStatus] = useState<string>("");

  const refresh = () => listEnrolled().then(setNames).catch(() => setNames([]));
  useEffect(() => { refresh(); }, []);

  const submit = async () => {
    if (!name || !file) return;
    setStatus("enrolling…");
    try {
      await enrollFace(name, file);
      setStatus(`enrolled ${name}`);
      setName("");
      setFile(null);
      refresh();
    } catch (err) {
      setStatus((err as Error).message);
    }
  };

  return (
    <div className="recognition-panel">
      <div className="row">
        <input
          className="text-input"
          placeholder="Person name"
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <input type="file" accept="image/*" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
        <button className="btn" onClick={submit} disabled={!name || !file}>
          Enroll
        </button>
      </div>
      {status && <div className="hint">{status}</div>}
      {names.length > 0 && <div className="hint">Enrolled: {names.join(", ")}</div>}
    </div>
  );
}
