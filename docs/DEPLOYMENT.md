# Local deployment and rollback

DecayLab is a single-user loopback application. It has no login or tenant isolation. Keep the API and its history on the local machine. The steps here prepare a local demonstration only.

## Start Compose

Use Node 24, pnpm 11.25 and a Docker engine running Linux containers. For the optional Chrome rehearsal, install Python 3.12 and uv as described in [setup](SETUP.md). Start at the repository root in PowerShell.

```powershell
pnpm.cmd --dir frontend install --frozen-lockfile
pnpm.cmd --dir frontend build
docker compose config --quiet
docker compose up -d --build
docker compose ps
Invoke-RestMethod http://127.0.0.1:8040/api/samples
```

Expect weather-cli and markdown-viewer. Open [the app](http://127.0.0.1:8040) and [API docs](http://127.0.0.1:8040/docs). Run `uv run python scripts/rehearse_demo.py` for the offline demo check. The Dockerfile copies the existing frontend build. Repeat the frontend build after UI edits. A standalone Uvicorn server on port 8000 is an [alternative](../README.md#start-locally).

## Storage and recovery

| State | Location | Recovery |
|---|---|---|
| Saved sample analyses | Compose volume mounted at `/data` | Preserve the volume across rebuilds. |
| Standalone server history | `.local/history.sqlite3` by default | Back up the database while the server is stopped. |
| Controlled runs | Host `.local/trial-runs` mounted at `/runs` read-only | Keep this directory outside version control. Allow active trials to finish before backup. |
| Demo and backtests | Reviewed files shipped with the app | Restore from the same reviewed source revision. |

Stop the web service with `docker compose stop`. To take a local backup after the first saved analysis, create a new private folder under `.local` and use `docker compose cp explorer:/data/history.sqlite3 PATH_TO_BACKUP`. Restart with `docker compose start`. Keep backups out of the public repository. Avoid volume removal during troubleshooting.

For a rollback, stop the service, preserve both histories and rebuild a previously verified revision with its own lockfiles and frontend assets. Use the same Compose project name to retain the volume. Confirm the database schema is compatible before starting an older build. The current migration handles schema 1. Reopen a known analysis and repeat the samples check. See [database design](DATABASE_DESIGN.md).

## Troubleshooting

- If the app fails to start, inspect `docker compose logs --tail 60 explorer`. Check port 8040 and verify `frontend/dist/index.html` exists before rebuilding.
- If a run is missing, refresh **Run history** and verify the host CLI and Compose share the same checkout. A fresh install still has the recorded demo.
- If GitHub or PyPI is unavailable, use the bundled samples and recorded experiments. The offline demo does not depend on live metadata.

## Publication boundary

The [Actions definition](../.github/workflows/checks.yml) runs verification on pushes and pull requests. It has read-only repository permissions and no deployment job. Hosted CI has not run. Review the release notes, intended visibility, licensing, screenshots and tracked files before any publication. A public service would require a separate security and hosting design.
