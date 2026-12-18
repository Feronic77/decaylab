# Verification

For a presentation rehearsal, start [Compose](DEPLOYMENT.md) and run `uv run python scripts/rehearse_demo.py`. The [demo guide](DEMO.md) lists the verified interactions and screenshot locations. The separate QA workflow below uses a disposable database.

See [release QA](RELEASE_QA.md) for the four-browser commands, benchmark method, clean installation and outstanding coverage.

[Run the checks](#run-the-checks) · [Feature coverage](#feature-coverage)

## Interface checks

Install the locked frontend dependencies and build the UI before running `uv run python scripts/browser_check.py`. The script injects the local axe-core dev dependency into disposable Chrome pages. It fails on reported violations and prints the number of audited states. The checks cover the explorer, imports, runtime dialog, reports, trial history, backtesting, empty screens and recovery from invalid inputs. The GitHub and PyPI responses used here are controlled fixtures.

Keyboard assertions cover the skip link, normalized search, returning from details, graph focus at 220% zoom, mobile tree selection, report-to-graph navigation, dialog dismissal, trial evidence, saved metadata and error recovery. Check the [keyboard guide](../README.md#navigate-with-the-keyboard) when changing focus order. For manual QA, verify the active package, loading announcements, backtest headers and recovery controls with a screen reader. Automated scans cannot validate spoken output or establish accessibility conformance.

## Feature coverage

See [controlled trials](TRIALS.md) for the separate Docker integration check. The normal suite verifies the reviewed source digest, case coverage, recorded outcomes, baseline handling, invalid inputs and cleanup on inspection failure. Browser checks cover all nine rows, logs, export fidelity and mobile navigation. Hosted CI does not run fixture containers.

Repository comparisons cover cycles, conflicting incoming constraints, newly active missing packages, inactive branches, independent project exclusions and immutable history. Chrome checks the filtered table, graph shortcut, mobile layout, saved export, stale error and retry.

Runtime tests use controlled PyPI responses to check semantic ordering, version intersections, Python-only markers, other environment conditions, contradictory files, withdrawn and prerelease files, legacy eggs, missing bounds, cache expiry and transport failures. The offline browser walkthrough checks explicit submission, sample export, stale-result clearing, mobile GitHub checks, error handling and absence of lookup controls on local files. For an online smoke test use the README Requests example, then import pallets/flask and check Click on Python 3.9.0. Compare package evidence with the project requirement. Live results may change.

GitHub unit tests use a mock transport for URL rejection, pinned reads, changing commits, caching, malformed responses, timeouts, limits and partial results. The offline browser test stubs a two-file response using the real local parser and checks file switching, export and an invalid URL. To repeat the live check, use the README example twice against Compose. Compare the commit link, exported source.commit and digest with the API and check the cached label if the branch has not changed. Live package counts may vary.

Local import coverage includes oversized streams, invalid bytes, nesting, repeated conditional declarations, normalization, unsupported references and database isolation. Browser checks import both formats, switch through History, filter and export, then recover from invalid inputs. Inspect .local/import.png and .local/import-mobile.png.

## Run the checks

Follow [locked setup](../README.md#start-locally) first. From the root run

```powershell
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run mypy backend
pnpm.cmd --dir frontend peers check
pnpm.cmd --dir frontend lint
pnpm.cmd --dir frontend exec prettier --check src
pnpm.cmd --dir frontend build
uv run python scripts/browser_check.py
docker compose config --quiet
```

The Python suite covers static manifests, marker activation, version conflicts, cycles, invalid inputs, stale snapshots, API validation and SQLite persistence. Fixtures simulate invalid data only in tests.

The Playwright script requires installed Chrome. It runs the built UI against a temporary local server with a fresh database. It checks navigation, phone tree selection, pan, zoom buttons, search, package selection, manifest display, export contents, two saves, reopening after reload, empty history, console errors and recovery from an injected HTTP 409. Screenshots go to .local. Review them after changes. Width checks cover 320, 390, 768, 1100 and 1440 pixels. These checks exercise DecayLab itself. The sample projects have no executable test suites.

For Docker smoke testing, start Compose, save a sample, restart the service and verify its ID via /api/analyses. Check `docker compose exec explorer id` for UID 10001. The [first hosted check](https://github.com/Feronic77/decaylab/actions/runs/50340570074) validated Compose configuration. Run the persistence check locally.

For controlled trials follow [TRIALS.md](TRIALS.md). Run both matrices, compare Core 3.0, then search with budgets 2 and 3. Cancel a separate search after baseline and check completed rows survive. Check for leftovers with `docker ps -a --filter name=decaylab-trial`. The automated browser check uses temporary trial history. Run `uv run python -m scripts.benchmark_search` separately from the Docker trials.

Run `uv run pytest tests/test_backtest.py` to exercise the historical boundary. Browser checks switch both checkpoint and runtime, repeat selections, compare downloaded evidence to the API, exercise the print layout and capture the 320 px report. See [BACKTEST.md](BACKTEST.md) for archive reproduction.
