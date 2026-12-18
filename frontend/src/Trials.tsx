import { useEffect, useRef, useState } from "react";
import { Download, FlaskConical, ChevronRight, RefreshCw } from "lucide-react";
import demo from "./label-trials.json";
import { api } from "./api";
import { Backtest } from "./Backtest";
import "./trials.css";

const outcomes: Record<string, string> = {
  passed: "Passed",
  regression: "Regression",
  install_failed: "Install failed",
  untested: "Untested",
  inconclusive: "Inconclusive",
  test_error: "Test error",
};
const titles: Record<string, string> = {
  baseline: "Baseline",
  regression: "Core upgrade",
  "repair-core": "Core patch",
  "repair-adapter": "Adapter upgrade",
  "upgrade-both": "Upgrade both",
  conflict: "Conflicting pins",
  "unsupported-python": "Python ≥3.13",
  unavailable: "Missing release",
  "no-tests": "No test suite",
};
const explanations: Record<string, string> = {
  baseline: "Both label tests passed with the original versions.",
  regression:
    "Both tests expected a string. Core 2.0 returned a dictionary containing the label instead.",
  "repair-core":
    "Core 2.1 restored the string return value by default. The original adapter passed both tests.",
  "repair-adapter":
    "Adapter 2.0 reads the label from the dictionary returned by Core 2.0. Both tests passed.",
  "upgrade-both":
    "Both packages changed from the failing pair. The same tests passed.",
  conflict:
    "Adapter 3.0 requires Core 2.1 or later. The scenario pins Core 2.0.",
  "unsupported-python":
    "Core 3.0 requires Python 3.13 or later. The container uses Python 3.12.",
  unavailable: "The offline fixture wheelhouse has no Core 99.0 release.",
  "no-tests":
    "Installation succeeded. Pytest collected no tests, so this run provides no test evidence.",
};

type Summary = {
  id: string;
  runtime: string;
  mode: string;
  state: string;
  recorded: string;
};
type Search = {
  status: string;
  tested: number;
  budget: number;
  available: number;
  repairs: {
    case: string;
    changes: { package: string; before: string; after: string }[];
  }[];
};
type RecordData = Pick<
  typeof demo,
  "recorded" | "trials" | "fixture_sha256"
> & { image?: string };
type Run = RecordData &
  Summary & {
    current: string | null;
    updated: string;
    stage: string;
    total: number;
    search?: Search;
    error?: string;
  };

export function Trials() {
  const [historical, setHistorical] = useState(false);
  return (
    <div className="trials">
      <div className="trialViews" role="group" aria-label="Trial view">
        <button aria-pressed={!historical} onClick={() => setHistorical(false)}>
          Trial runs
        </button>
        <button aria-pressed={historical} onClick={() => setHistorical(true)}>
          Historical backtest
        </button>
      </div>
      {historical ? <Backtest /> : <Runs />}
    </div>
  );
}

