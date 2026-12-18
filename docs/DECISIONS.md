# Decisions · 2026-12-15

- Use the reviewed recording and archived checkpoints for the main demo so a fresh checkout can reproduce it without live GitHub, PyPI or earlier trial history. Keep live Docker search optional. Package the local candidate from tracked files only. Publishing and public hosting remain separate decisions.

- Cache up to 1,024 validated trial summaries per process using the resolved directory, run ID, file identity, timestamps and size. Scan the current directory on every list request to reflect removal and replacement. Always read full evidence directly for export. The CLI retries a denied atomic replacement six times with up to 630 ms total scheduled delay, then propagates persistent failures.

- Use native buttons with pressed states for graph packages. Keep ordinary Tab navigation and add arrow shortcuts. Return focus to the selected package after inspecting its details. Keep axe-core in development dependencies and run it inside the existing Playwright workflow so the deployed app loads no scanner.

- Run controlled compatibility trials via a separate host CLI. Package a reviewed recording in the frontend so the app needs no Docker socket, commands or user-supplied trial paths. Keep expected outcomes in the verifier and derive observed outcomes from actual process exits and JUnit results.

- Evaluate controlled samples from the recorded snapshot for repository comparisons. Reading live package releases would change the dependency set. Keep project-level exclusions and missing bounds separate from package counts. Historical comparisons use the saved payload.

- Use the [Simple repository JSON API](https://packaging.python.org/en/latest/specifications/simple-repository-api/) for per-file Python requirements and withdrawal flags. Keep one example file per distinct requirement per release. Cache 16 normalized package indexes for up to ten minutes of reuse per process. Recompute target checks on every request. Expose checks on public sources only. Never merge the live result into recorded pip evidence.

- Resolve the default branch through [GitHub's commit list](https://docs.github.com/en/rest/commits/commits#list-commits), then use that SHA as ref for both [content reads](https://docs.github.com/en/rest/repos/contents#get-repository-content). This avoids mixing two revisions when a branch changes. Retain up to 16 successful parsed snapshots per process, keyed by repository and SHA. Entries expire after ten minutes and are evicted on later requests. Recheck the head before serving any cached result. Keep files separate and include provenance in exports.

- Keep local declarations separate from pip evidence. Group normalized names and retain every conditional declaration. Display unknown transitive state explicitly. Use a raw text body to enforce a streaming limit before parsing and avoid multipart storage. Persist only on explicit browser export.

- Start with two static sample manifests and stored wheel metadata. Offline graph replay makes evidence inspectable. A dry run does not establish application behavior.
- Use SQLite and numbered SQL migrations for single-user local history. Revisit SQLAlchemy, Alembic and PostgreSQL for multiple writers. Keep brokers and workers out of the read path.
- Use uv and pnpm lockfiles. TypeScript 6.0.3 satisfies the lint parser peer range that excluded 7. Use httpx2 for the installed Starlette TestClient.
- Render small graphs with HTML buttons and SVG connectors. At phone widths show an indented shortest-path tree to preserve label size. A future general graph needs additional handling for shared nodes and cycles.

- Keep execution and cancellation on the trusted host CLI. Publish one atomic report per run so Compose can read progress without Docker access or a shared writable database. Keep the reviewed recording as the default demo.
- Limit upgrade trials to reviewed pairs. Ranking counts direct pin changes from the reproduced failure and retains ties. Each repair links to the actual test run.

- Use exact Git committer timestamps for the two controlled backtests. The predictor sees only the selected metadata snapshot. Compare against later runs separately and expose both scoring denominators. See [BACKTEST.md](BACKTEST.md).
- Keep reviewed screenshots, diagram exports, the case study and reproducible evidence in source control. Keep local recordings, raw reports and distribution archives under `.local`. Preserve original Git objects for historical checkpoint reconstruction.
- Time the portfolio demo from speech samples on a 25 fps grid. Static browser recording dropped idle time during review. Capturing each selected view separately keeps narration, evidence and captions synchronized. Share the temporary server with browser QA to keep personal history out of captures.
