import { useRef, useState } from "react";
import { Download, ExternalLink, ScanLine, X } from "lucide-react";
import "./runtime.css";

type Props = {
  name: string;
  requirements: string[];
  projectPython: string | null;
  origin: object;
};
type Result = {
  target: string;
  project_match: boolean | null;
  latest: string | null;
  candidate: {
    version: string;
    requires_python: string;
    filename: string;
  } | null;
  excluded: { version: string; requires_python: string[] } | null;
  unknown: { version: string } | null;
  skipped_files: number;
  reason: string;
  status:
    | "candidate"
    | "blocked"
    | "unknown"
    | "no_match"
    | "inactive"
    | "conditional";
  retrieved: string;
  cached: boolean;
  source: string;
};
const labels = {
  candidate: "Metadata match",
  blocked: "Python requirement blocks this target",
  unknown: "Insufficient evidence",
  no_match: "No matching release",
  inactive: "Inactive requirement",
  conditional: "More environment details needed",
};

export function RuntimeCheck({
  name,
  requirements,
  projectPython,
  origin,
}: Props) {
  const modal = useRef<HTMLDialogElement>(null);
  const opener = useRef<HTMLButtonElement>(null);
  const [target, setTarget] = useState("3.12.0");
  const [result, setResult] = useState<Result>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function inspect() {
    setBusy(true);
    setError("");
    setResult(undefined);
    try {
      const response = await fetch("/api/runtime", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name,
          target,
          requirements,
          project_python: projectPython,
        }),
      });
      const report = await response.json();
      if (!response.ok)
        throw Error(
          typeof report.detail === "string"
            ? report.detail
            : "Check the Python version and package requirements.",
        );
      setResult(report);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to check PyPI.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <button
        ref={opener}
        className="checkButton"
        aria-label={"Check Python for " + name}
        onClick={() => modal.current?.showModal()}
      >
        <ScanLine />
        Check Python
      </button>
      <dialog
        className="runtime"
        ref={modal}
        aria-label="Python runtime check"
        onClose={() => opener.current?.focus()}
      >
        <div className="row">
          <h2>Python runtime check</h2>
          <button
            onClick={() => modal.current?.close()}
            aria-label="Close runtime check"
          >
            <X />
          </button>
        </div>
        <div className="runtimeBody">
          <div
            className="constraints"
            role="region"
            aria-label="Package requirements"
            tabIndex={0}
          >
            {requirements.map((r, i) => (
              <code key={i}>{r}</code>
            ))}
          </div>
          <p>
            Only the package name is sent to PyPI. No files are installed or
            tested.
          </p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (!busy) void inspect();
            }}
          >
            <label>
              Target Python
              <input
                aria-label="Target Python"
                type="text"
                required
                pattern="3\.(0|[1-9][0-9]?)\.(0|[1-9][0-9]{0,2})"
                title="Use a full version like 3.12.0"
                value={target}
                readOnly={busy}
                onChange={(e) => {
                  setTarget(e.target.value);
                  setResult(undefined);
                  setError("");
                }}
              />
            </label>
            <button className="primary" aria-disabled={busy}>
              {busy ? "Checking…" : "Check PyPI"}
            </button>
          </form>
          {busy && <p role="status">Reading PyPI metadata…</p>}
          {error && <p role="alert">{error}</p>}
          {result && (
            <>
              <div className={"verdict " + result.status} role="status">
                <b>{labels[result.status]}</b>
                <p>{result.reason}</p>
                {result.candidate && (
                  <p>
                    <code>
                      {name} {result.candidate.version}
                    </code>{" "}
                    requires Python{" "}
                    <code>{result.candidate.requires_python}</code>
                  </p>
                )}
              </div>
              {projectPython && (
                <p className={result.project_match === false ? "warning" : ""}>
                  Project requires Python {projectPython} ·{" "}
                  {result.project_match == null
                    ? "Target unknown"
                    : result.project_match
                      ? "Target allowed"
                      : "Target excluded"}
                </p>
              )}
              <dl>
                <dt>Latest stable on PyPI</dt>
                <dd>{result.latest ?? "Unknown"}</dd>
                <dt>Highest metadata match</dt>
                <dd>{result.candidate?.version ?? "None found"}</dd>
              </dl>
              {result.excluded && (
                <p>
                  Release {result.excluded.version} excludes Python{" "}
                  {result.target}. Published Python constraints ·{" "}
                  <code>{result.excluded.requires_python.join(" or ")}</code>
                </p>
              )}
              {result.unknown && (
                <p>
                  Release {result.unknown.version} has missing or invalid Python
                  metadata.
                </p>
              )}
              {result.skipped_files > 0 && (
                <p>Unrecognized files skipped · {result.skipped_files}</p>
              )}
              {result.candidate && (
                <p>
                  Evidence · <code>{result.candidate.filename}</code>
                </p>
              )}
              <p>
                Stable, non-yanked wheels and source archives only. Wheel tags,
                platform support and transitive conflicts are unchecked.
              </p>
              <p>
                {result.cached ? "Cached" : "Retrieved"} ·{" "}
                {new Date(result.retrieved).toLocaleString()}
              </p>
              <div className="row evidenceLinks">
                <a href={result.source} target="_blank" rel="noreferrer">
                  PyPI index <ExternalLink />
                </a>
                <a
                  download={name + "-python-" + target + ".json"}
                  href={
                    "data:application/json;charset=utf-8," +
                    encodeURIComponent(
                      JSON.stringify({ ...result, origin }, null, 2),
                    )
                  }
                >
                  <Download />
                  Export check
                </a>
              </div>
            </>
          )}
        </div>
      </dialog>
    </>
  );
}