function Runs() {
  const [history, setHistory] = useState<Summary[]>();
  const [id, setId] = useState("");
  const [run, setRun] = useState<Run>();
  const [selected, select] = useState("regression");
  const detail = useRef<HTMLElement>(null);
  function inspect(caseName: string) {
    select(caseName);
    requestAnimationFrame(() => detail.current?.focus());
  }
  const [refresh, update] = useState(0);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    let timer: number | undefined;
    async function load() {
      try {
        const [items, detail] = await Promise.all([
          api<Summary[]>("trials"),
          id ? api<Run>("trials/" + id) : undefined,
        ]);
        if (!active) return;
        setHistory(items);
        setRun(detail);
        setError("");
        if (
          detail?.state === "running" ||
          items.some((r) => r.state === "running")
        )
          timer = window.setTimeout(load, 1200);
      } catch {
        if (active) setError("Cannot read trial history. Refresh to retry.");
      }
    }
    void load();
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [id, refresh]);
  const data = id ? run : demo;
  return (
    <div>
      <div className="heading">
        <h1>Compatibility trials</h1>
        {data && (
          <a
            download={id ? id + ".json" : "label-trials.json"}
            href={
              "data:application/json;charset=utf-8," +
              encodeURIComponent(JSON.stringify(data, null, 2))
            }
          >
            <Download />
            Export evidence
          </a>
        )}
      </div>
      <div className="runPicker">
        <label>
          Run history
          <select
            aria-label="Run history"
            value={id}
            onChange={(e) => {
              if (id === e.target.value) return;
              setRun(undefined);
              select("regression");
              setId(e.target.value);
              setError("");
            }}
          >
            <option value="">Recorded demo · Label formatter</option>
            {history?.map((h) => (
              <option key={h.id} value={h.id}>
                Python {h.runtime} · {h.mode} · {h.state} ·{" "}
                {new Date(h.recorded).toLocaleString()}
              </option>
            ))}
          </select>
        </label>
        <button
          aria-label="Refresh runs"
          title="Refresh runs"
          onClick={() => update((n) => n + 1)}
        >
          <RefreshCw />
        </button>
      </div>
      {error && <p role="alert">{error}</p>}
      {!error && !id && history?.length === 0 && (
        <p>
          Showing the recorded demo. Run the local trial CLI and refresh to see
          your own results.
        </p>
      )}
      {id && !run && !error && <p role="status">Loading evidence…</p>}
      {run && (
        <div className="progress" role="status">
          <progress
            aria-label="Completed trials"
            max={run.total}
            value={run.trials.length}
          />
          <span>
            {run.trials.length} of {run.total} trials · {run.stage}{" "}
            {run.current ?? ""} {run.error ?? ""}
          </span>
          <small>
            Updated {new Date(run.updated).toLocaleString()} · {run.id}
          </small>
        </div>
      )}
      {run?.search && (
        <div className="recommendations">
          <h2>
            {run.search.status === "found"
              ? "Smallest repairs found within the tested candidates"
              : run.search.status === "inconclusive"
                ? "Baseline or regression unverified"
                : "No passing repair found"}
          </h2>
          <p>
            {run.search.tested} of {run.search.available} eligible candidates
            tested · Budget {run.search.budget} · Compared with the failing core
            upgrade
          </p>
          {run.search.repairs.map((r) => (
            <button
              key={r.case}
              aria-pressed={selected === r.case}
              onClick={() => inspect(r.case)}
            >
              {r.changes.map((c) => (
                <code key={c.package}>
                  {c.package} {c.before} → {c.after}
                </code>
              ))}
              <span>View passing tests</span>
              <ChevronRight />
            </button>
          ))}
        </div>
      )}
      {data && data.trials.length > 0 && (
        <Evidence
          key={id}
          recording={data}
          local={!!id}
          detail={detail}
          selected={selected}
          select={select}
        />
      )}
    </div>
  );
}

