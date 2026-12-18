import { useEffect, useState } from "react";
import { Download, Printer } from "lucide-react";
import { api } from "./api";
import "./backtest.css";

type Choice = { commit: string; cutoff: string; runtimes: string[] };
type Score = { matched: number; scored: number; excluded: number };
type Result = {
  checkpoint: { commit: string; cutoff: string };
  observation: {
    runtime: string;
    python: string;
    recorded: string;
    updated: string;
    image: string;
  };
  scores: { installation_match: Score; compatibility_match: Score };
  limitations: string;
  rows: {
    pins: string[];
    estimate: string;
    reason: string;
    outcome: string;
    compatibility_match: boolean | null;
    evidence: { tests: { counts: { passed: number; failed: number } } | null };
  }[];
};
const outcomes: Record<string, string> = {
  passed: "Passed",
  failed: "Tests failed",
  install_failed: "Install failed",
  untested: "No tests",
  unknown: "Unknown",
};
const utc = (date: string) =>
  new Date(date).toISOString().slice(0, 19).replace("T", " ") + " UTC";

function Metric({ label, score }: { label: string; score: Score }) {
  return (
    <article>
      <h2>{label}</h2>
      <strong>
        {score.matched} / {score.scored}
      </strong>
      <span>matched · {score.excluded} excluded</span>
      <div className="segments" aria-hidden>
        {Array.from({ length: score.scored + score.excluded }, (_, i) => (
          <i
            key={i}
            className={
              i < score.matched ? "hit" : i < score.scored ? "miss" : ""
            }
          />
        ))}
      </div>
    </article>
  );
}

export function Backtest() {
  const [choices, setChoices] = useState<Choice[]>([]);
  const [index, setIndex] = useState(0);
  const [runtime, setRuntime] = useState("3.12");
  const [result, setResult] = useState<Result>();
  const [error, setError] = useState(false);
  const [retry, refresh] = useState(0);
  const choice = choices[index];
  useEffect(() => {
    let active = true;
    async function load() {
      try {
        if (!choice) {
          const options = await api<Choice[]>("backtests");
          if (!options.length) throw Error();
          if (active) setChoices(options);
          return;
        }
        const data = await api<Result>(`backtests/${choice.commit}/${runtime}`);
        if (active) setResult(data);
      } catch {
        if (active) setError(true);
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, [choice, runtime, retry]);
  function reset() {
    setResult(undefined);
    setError(false);
  }
  return (
    <section className="replay">
      <div className="heading">
        <h1>Historical backtest</h1>
        {result && (
          <div className="reportTools">
            <a
              download={`backtest-${choice.commit.slice(0, 7)}-${runtime}.json`}
              href={
                "data:application/json;charset=utf-8," +
                encodeURIComponent(JSON.stringify(result, null, 2))
              }
            >
              <Download />
              Export JSON
            </a>
            <button onClick={() => window.print()}>
              <Printer />
              Print report
            </button>
          </div>
        )}
      </div>
      <p>
        Label formatter · Compare package requirements at a Git commit with
        later Docker trials.
      </p>
      {choice && (
        <div className="replayInputs">
          <label>
            Commit cutoff (UTC)
            <select
              value={index}
              onChange={(e) => {
                const next = Number(e.target.value);
                if (next === index) return;
                reset();
                setIndex(next);
                setRuntime(choices[next].runtimes[0]);
              }}
            >
              {choices.map((c, i) => (
                <option key={c.commit} value={i}>
                  {c.commit.slice(0, 7)} · {utc(c.cutoff).slice(0, 19)}
                </option>
              ))}
            </select>
          </label>
          <label>
            Python
            <select
              value={runtime}
              onChange={(e) => {
                if (e.target.value === runtime) return;
                reset();
                setRuntime(e.target.value);
              }}
            >
              {choice.runtimes.map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
          <span>
            {choice.runtimes.length === 1
              ? "Only Python 3.12 was configured at this commit."
              : "Both runtimes were available at this commit."}
          </span>
        </div>
      )}
      {error ? (
        <div role="alert">
          Backtest unavailable.{" "}
          <button
            onClick={() => {
              reset();
              refresh(retry + 1);
            }}
          >
            Retry
          </button>
        </div>
      ) : !result ? (
        <p role="status">Checking archived evidence…</p>
      ) : (
        <Report result={result} />
      )}
    </section>
  );
}

function Report({ result }: { result: Result }) {
  const { observation, checkpoint, scores, rows } = result;
  return (
    <>
      <div className="replayStats" aria-live="polite">
        <Metric label="Installation" score={scores.installation_match} />
        <Metric
          label="Application compatibility"
          score={scores.compatibility_match}
        />
        <article>
          <h2>Later observation</h2>
          <strong>Python {observation.python}</strong>
          <span>{utc(observation.recorded)}</span>
        </article>
      </div>
      <article>
        <div className="bar">
          <h2>Predictions and outcomes</h2>
          <span>Core / Adapter · exact pins</span>
        </div>
        <div role="table" aria-label="Predictions and outcomes">
          <div className="replayRow columnNames" role="row">
            <span role="columnheader">Core / Adapter</span>
            <span role="columnheader">At cutoff</span>
            <span role="columnheader">Metadata evidence</span>
            <span role="columnheader">Later trial</span>
            <span role="columnheader">Compatibility</span>
          </div>
          {rows.map((row, i) => {
            const counts = row.evidence.tests?.counts;
            const match = row.compatibility_match;
            return (
              <div
                className={"replayRow" + (match === false ? " mismatch" : "")}
                role="row"
                key={i}
              >
                <code role="rowheader">{row.pins.join(" / ")}</code>
                <span role="cell">
                  <em>Estimate </em>
                  {row.estimate}
                </span>
                <span role="cell">{row.reason}</span>
                <span role="cell">
                  <em>Observed </em>
                  {outcomes[row.outcome]}
                  {counts && counts.passed + counts.failed > 0
                    ? " (" + (counts.passed + counts.failed) + ")"
                    : ""}
                </span>
                <b
                  role="cell"
                  className={match === null ? "" : match ? "hit" : "miss"}
                >
                  {match === null ? "Excluded" : match ? "Match" : "Miss"}
                </b>
              </div>
            );
          })}
        </div>
      </article>
      <p>
        Eligible means the declared requirements allow installation. A
        compatible outcome requires installation and passing tests. A blocked
        estimate matches a failed installation.
      </p>
      <p>{result.limitations}</p>
      <footer>
        Commit {checkpoint.commit} · {utc(checkpoint.cutoff)}
        <br />
        Image {observation.image}
      </footer>
    </>
  );
}
