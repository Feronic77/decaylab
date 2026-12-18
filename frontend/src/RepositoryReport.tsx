import { useState } from "react";
import { ArrowRight, Download, ChevronRight, Info } from "lucide-react";
import type { Analysis } from "./api";
import "./report.css";

const statuses = {
  blocked: "Blocked",
  unknown: "Unknown",
  match: "Allowed",
  inactive: "Inactive",
};
type Status = keyof typeof statuses;
const explanations = {
  version_conflict: "Recorded version violates a requirement.",
  python_excluded: "Python requirement excludes the target.",
  missing_package: "Active dependency has no recorded release.",
  missing_bound: "No Python requirement recorded.",
  unsupported_requirement: "Extra or URL needs additional metadata.",
};
type Edge = {
  source: string;
  target: string;
  requirement: string;
  matches: boolean | null;
};
type PackageRow = {
  id: string;
  version: string | null;
  status: Status;
  issues: (keyof typeof explanations)[];
  path: string[] | null;
  incoming: Edge[];
  requires_python: string | null;
};
type Environment = {
  python: string;
  project_match: boolean | null;
  packages: Record<string, PackageRow>;
  inactive_requirements: Edge[];
};
const verdicts = {
  blocked: "Exclusions found",
  incomplete: "Incomplete evidence",
  no_exclusions: "No metadata exclusions found",
};
type Report = {
  recorded: Environment;
  target: Environment;
  verdict: keyof typeof verdicts;
  counts: Record<Status, number>;
  requires_python: string | null;
  sample: string;
};
const order = Object.keys(statuses) as Status[];

function Badge({ status }: { status: Status }) {
  return <span className={"reportBadge " + status}>{statuses[status]}</span>;
}
function projectStatus(match: boolean | null): Status {
  return match === null ? "unknown" : match ? "match" : "blocked";
}

type Inspection = { inspect: (key: string) => void };
function Results({ report, inspect }: { report: Report } & Inspection) {
  const [filter, setFilter] = useState<Status | "all">("all");
  const { recorded, target } = report;
  const rows = Object.values(target.packages)
    .filter((p) => filter === "all" || p.status === filter)
    .sort((a, b) => order.indexOf(a.status) - order.indexOf(b.status));
  return (
    <>
      <div className="reportSummary">
        <div>
          <div role="status">
            <h2 className={report.verdict}>{verdicts[report.verdict]}</h2>
          </div>
          <p>
            Project Python requirement ·{" "}
            <code>{report.requires_python ?? "Not declared"}</code>
          </p>
        </div>
        {report.requires_python && (
          <div className="projectBounds">
            <span>Project</span>
            <Badge status={projectStatus(recorded.project_match)} />
            <ArrowRight />
            <Badge status={projectStatus(target.project_match)} />
          </div>
        )}
        <a
          download={report.sample + "-runtime-" + target.python + ".json"}
          href={
            "data:application/json;charset=utf-8," +
            encodeURIComponent(JSON.stringify(report, null, 2))
          }
        >
          <Download />
          Export report
        </a>
      </div>
      <div
        className="reportFilters"
        role="group"
        aria-label="Filter by target status"
      >
        <button
          aria-pressed={filter === "all"}
          onClick={() => setFilter("all")}
        >
          All packages · {Object.keys(target.packages).length}
        </button>
        {order.map((s) => (
          <button
            key={s}
            aria-pressed={filter === s}
            onClick={() => setFilter(s)}
          >
            {statuses[s]} · {report.counts[s]}
          </button>
        ))}
      </div>
      <div className="reportCols reportHead">
        <span>Package · recorded version</span>
        <span>Recorded · {recorded.python}</span>
        <span>Target · {target.python}</span>
        <span>Requires Python</span>
      </div>
      {rows.map((p) => (
        <details className="reportRow" key={p.id}>
          <summary className="reportCols">
            <span>
              <ChevronRight />
              {p.id} <small>{p.version ?? "Unknown"}</small>
            </span>
            <span>
              <em>{recorded.python}</em>
              <Badge status={recorded.packages[p.id]?.status ?? "inactive"} />
            </span>
            <span>
              <em>{target.python}</em>
              <Badge status={p.status} />
            </span>
            <code>{p.requires_python ?? "Unknown"}</code>
          </summary>
          <div className="rowEvidence">
            {p.issues.map((issue) => (
              <p key={issue}>{explanations[issue]}</p>
            ))}
            {p.path ? (
              <p>
                Target path · <code>{p.path.join(" → ")}</code>
              </p>
            ) : (
              <p>No active path from the project on Python {target.python}.</p>
            )}
            {p.incoming.map((e, i) => (
              <p key={i} className={e.matches === false ? "blocked" : ""}>
                {e.source} requires <code>{e.requirement}</code>
                {e.matches === false ? " · Version conflict" : ""}
              </p>
            ))}
            {p.version && (
              <button className="checkButton" onClick={() => inspect(p.id)}>
                View {p.id} in graph <ArrowRight />
              </button>
            )}
          </div>
        </details>
      ))}
      {!rows.length && (
        <p aria-live="polite" className="emptyReport">
          No packages with this target status.
        </p>
      )}
      {target.inactive_requirements.length > 0 && (
        <details className="ignored">
          <summary>
            Inactive requirements · {target.inactive_requirements.length}
          </summary>
          <p>
            These conditions are false on the target with no extras selected.
            Another active path can still require the same package.
          </p>
          {target.inactive_requirements.map((edge, i) => (
            <p key={i}>
              {edge.source} → <code>{edge.requirement}</code>
            </p>
          ))}
        </details>
      )}
    </>
  );
}