function Evidence({
  recording,
  local,
  detail,
  selected,
  select,
}: {
  recording: RecordData;
  local: boolean;
  detail: React.RefObject<HTMLElement | null>;
  selected: string;
  select: (caseName: string) => void;
}) {
  const selectedRow = useRef<HTMLButtonElement>(null);
  const run =
    recording.trials.find((t) => t.case === selected) ?? recording.trials[0];
  return (
    <>
      <div className="meta">
        <FlaskConical />
        {local ? "Local run" : "Recorded demo"} · Label formatter <i /> Python{" "}
        {run.python} <i />
        {new Date(recording.recorded).toLocaleString()}
      </div>
      <div className="trialGrid">
        <article>
          <div className="bar">
            <h2>Scenario comparison</h2>
            <span>Isolated Docker runs</span>
          </div>
          <div className="trialLine trialHeader">
            <span>Scenario</span>
            <span>Core</span>
            <span>Adapter</span>
            <span>Test results</span>
            <span>Outcome</span>
          </div>
          {recording.trials.map((t) => (
            <button
              key={t.case}
              className="trialLine"
              ref={t.case === run.case ? selectedRow : null}
              aria-pressed={t.case === run.case}
              onClick={(event) => {
                select(t.case);
                if (
                  event.detail === 0 ||
                  window.matchMedia("(max-width:1100px)").matches
                ) {
                  requestAnimationFrame(() => detail.current?.focus());
                }
              }}
            >
              <span>{titles[t.case]}</span>
              <code>
                <em>Core </em>
                {t.pins["lab-core"]}
              </code>
              <code>
                <em>Adapter </em>
                {t.pins["lab-adapter"]}
              </code>
              <span>
                {!t.tests
                  ? "Not run"
                  : t.tests.counts.failed
                    ? t.tests.counts.failed + " failed"
                    : t.tests.counts.passed
                      ? t.tests.counts.passed + " passed"
                      : "None collected"}
              </span>
              <span className={"outcome " + t.comparison}>
                {outcomes[t.comparison]}
                <ChevronRight />
              </span>
            </button>
          ))}
          <footer>
            Versions refer to two purpose-built packages, lab-core and
            lab-adapter.
          </footer>
        </article>
        <article
          className="trialDetail"
          aria-label={titles[run.case] + " evidence"}
          onKeyDown={(event) => {
            if (event.key === "Escape") selectedRow.current?.focus();
          }}
          key={run.case}
          ref={detail}
          tabIndex={-1}
        >
          <button
            className="backToTrials"
            onClick={() => selectedRow.current?.focus()}
          >
            Back to scenarios
          </button>
          <div className="bar">
            <h2>{titles[run.case]}</h2>
            <span className={"outcome " + run.comparison}>
              {outcomes[run.comparison]}
            </span>
          </div>
          <section>
            <p>{local ? describe(run) : explanations[run.case]}</p>
            <dl>
              <dt>Install · pip {run.pip}</dt>
              <dd>
                {run.install.exit === 0 ? "Installed" : "Failed"} ·{" "}
                {run.install.seconds.toFixed(2)} s
              </dd>
              <dt>Tests · pytest {run.pytest}</dt>
              <dd>
                {run.tests ? run.tests.seconds.toFixed(2) + " s" : "Not run"}
              </dd>
              <dt>Total elapsed</dt>
              <dd>{run.elapsed.toFixed(2)} s</dd>
            </dl>
            {run.tests && (
              <p>
                {run.tests.counts.passed} passed · {run.tests.counts.failed}{" "}
                failed · {run.tests.counts.skipped} skipped ·{" "}
                {run.tests.counts.errors} errors
              </p>
            )}
          </section>
          {run.tests && (
            <details open={run.tests.exit !== 0}>
              <summary>Pytest log · exit {run.tests.exit}</summary>
              <pre tabIndex={0}>{run.tests.log}</pre>
            </details>
          )}
          <details open={!run.tests}>
            <summary>Installation log · exit {run.install.exit}</summary>
            <pre tabIndex={0}>{run.install.log}</pre>
          </details>
          <details>
            <summary>Reproducibility</summary>
            <p>Container image</p>
            <code>{recording.image}</code>
            <p>Fixture SHA-256</p>
            <code>{recording.fixture_sha256}</code>
          </details>
        </article>
      </div>
      <p>
        Recorded from controlled fixtures. These results apply only to the
        listed versions and tests.
      </p>
    </>
  );
}

function describe(run: RecordData["trials"][number]) {
  if (run.comparison === "inconclusive")
    return "The baseline or test coverage prevents a reliable comparison.";
  if (!run.tests)
    return (
      run.install.log.split("\n").find((line) => line.startsWith("ERROR:")) ??
      "Installation did not complete."
    );
  if (run.comparison === "untested")
    return "No passing test evidence was collected.";
  if (run.comparison === "regression")
    return "Tests that passed on the baseline failed with these package versions.";
  return run.comparison === "passed"
    ? "All collected tests passed with these versions."
    : "Inspect the recorded test output.";
}
