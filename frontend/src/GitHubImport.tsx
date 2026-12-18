import { useState } from "react";
import {
  ArrowLeft,
  GitBranch,
  GitCommitHorizontal,
  Info,
  ScanLine,
  ExternalLink,
} from "lucide-react";
import { ManifestPanel, type Manifest } from "./ManifestPanel";

type Snapshot = {
  repository: string;
  commit: string;
  retrieved: string;
  cached: boolean;
  skipped: Record<string, string>;
  manifests: Manifest[];
};

export function GitHubImport({ back }: { back: () => void }) {
  const [url, setUrl] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [snapshot, setSnapshot] = useState<Snapshot>();
  const [index, select] = useState(0);
  async function analyze() {
    setBusy(true);
    setSnapshot(undefined);
    select(0);
    setError("");
    try {
      const response = await fetch("/api/github", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: url.trim() }),
      });
      const result = await response.json();
      if (!response.ok)
        throw Error(
          typeof result.detail === "string"
            ? result.detail
            : "Check the repository URL.",
        );
      setSnapshot(result);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not import this repository.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="importer github">
      <button className="back" onClick={back}>
        <ArrowLeft />
        Sample explorer
      </button>
      <h1>Public GitHub repository</h1>
      <p>
        Enter a repository URL to inspect the default branch at its latest
        commit.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (!busy) void analyze();
        }}
      >
        <label>
          <GitBranch />
          <input
            type="url"
            aria-label="Repository URL"
            placeholder="https://github.com/pallets/flask"
            value={url}
            maxLength={200}
            autoComplete="off"
            spellCheck={false}
            required
            readOnly={busy}
            onChange={(e) => {
              setUrl(e.target.value);
              setError("");
              setSnapshot(undefined);
            }}
          />
        </label>
        <button
          className="primary"
          disabled={!url.trim()}
          aria-disabled={busy || !url.trim()}
        >
          <ScanLine />
          {busy ? "Inspecting…" : "Analyze repository"}
        </button>
      </form>
      <div className="note">
        <Info />
        <span>
          Contacts GitHub anonymously. Reads only root manifests. No cloning,
          installation or code execution.
        </span>
      </div>
      {busy && <p role="status">Checking the commit and reading manifests…</p>}
      {error && <p role="alert">{error}</p>}
      {!snapshot && !busy && (
        <article className="intro">
          <GitBranch />
          <h2>Inspect declared dependencies</h2>
          <p>
            DecayLab checks pyproject.toml and requirements.txt separately. Each
            result includes the commit and a file fingerprint.
          </p>
          <p>Public repositories only · 64 KiB and 200 declarations per file</p>
        </article>
      )}
      {snapshot && (
        <SnapshotView data={snapshot} index={index} select={select} />
      )}
    </div>
  );
}

function SnapshotView({
  data,
  index,
  select,
}: {
  data: Snapshot;
  index: number;
  select: (n: number) => void;
}) {
  const { manifests, ...source } = data;
  const current = manifests[index];
  return (
    <>
      <div className="revision">
        <strong>{source.repository}</strong>
        <a
          href={
            "https://github.com/" +
            source.repository +
            "/commit/" +
            source.commit
          }
          target="_blank"
          rel="noreferrer"
          title={source.commit}
        >
          <GitCommitHorizontal />
          {source.commit.slice(0, 12)}
          <ExternalLink />
        </a>
        <span>
          {source.cached ? "Cached" : "Retrieved"} ·{" "}
          {new Date(source.retrieved).toLocaleString()}
        </span>
      </div>
      {Object.entries(source.skipped).map(([name, message]) => (
        <p key={name} className="skipped">
          Skipped {name} · {message}
        </p>
      ))}
      {manifests.length > 1 && (
        <div
          className="row tabs"
          role="group"
          aria-label="Repository manifests"
        >
          {manifests.map((m, i) => (
            <button
              key={m.manifest}
              aria-pressed={i === index}
              onClick={() => select(i)}
            >
              {m.manifest}
            </button>
          ))}
        </div>
      )}
      <ManifestPanel key={current.manifest} data={current} source={source} />
    </>
  );
}
