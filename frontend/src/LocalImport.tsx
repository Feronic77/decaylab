import { useState, useRef } from "react";
import { ArrowLeft, FileUp, Info, FileCode2 } from "lucide-react";
import "./local.css";

import { ManifestPanel, type Manifest } from "./ManifestPanel";
async function inspectFile(file: File): Promise<Manifest> {
  if (!["requirements.txt", "pyproject.toml"].includes(file.name))
    throw Error("Choose a file named requirements.txt or pyproject.toml.");
  if (file.size > 65536) throw Error("File exceeds 64 KiB.");
  const response = await fetch("/api/manifests/" + file.name, {
    method: "POST",
    headers: { "Content-Type": "text/plain; charset=utf-8" },
    body: file,
  });
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw Error(
      error?.detail || "Could not analyze this file. Check the local server.",
    );
  }
  return response.json();
}

export function LocalImport({ back }: { back: () => void }) {
  const picker = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [data, setData] = useState<Manifest>();

  async function open(file: File) {
    setBusy(true);
    setData(undefined);
    setError("");

    try {
      setData(await inspectFile(file));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Cannot read this file.");
    } finally {
      setBusy(false);
      requestAnimationFrame(() => {
        if (document.activeElement === document.body) picker.current?.focus();
      });
    }
  }
  return (
    <div className="importer">
      <button className="back" onClick={back}>
        <ArrowLeft />
        Sample explorer
      </button>
      <div className="heading">
        <h1>Local manifest</h1>
        <label className="primary picker">
          <FileUp />
          {data ? "Change file" : "Choose file"}
          <input
            ref={picker}
            disabled={busy}
            type="file"
            aria-label={
              data
                ? "Change file for local manifest"
                : "Choose file for local manifest"
            }
            accept=".txt,.toml"
            onChange={(e) => {
              const file = e.target.files?.[0];
              e.target.value = "";
              if (file) void open(file);
            }}
          />
        </label>
      </div>
      <p>
        Select <code>requirements.txt</code> or <code>pyproject.toml</code> ·
        UTF-8 · Up to 64 KiB and 200 declarations.
      </p>
      <div className="note">
        <Info />
        <span>
          Processed by your local server. Files stay out of history. No packages
          are installed or executed.
        </span>
      </div>
      {busy && <p role="status">Reading declarations…</p>}
      {error && <p role="alert">{error}</p>}
      {!data && !busy && (
        <article className="intro">
          <FileCode2 />
          <h2>Inspect direct dependencies</h2>
          <p>
            See package names, version constraints, extras and environment
            markers. For TOML, only the main project.dependencies list is
            analyzed.
          </p>
          <p>
            Use one named requirement per line. URLs, local paths, includes and
            pip options are unsupported.
          </p>
        </article>
      )}
      {data && <ManifestPanel data={data} />}
    </div>
  );
}
