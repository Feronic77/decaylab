# DecayLab

[![Checks](https://github.com/Feronic77/decaylab/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/Feronic77/decaylab/actions/workflows/checks.yml)

**Investigate Python upgrades from dependency graph to failing test.** DecayLab is a local web app for tracing dependencies, checking Python version constraints and comparing proposed repairs against controlled test runs.

[Case study (PDF)](output/pdf/DecayLab-case-study.pdf) · [Quick start](#start-locally) · [Demo and screenshots](docs/DEMO.md) · [Architecture](docs/ARCHITECTURE.md) · [API](docs/API_SPECIFICATION.md) · [Release notes](docs/RELEASE_NOTES.md)

![DecayLab dependency explorer with requests selected and its dependencies highlighted in the weather-cli graph](docs/explorer.png)

## Try the regression in one minute

After [starting the app](#start-locally), open **Trials**. The recorded experiment works offline without Docker.

1. **Reproduce the problem.** Compare **Baseline** with **Core upgrade**. Both packages installed. Core 2.0 returned `{"text": "DECAYLAB"}` where the label formatter expected `"DECAYLAB"`. Expand the pytest log to see both failures.
2. **Compare repairs.** Select **Core patch** and **Adapter upgrade**. Core 2.1 restores the string. Adapter 2.0 reads the dictionary. Each repair passes both tests with one changed pin.
3. **Check the evidence.** Select **No test suite**. Zero tests leaves the result untested. Open **Historical backtest**, select `c3da9e3` and Python 3.13. Find the missed regression at Core 2.0 / Adapter 1.0.

![Recorded Docker trial comparing the baseline, regression, repairs and empty suite](docs/comparison.png)

The [test contract](lab/fixtures/contract.py), [synthetic packages](lab/build_wheels.py) and [recorded results](frontend/src/label-trials.json) are included. Only reviewed fixtures can run in Docker. Imported projects stay read-only and are never executed.

## Start locally

Download the [source ZIP](https://github.com/Feronic77/decaylab/archive/refs/heads/main.zip) and extract it, or clone the repository.

```sh
git clone https://github.com/Feronic77/decaylab.git
cd decaylab
```

Install Python 3.12, uv, Node.js 24 and pnpm 11.25. Run these commands from the folder containing `pyproject.toml` in PowerShell. On macOS or Linux, substitute `pnpm` for `pnpm.cmd`.

```powershell
uv sync --locked
pnpm.cmd --dir frontend install --frozen-lockfile
pnpm.cmd --dir frontend build
uv run uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open [DecayLab](http://127.0.0.1:8000). Select **Trials → Core upgrade** and expand the pytest log. The bundled recording works offline after setup. To run the web app in Docker instead, build the frontend and follow the [local deployment guide](docs/DEPLOYMENT.md).

## Choose the evidence you need

| Question | Where to start | What the result means |
|---|---|---|
| Why is a package here? | **Explorer** → weather-cli → idna | A shortest path through the recorded pip plan |
| Can I change Python? | **Runtime report** → `3.9.0` → **Compare** | Constraints and active markers with package versions and platform held fixed |
| What does my project declare? | **Import file** → [pyproject.toml](pyproject.toml) | Direct requirements, extras, markers and a file digest |
| What does a public project declare? | **GitHub** → `https://github.com/pallets/flask` | Root manifests pinned to a default-branch commit |
| Does a published release allow this Python? | Select requests → **Check Python** → **Check PyPI** | File metadata for the selected public package, subject to index availability |
| What actually passed? | **Trials** → **Run history** | Recorded install exits, test counts, logs and runtime details |
| Where did the estimate miss? | **Trials** → **Historical backtest** | A comparison of archived requirements with later controlled outcomes |

[View the Python comparison](docs/repository-report.png) · [See the mobile package details](docs/mobile-details.png) · [Browse the screenshot gallery](docs/DEMO.md)

**Try the second sample.** Select markdown-viewer, choose **Analyze**, search for `mdurl` and follow the path through rich and markdown-it-py. Open **History** to retrieve the saved snapshot. The sample graphs come from Windows pip dry runs. Their application behavior remains untested.

**Bring a manifest.** Use a UTF-8 `requirements.txt` with one named requirement per line or a static `project.dependencies` array in `pyproject.toml`. The limits are 64 KiB, 200 declarations and 512 characters per declaration. Local imports stay in memory and have no online lookup. GitHub and PyPI checks require network access. Review [data handling](docs/SECURITY.md) and [format limits](docs/KNOWN_ISSUES.md) before importing.

## Reproduce the repairs

With a Linux Docker engine running, use a second terminal. Image preparation may download dependencies. Each test container runs offline.

```powershell
uv run python scripts/run_trials.py --python 3.13 --budget 3
```

Refresh **Trials → Run history** and select the new search. Two preliminary trials establish the baseline and reproduce the failure. The budget covers three additional candidates. The report keeps all passing ties with the fewest changed pins among those tested. [Inspect a search](docs/search.png) or read the [runner guide](docs/TRIALS.md).

The [historical backtest](docs/BACKTEST.md) uses two same-day Git checkpoints with the same package catalog. Each runtime matched nine of nine installation outcomes and seven of eight scorable application outcomes. One empty test suite was excluded. These numbers describe the fixture only.

## Navigate with the keyboard

Press Tab to reach **Skip to content**. In **Find package**, Enter opens the first match and Escape clears the search. On graph nodes, use arrow keys to step through packages or Home and End to jump. Enter opens details or the project manifest. Escape returns from details or trial evidence to the selected item.

## Architecture and technology stack

The web app handles inspection and reporting. A separate command-line tool owns Docker execution. The browser can read a completed or partial report, and has no way to start a container.

```mermaid
flowchart LR
    UI[React and TypeScript] -->|HTTP on loopback| API[FastAPI]
    API --> Graph[packaging and NetworkX]
    API --> DB[(SQLite history)]
    API -->|Opt-in lookup| Public[GitHub and PyPI]
    CLI[Host CLI] --> Docker[Reviewed Docker trials]
    Docker -->|Results| CLI
    CLI -->|Atomic write| Files[JSON reports]
    API -->|Read only| Files
```

| Layer | Tools | Engineering detail |
|---|---|---|
| Interface | React 19, TypeScript, Vite | Keyboard-accessible graph controls and a mobile path tree |
| Analysis | Python 3.12, FastAPI, packaging, NetworkX | Parse declarations, evaluate markers and find shortest paths |
| Storage | SQLite, JSON | Save immutable sample analyses separately from experiment logs |
| Validation | Docker, pytest, Playwright, axe-core | Compare controlled runs and exercise browser workflows |

Explore the [component and sequence diagrams](docs/ARCHITECTURE.md), [algorithms](docs/ALGORITHMS.md) and [security boundaries](docs/SECURITY.md).

## Try the API

With the app running, compare the recorded weather-cli packages against Python 3.9.0 in a second PowerShell window.

```powershell
$report = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/runtime/report -ContentType application/json -Body '{"sample":"weather-cli","target":"3.9.0"}'
$report.verdict
$report.counts.blocked
$report.tests
```

Expect `blocked`, `3` and `untested`. Three package constraints exclude the requested runtime. This check uses the existing versions and platform without installing anything. Open [interactive API docs](http://127.0.0.1:8000/docs) or follow the [HTTP examples](docs/API_SPECIFICATION.md).

## Testing

```powershell
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run mypy backend
pnpm.cmd --dir frontend lint
pnpm.cmd --dir frontend build
uv run python scripts/browser_check.py
```

The browser workflow requires Chrome. See [testing instructions](docs/TESTING.md) and [setup troubleshooting](docs/SETUP.md). [Local QA](docs/RELEASE_QA.md) covered 140 Python tests and 26 automated accessibility checks in each of four browser channels. The [GitHub Actions workflow](.github/workflows/checks.yml) runs on pushes and pull requests. See [hosted results](https://github.com/Feronic77/decaylab/actions/workflows/checks.yml).

## Scope and next steps

- **Imports** reveal direct declarations. Graphs, saved analyses and whole-project runtime reports use the two bundled pip snapshots.
- **Metadata** can rule out a Python version. Compatible metadata alone cannot prove an application works.
- **Experiments** cover a synthetic label formatter on two Linux runtimes. The backtest scores describe those fixtures only.
- **Deployment** is local and unauthenticated. Keep the service on loopback.

Next priorities include manual accessibility and device checks, broader independent experiments and support for more dependency snapshots. See the [roadmap](docs/DEVELOPMENT_ROADMAP.md), [known limitations](docs/KNOWN_ISSUES.md) and [contribution guide](CONTRIBUTING.md).

## License

A project license has not been selected. Review licensing before distributing the project.
