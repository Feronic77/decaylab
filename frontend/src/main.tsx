import { useEffect, useState, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  Network,
  History,
  Box,
  FileCode2,
  List,
  Search,
  Download,
  ScanLine,
  ArrowRight,
  ChevronRight,
  FlaskConical,
  FolderGit2,
  ChevronDown,
  Info,
  BookOpen,
  Clock3,
  FileUp,
  GitBranch,
  GitCompare,
} from "lucide-react";
import {
  api,
  packageQuery,
  type Analysis,
  type RecordInfo,
  type Package,
} from "./api";
import { Graph } from "./Graph";
import { RepositoryReport } from "./RepositoryReport";
import "./style.css";
import { GitHubImport } from "./GitHubImport";
import { LocalImport } from "./LocalImport";
import { RuntimeCheck } from "./RuntimeCheck";
import { Trials } from "./Trials";

function Details({
  data,
  node,
  choose,
  back,
}: {
  data: Analysis;
  node: Package;
  choose: (id: string) => void;
  back: () => void;
}) {
  const children = data.edges.filter((e) => e.source === node.id);
  return (
    <aside
      aria-label="Package details"
      onKeyDown={(e) => {
        if (e.key === "Escape" && !(e.target as Element).closest("dialog"))
          back();
      }}
    >
      <h2 id="package-details" tabIndex={-1}>
        Package details<span className="srOnly"> for {node.id}</span>
        <button className="backPackage" onClick={back}>
          Back to packages
        </button>
      </h2>
      <section>
        <div className="row">
          <span className={"tile " + (node.direct ? "direct" : "transitive")}>
            <Box />
          </span>
          <strong>{node.id}</strong>
        </div>
        <p>{node.summary}</p>
        <dl>
          <dt>Dependency</dt>
          <dd className={node.direct ? "direct" : "transitive"}>
            {node.direct ? "Direct" : "Transitive"}
          </dd>
          <dt>Resolved version</dt>
          <dd>{node.version}</dd>
          <dt>Requires Python</dt>
          <dd>{node.requires_python ?? "Unknown"}</dd>
        </dl>
        <RuntimeCheck
          key={node.id}
          name={node.id}
          projectPython={data.requires_python}
          requirements={data.edges
            .filter((e) => e.target === node.id)
            .map((e) => e.requirement)}
          origin={{
            sample: data.sample,
            resolved: node.version,
            captured: data.provenance.captured,
          }}
        />
      </section>
      <section>
        <h3>Dependency path</h3>
        <div className="path">
          {node.path.map((part, i) => (
            <span key={part}>
              {i > 0 && <ChevronRight />}
              {part}
            </span>
          ))}
        </div>
        {data.edges
          .filter((e) => e.target === node.id)
          .map((e) => (
            <p key={e.source} className="requirement">
              {e.source} requires <code>{e.requirement}</code>
              {!e.matches && <b> · Version conflict</b>}
            </p>
          ))}
      </section>
      <section>
        <h3>
          Depends on <span className="count">{children.length}</span>
        </h3>
        {children.length ? (
          children.map((e) => (
            <button
              className="child"
              key={e.target}
              onClick={() => choose(e.target)}
            >
              <Box />
              {e.target}
              <ChevronRight />
            </button>
          ))
        ) : (
          <p>No active dependencies in this snapshot.</p>
        )}
      </section>
    </aside>
  );
}

