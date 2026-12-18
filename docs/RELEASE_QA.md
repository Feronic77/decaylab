# Release QA · 14 December 2026

The local desktop build passed the automated release checks. The tested source ends at commit `704f122`. A human screen-reader walkthrough, physical mobile devices and public deployment remain unverified.

## Hosted verification on 18 December 2026

The [first hosted check](https://github.com/Feronic77/decaylab/actions/runs/50340570074) passed on Ubuntu at public commit `956db9d`. It exercised the locked builds, Python suite, Chrome workflow and Compose configuration. Earlier commit references in these notes refer to development history retained outside the public snapshot.

## Clean installation

Exported tracked files with `git archive` to a new directory without .venv, node_modules, dist, database or trial history. Used the existing Python 3.12, uv, Node and pnpm installations and their package caches. Ran the locked setup in [README](../README.md), frontend peer checks, pytest, Ruff lint and formatting, mypy, ESLint, Prettier, TypeScript, Vite, the Chrome workflow and Compose configuration validation. The final suite has 140 passing Python cases. Two existing Lucide directive warnings remain during bundling.

## Browser matrix

| Browser on Windows | Workflow | axe-core checks | Print |
|---|---|---|---|
| Chrome 158.0.8127.109 | Passed | 26 passed | Print layout and PDF |
| Edge 159.0.4402.55 | Passed | 26 passed | Print layout and PDF |
| Playwright Firefox 162.0 | Passed | 26 passed | Print layout |
| Playwright WebKit 27.2 | Passed | 26 passed | Print layout |

The same 26 states ran in each browser. They include keyboard navigation, mobile reflow, import forms, exports, stored analyses, trial reports and error recovery. WebKit exposed failures in first-Tab navigation, focus restoration after modal dismissal and focus after saving. All three were fixed and retested. WebKit coverage does not establish Safari device compatibility. See [testing](TESTING.md) for the manual accessibility checks.

To repeat in PowerShell with installed Chrome and Edge, first build the UI. These commands install the additional Playwright engines locally. GitHub and PyPI responses in the browser walkthrough are controlled fixtures.

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH = "$PWD\.local\browsers"
uv run playwright install firefox webkit
foreach ($browser in 'chrome', 'msedge', 'firefox', 'webkit') {
  $env:BROWSER_CHANNEL = $browser
  uv run python scripts/browser_check.py
  if ($LASTEXITCODE) { throw "Failed browser check for $browser" }
}
```

## Local performance

Run `uv run python -m scripts.benchmark_api` from the repository root. This measures in-process FastAPI TestClient latency using temporary files, a temporary database and no remote calls. Each endpoint has one warm-up and 30 timed requests. The mixed run cycles through all six endpoints for 120 requests with four workers. Times include the test client and exclude browser rendering, network transit and Docker execution. The 95th percentile uses nearest rank.

| Workload | Before median / p95 (ms) | After median / p95 (ms) |
|---|---:|---:|
| Weather CLI preview | 3.03 / 3.39 | 3.04 / 3.47 |
| 200 synthetic declarations | 7.42 / 8.01 | 8.72 / 9.59 |
| Offline Python comparison | 4.41 / 5.72 | 4.71 / 5.40 |
| SQLite save | 8.00 / 11.06 | 8.52 / 10.33 |
| Newest 50 analyses | 2.88 / 3.85 | 2.66 / 3.03 |
| Newest 50 of 250 trial files | 71.12 / 75.11 | 3.23 / 4.87 |
| Mixed, four workers | 10.36 / 303.86 | 17.79 / 49.93 |

Repeated trial reads benefited from caching validated summaries. The mixed p95 fell while its median rose. The after run also includes request handling changes. These are individual runs on one laptop, and the mixed results can vary with scheduling. No throughput guarantee follows from them. Cold starts still read each report. Very large directories can exceed the 1,024-entry cache.

## Boundary and recovery checks

- Reviewed the local parser, fixed outbound destinations, data handling and separate CLI execution path against [SECURITY.md](SECURITY.md). Tested request limits, redaction of rejected values, invalid hosts, missing IDs, database failures and simultaneous saves. All twelve concurrent saves were readable after reopening the app.
- Verified the running Compose service binds to loopback, uses UID 10001, has a read-only root, drops all capabilities, sets no-new-privileges and mounts /runs read-only and /data writable. No Docker socket is mounted.
- Live polling exposed a transient Windows sharing error during atomic publication. The failed attempt remains in local history. Added bounded retry tests for recovery and persistent denial. Repeated the controlled nine-case matrices with 67 polling cycles on Python 3.12 and 81 on 3.13. Both reached completion with expected outcomes, identical API and disk evidence, successful timeout probes and no leftover trial containers.

This review covers the local, single-user configuration. It does not certify arbitrary code execution, public hosting or accessibility compliance.
