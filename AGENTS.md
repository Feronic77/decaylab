# DecayLab working agreement

Build an explainable Python dependency and compatibility lab. Read docs/PROJECT_STATUS.md and docs/TASKS.md first. Verify status against code, git diff and tests.

Keep a modular FastAPI monolith, packaging + NetworkX analysis, SQLite migrations and a React/TypeScript UI. Keep parsing independent of HTTP and persistence. Use typed functions, small changes and explicit errors. Lock uv and pnpm dependencies. See docs/SETUP.md for startup.

Run uv run pytest, uv run ruff check ., uv run ruff format --check . and uv run mypy backend. In frontend run pnpm lint and pnpm build. Verify real browser behavior on desktop and mobile after UI changes. Update status, tasks, decisions and relevant contracts after each milestone. Review staged changes and commit locally in logical units.

Keep untrusted inputs static and read-only. Never run imported projects or install their packages. Only reviewed fixtures may enter an explicitly isolated runner. Never infer test success from resolution, installation or missing tests. Separate observed, derived, hypothetical, verified and unknown evidence. Never commit secrets, publish, push, deploy, spend money or upload private data without explicit authorization.

For controlled trials read docs/TRIALS.md. The local CLI is uv run python scripts/run_trials.py. Review changed lab inputs before changing the digest. Never expose the Docker runner to web requests. Keep frontend/src/label-trials.json as reviewed evidence from a real run.