function Workspace({ data }: { data: Analysis }) {
  const workspace = useRef<HTMLDivElement>(null);
  function focusSelected() {
    const selected = workspace.current?.querySelectorAll<HTMLButtonElement>(
      ".stage button[aria-pressed=true], .entry[aria-pressed=true]",
    );
    Array.from(selected ?? [])
      .find((b) => b.getClientRects().length)
      ?.focus();
  }
  function inspect(value: string) {
    choose(value);
    requestAnimationFrame(() =>
      document.getElementById("package-details")?.focus(),
    );
  }
  const [showReport, setShowReport] = useState(false);
  const [id, setId] = useState(data.nodes[0].id);
  const [view, setView] = useState("Graph");
  const [query, search] = useState("");
  const selected = data.nodes.find((n) => n.id === id)!;
  const normalized = packageQuery(query);
  const matches = data.nodes.filter((n) => n.id.includes(normalized));
  const direct = data.nodes.filter((n) => n.direct).length;
  const env = data.provenance.environment;
  function choose(value: string) {
    setId(value);
    search("");
  }
  return (
    <>
      <div
        className="meta"
        tabIndex={-1}
        role="group"
        aria-label={data.sample + " analysis"}
      >
        <FileCode2 />
        {data.manifest}
        <i />
        Python {env.python_full_version} · {env.platform_system}
        <i />
        {data.nodes.length} packages{" "}
        <button
          className="reportToggle"
          aria-pressed={showReport}
          onClick={() => setShowReport(!showReport)}
        >
          <GitCompare />
          {showReport ? "Back to explorer" : "Runtime report"}
        </button>
        {data.created && (
          <>
            <i />
            Saved {new Date(data.created).toLocaleString()}
          </>
        )}
      </div>
      <div hidden={!showReport}>
        <RepositoryReport
          data={data}
          inspect={(key) => {
            choose(key);
            setView("Graph");
            setShowReport(false);
            requestAnimationFrame(focusSelected);
          }}
        />
      </div>
      <div hidden={showReport}>
        <div className="grid" ref={workspace}>
          <article>
            <div className="bar">
              <div
                className="row tabs"
                role="group"
                aria-label="Dependency views"
              >
                {[
                  ["Graph", Network],
                  ["Packages", List],
                  ["Manifest", FileCode2],
                ].map(([label, Icon]) => (
                  <button
                    key={String(label)}
                    aria-pressed={view === label}
                    onClick={() => setView(String(label))}
                  >
                    <Icon />
                    {String(label)}
                  </button>
                ))}
              </div>
              {view !== "Manifest" && (
                <label>
                  <Search />
                  <input
                    type="search"
                    aria-label="Find package"
                    placeholder="Find package"
                    value={query}
                    onChange={(e) => {
                      search(e.target.value);
                      const q = packageQuery(e.target.value);
                      const found = data.nodes.find((n) => n.id.includes(q));
                      if (found && q) setId(found.id);
                    }}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && matches.length)
                        inspect(matches[0].id);
                      if (e.key === "Escape") search("");
                    }}
                  />
                </label>
              )}
            </div>
            {view !== "Manifest" && (
              <div
                aria-live="polite"
                className={normalized ? "searchFeedback" : "srOnly"}
              >
                {normalized &&
                  (matches.length ? (
                    <>
                      {matches.length}{" "}
                      {matches.length === 1 ? "match" : "matches"} · Enter opens{" "}
                      {matches[0].id}
                    </>
                  ) : (
                    "No matching package"
                  ))}
              </div>
            )}
            {view === "Graph" ? (
              <Graph
                data={data}
                query={normalized}
                selected={selected}
                choose={inspect}
                manifest={() => {
                  setView("Manifest");
                  requestAnimationFrame(() =>
                    workspace.current
                      ?.querySelector<HTMLButtonElement>(
                        ".tabs [aria-pressed=true]",
                      )
                      ?.focus(),
                  );
                }}
              />
            ) : view === "Packages" ? (
              <div className="list">
                {matches.map((n) => (
                  <button
                    className="entry"
                    key={n.id}
                    aria-pressed={id === n.id}
                    onClick={() => inspect(n.id)}
                  >
                    <Box />
                    {n.id}
                    <small>{n.version}</small>
                    <span>{n.direct ? "Direct" : "Transitive"}</span>
                  </button>
                ))}
              </div>
            ) : (
              <div className="list">
                <h2>{data.manifest}</h2>
                <pre tabIndex={0}>{data.content}</pre>
                <p>
                  Requires Python · {data.requires_python ?? "Not declared"}
                </p>
              </div>
            )}
            <footer>
              <span className="project">Project</span>
              <span className="direct">Direct ({direct})</span>
              <span className="transitive">
                Transitive ({data.nodes.length - direct})
              </span>
              <a
                download={data.sample + ".json"}
                href={
                  "data:application/json;charset=utf-8," +
                  encodeURIComponent(JSON.stringify(data, null, 2))
                }
              >
                <Download />
                Export JSON
              </a>
            </footer>
          </article>
          <Details
            data={data}
            node={selected}
            choose={inspect}
            back={() => {
              if (view === "Manifest") setView("Packages");
              search("");
              requestAnimationFrame(focusSelected);
            }}
          />
        </div>
      </div>
      <div className="note">
        <Info />{" "}
        <span>
          Saved pip {data.provenance.pip} dry run ·{" "}
          {new Date(data.provenance.captured).toISOString().slice(0, 10)} · No
          packages installed or tests run.
        </span>
      </div>
    </>
  );
}