export function RepositoryReport({
  data,
  inspect,
}: { data: Analysis } & Inspection) {
  const [target, setTarget] = useState("3.9.0");
  const [report, setReport] = useState<Report>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const env = data.provenance.environment;
  async function compare() {
    setBusy(true);
    setError("");
    setReport(undefined);
    try {
      const response = await fetch("/api/runtime/report", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          sample: data.sample,
          analysis_id: data.id,
          captured: data.provenance.captured,
          target,
        }),
      });
      const result = await response.json();
      if (!response.ok)
        throw Error(
          typeof result.detail === "string"
            ? result.detail
            : "Use a Python version like 3.9.0.",
        );
      setReport(result);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to compare this snapshot.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <article className="repoReport">
      <div className="reportTop">
        <div>
          <h2>Repository runtime report</h2>
          <p>
            {data.sample} · Python {env.python_full_version} ·{" "}
            {env.platform_system}
          </p>
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (!busy) void compare();
          }}
        >
          <label>
            Target Python
            <input
              aria-label="Repository target Python"
              required
              pattern="3\.(0|[1-9][0-9]?)\.(0|[1-9][0-9]{0,2})"
              title="Enter a full Python version like 3.9.0"
              readOnly={busy}
              value={target}
              onChange={(e) => {
                setReport(undefined);
                setError("");
                setTarget(e.target.value);
              }}
            />
          </label>
          <button className="primary" aria-disabled={busy}>
            {busy ? "Comparing…" : "Compare"}
          </button>
        </form>
      </div>
      <div className="scopeNote">
        <Info />
        <span>
          Offline metadata check · Package versions and platform stay fixed. No
          new resolution, installs or tests.
        </span>
      </div>
      {busy && <p role="status">Comparing recorded dependencies…</p>}
      {error && <p role="alert">{error}</p>}
      {report ? (
        <Results report={report} inspect={inspect} />
      ) : (
        !busy &&
        !error && (
          <div className="emptyReport">
            Choose a Python version and select Compare to check the project and
            all recorded dependencies.
          </div>
        )
      )}
    </article>
  );
}
