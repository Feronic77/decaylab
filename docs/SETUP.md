# Local development

Use the [README](../README.md) commands from the repository root. Tested with uv 0.13.10, Python 3.12, Node 24.24 and pnpm 11.25. On POSIX systems replace pnpm.cmd with pnpm. The offline walkthrough needs no API keys or external database. Use a separate terminal for HTTP examples.

The default database is .local/history.sqlite3. Set `$env:DECAYLAB_DB = '.local/alternate.sqlite3'` before startup to change it. The example file documents the variable. The server reads the process environment directly.

For live development, run the API on 8000 with --reload and in another terminal run `pnpm.cmd --dir frontend dev`. Vite proxies /api. Use port 8000 for [API docs](http://127.0.0.1:8000/docs). Rebuild before starting the single-process app or Docker. If / returns 404, check frontend/dist/index.html and restart the server after building.

## Container

Compose packages the already built UI with a locked Python environment. It binds only to loopback on 8040 and stores SQLite in the history volume. Run `docker compose logs explorer` to diagnose startup and `docker compose stop` to stop it. Rebuild after source changes. The container still displays the saved Windows resolution.

## Refresh reviewed evidence only

The demo needs no refresh. To deliberately replace the reports, review both manifests first. Use a separate CPython interpreter with pip. The current reports used Windows CPython 3.12.10, pip 25.0.1 and public PyPI. From the root run

```powershell
New-Item -ItemType Directory -Force .local
python -m pip --isolated install --dry-run --ignore-installed --only-binary=:all: --report .local/weather-cli.json -r samples/weather-cli/requirements.txt
python -m pip --isolated install --dry-run --ignore-installed --only-binary=:all: --report .local/markdown-viewer.json rich==14.1.0
uv run python scripts/snapshot.py
uv run pytest
```

The rich pin must mirror project.dependencies. Check both pip commands succeeded before trimming. The script records report modification time in UTC, environment, normalized manifest digest, package metadata and wheel hashes. Review changes before accepting them. Current index contents and platform markers can change results. Use committed reports for exact offline analysis replay.