function App() {
  const [trials, setTrials] = useState(false);
  const [source, setSource] = useState<"local" | "github" | null>(null);
  const [data, setData] = useState<Analysis>();
  const [samples, setSamples] = useState<Record<string, string>>({});
  const [history, setHistory] = useState<RecordInfo[] | null>(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const reload = useRef<HTMLButtonElement>(null);
  const focusAnalysis = useRef(false);
  useEffect(() => {
    if (focusAnalysis.current) {
      focusAnalysis.current = false;
      document.querySelector<HTMLElement>(".meta")?.focus();
    }
  }, [data]);
  useEffect(() => {
    if (error) reload.current?.focus();
  }, [error]);
  const page = trials
    ? "Trials"
    : history
      ? "Analysis history"
      : source === "local"
        ? "Local manifest"
        : source === "github"
          ? "Public GitHub repository"
          : "Dependency explorer";
  const previousPage = useRef(page);
  useEffect(() => {
    document.title = page + " · DecayLab";
    if (previousPage.current !== page) {
      previousPage.current = page;
      document.getElementById("content")?.focus();
    }
  }, [page]);
  async function load(action: string, sample?: string) {
    setBusy(true);
    setError("");
    try {
      if (action === "history") {
        setHistory(await api<RecordInfo[]>("analyses"));
        setTrials(false);
        return;
      }
      if (action === "start") {
        const options = await api<Record<string, string>>("samples");
        if (!Object.keys(options).length)
          throw Error("No sample projects available.");
        setSamples(options);
        action = "samples/" + Object.keys(options)[0];
      }
      const next = await api<Analysis>(action, sample);
      focusAnalysis.current =
        action === "analyses" || (action.startsWith("samples/") && !!data);
      setTrials(false);
      setSource(null);
      setData(next);
      setHistory(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load sample");
    } finally {
      setBusy(false);
    }
  }
  useEffect(() => {
    void load("start");
  }, []);
  return (
    <>
      <button
        className="skipLink"
        onClick={() => document.getElementById("content")?.focus()}
      >
        Skip to content
      </button>
      <header>
        <nav aria-label="Main">
          <div className="brand">
            <svg
              viewBox="0 0 32 32"
              fill="none"
              stroke="currentColor"
              strokeWidth="3"
              strokeLinejoin="round"
            >
              <path d="M16 2 29 9 16 16 3 9Z M3 15 16 22 29 15 M3 21 16 28 29 21" />
            </svg>
            DecayLab
          </div>
          <button
            disabled={busy}
            aria-pressed={!history && !trials}
            onClick={() => {
              setTrials(false);
              setHistory(null);
              setError("");
              if (!data) void load("start");
            }}
          >
            <Network />
            Explorer
          </button>
          <button
            disabled={busy}
            aria-pressed={trials}
            onClick={() => {
              setError("");
              setTrials(true);
            }}
          >
            <FlaskConical />
            Trials
          </button>
          <button
            disabled={busy}
            aria-pressed={!!history && !trials}
            onClick={() => load("history")}
          >
            <History />
            History
          </button>
          <span className="badge">
            <FlaskConical />
            {trials
              ? "Controlled trials"
              : source && !history
                ? source === "github"
                  ? "GitHub"
                  : "Local file"
                : "Demo mode"}
          </span>
          <a
            href="/docs"
            title="API documentation"
            aria-label="API documentation"
            target="_blank"
            rel="noreferrer"
          >
            <BookOpen />
          </a>
        </nav>
      </header>
      <main id="content" tabIndex={-1} aria-label={page}>
        {error && (
          <div role="alert">
            {error}{" "}
            <button ref={reload} onClick={() => load("start")}>
              Reload samples
            </button>
          </div>
        )}
        {busy && (
          <div role="status" className="loading">
            Loading analysis…
          </div>
        )}
        {trials && <Trials />}
        <div hidden={trials}>
          {source && (
            <div hidden={!!history}>
              {source === "local" ? (
                <LocalImport back={() => setSource(null)} />
              ) : (
                <GitHubImport back={() => setSource(null)} />
              )}
            </div>
          )}
          {history ? (
            <>
              <h1>Analysis history</h1>
              <article className="list">
                {history.length === 0 ? (
                  <p>
                    No saved analyses yet. Select Analyze in the explorer to
                    save one.
                  </p>
                ) : (
                  history.map((item) => (
                    <button
                      key={item.id}
                      disabled={busy}
                      className="entry"
                      onClick={() => load("analyses/" + item.id)}
                    >
                      <Clock3 />
                      {item.sample}
                      <span>{new Date(item.created).toLocaleString()}</span>
                      <ArrowRight />
                    </button>
                  ))
                )}
              </article>
            </>
          ) : (
            !source &&
            data && (
              <>
                <div className="heading">
                  <h1>Dependency explorer</h1>
                  <div className="row actions">
                    <button
                      className="importButton"
                      disabled={busy}
                      onClick={() => {
                        setError("");
                        setSource("github");
                      }}
                    >
                      <GitBranch />
                      GitHub
                    </button>
                    <button
                      className="importButton"
                      disabled={busy}
                      onClick={() => {
                        setError("");
                        setSource("local");
                      }}
                    >
                      <FileUp />
                      Import file
                    </button>
                    <div className="select">
                      <FolderGit2 />
                      <select
                        disabled={busy}
                        aria-label="Sample project"
                        value={data.sample}
                        onChange={(e) => load("samples/" + e.target.value)}
                      >
                        {Object.keys(samples).map((s) => (
                          <option key={s} value={s}>
                            {s}
                          </option>
                        ))}
                      </select>
                      <ChevronDown />
                    </div>
                    <button
                      className="primary"
                      disabled={busy}
                      title="Analyze and save to history"
                      onClick={() => load("analyses", data.sample)}
                    >
                      <ScanLine />
                      Analyze
                    </button>
                  </div>
                </div>
                <Workspace key={data.id ?? data.sample} data={data} />
              </>
            )
          )}
        </div>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
