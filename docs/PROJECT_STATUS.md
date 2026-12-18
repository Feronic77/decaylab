# Status · 2026-12-18

Phase 10 portfolio and local release preparation are complete. See [setup](SETUP.md) for local startup. Imported projects remain static. The [public repository](https://github.com/Feronic77/decaylab) starts from the reviewed source snapshot. The [first hosted check](https://github.com/Feronic77/decaylab/actions/runs/50340570074) passed on Ubuntu.

## Public repository preparation · 18 December 2026

The README now includes a guided regression, system diagram, stack and working API example. See the [repository profile](GITHUB.md) for the proposed description, topics and publication decisions. The source archive omits Git history. Regenerating the original backtest archives requires the original commits.

## Local demo · 18 December 2026

Generated the [narrated walkthrough](DEMO.md) with visible captions and WebVTT. Chrome started playback at 1440 × 810. FFmpeg decoded both streams and all 13 scene changes matched the caption starts. Audio and video each lasted 66.92 seconds. The recording uses existing controlled evidence. All 140 tests, Ruff checks, backend and browser script type checks, frontend lint and build, and the Chrome workflow with 26 automated accessibility checks passed.

## Portfolio verification · 15 December 2026

Prepared the [case study](../output/pdf/DecayLab-case-study.pdf), [recording script](DEMO.md), [interview guide](PORTFOLIO.md), [architecture diagrams](ARCHITECTURE.md), [release notes](RELEASE_NOTES.md) and [local deployment guide](DEPLOYMENT.md). The version follows pyproject.toml. No public tag or release exists.

All 140 Python tests, Ruff, backend and rehearsal type checks, frontend lint, formatting and build passed. The offline Chrome rehearsal verified graph navigation, the label regression, both repairs, missing tests and both exports against Compose and a clean standalone build from a Git archive. Three Mermaid diagrams rendered successfully and both PDF pages were visually reviewed. See [Phase 9 QA](RELEASE_QA.md) for the browser matrix and known limits.

## Release QA · 14 December 2026

The clean source archive passed 140 pytest cases, lint, formatting, type checks, build and the Chrome walkthrough. Chrome, Edge, Playwright Firefox and WebKit each passed the workflow with 26 automated accessibility checks. Both live Docker matrices passed under polling after a Windows file-sharing fix. See [release evidence](RELEASE_QA.md) for performance data, security scope, known warnings and remaining manual checks.

## Accessibility and interaction review · 14 December 2026

Added keyboard navigation and focus recovery for the graph, package details, runtime comparisons and trial evidence. Fixed an invalid report status role, inaccessible scrollable logs, clipped navigation at 400 px and stalled repeated run selection. Verified the backtest accessibility tree at phone width. The explorer, report, trial and backtest layouts were checked at 16 widths from 320 to 1600 px.

132 pytest cases passed. The Chrome workflow passed 26 axe checks, including empty and error states. Ruff, mypy, ESLint, formatting, the frozen pnpm install, peer checks, TypeScript, Vite and Compose passed. The live Compose app passed keyboard navigation with forced colors and reduced motion emulated. Two existing Lucide warnings remain. Hosted CI and a full assistive technology walkthrough remain outstanding.

## Historical backtest · 14 December 2026

Archived two real Git checkpoints and fresh later Docker matrices on Python 3.12.16 and 3.13.18. Both matrices matched 9/9 installation outcomes and 7/8 scorable application outcomes. The remaining scenario had no tests. Both checkpoints share the fixture catalog. See [BACKTEST.md](BACKTEST.md) for the limits of this replay.

132 tests passed, including later metadata and outcome mutation, strict cutoff checks and incomplete evidence. Ruff, mypy, ESLint, Prettier, TypeScript, Vite, Chrome and Compose passed. Verified all three live JSON exports, 320 px layout and a one-page A4 print report. Two Lucide warnings remain. Hosted CI has not run.

## Trial history and repair search · 14 December 2026

Both nine-case matrices completed with timeout cleanup. Core 3.0 passed on Python 3.13.18 and failed to install on 3.12.16. Both runtimes reproduced the regression and verified two independent single-package repairs. Cancelling during the regression preserved the baseline and left no trial container. The rebuilt service reopened six local runs including the cancelled attempt.

119 pytest cases passed. Ruff, mypy, ESLint, Prettier, TypeScript, Vite and Chrome checks passed. The live browser followed an active search, opened a recommendation, exported identical JSON and checked the 320 px layout. Two Lucide build warnings remain. Hosted CI has not run.

## Controlled runner · 14 December 2026

Verified the local CLI and read-only Trials view. Nine isolated Python 3.12.16 runs produced four passing configurations, one two-test regression, three installation failures and one untested result. Both single-change repairs passed. The separate timeout probe was terminated and no trial containers remained. See TRIALS.md for evidence and limitations.

105 pytest cases passed, along with Ruff, mypy for the backend and host runner, Prettier, ESLint, TypeScript, Vite, Playwright and Compose. Chrome checked scenario selection, logs, download, mobile focus and return to the explorer. The live Docker app exported JSON equal to the actual local trial report. Two existing Lucide warnings remain. Hosted CI has not run.

## Repository comparison · 14 December 2026

Verified offline comparison of both samples and saved history. 100 pytest cases passed, as did Ruff, mypy, ESLint, Prettier, TypeScript, Vite, Playwright and the Docker rebuild. Chrome covered filtering, mobile layout, graph navigation, JSON export and error recovery. The live API found three blocked weather-cli packages on Python 3.9.0 and a project-only exclusion for markdown-viewer on 3.10.0. No package installation or tests in this report. The observed graph remains unchanged.

## Python metadata checks · 14 December 2026

Verified opt-in per-package target checks from sample details and public GitHub declarations. Local imports have no PyPI action. Reports include the target, declarations, project bounds, candidate evidence, source, retrieval time and cache status. No packages installed or tested by these checks.

89 pytest cases passed. Ruff, mypy, ESLint, Prettier, TypeScript, Vite, Compose rebuild and offline Playwright passed. Chrome against Docker on localhost port 8040 observed requests 2.32.5 excluding Python 3.8.0 and allowing 3.12.0. With the Flask revision below, Click 8.1.8 allowed 3.9.0 while Flask excluded it. Verified exports, cache reuse and zero live browser errors. An old Requests egg initially caused a false unknown. The fix and a regression test exclude legacy file types. Two existing Lucide build warnings persist. Hosted CI remains unrun.

## Public GitHub import · 14 December 2026

Verified public default-branch import for root manifests with per-commit caching, search, file switching and JSON provenance. 62 pytest cases passed, including 25 GitHub cases. Ruff, mypy, ESLint, Prettier, TypeScript, Vite, lock validation, Compose and the offline Chrome walkthrough passed. Reviewed mobile and desktop captures. The two Lucide build warnings remain.

Live Chrome against the rebuilt container on 127.0.0.1:8040 read [Flask at 49943b5a9441](https://github.com/pallets/flask/blob/49943b5a94413a530761350f04e896f76e8d620e/pyproject.toml). It showed six direct declarations. Exported SHA-256 and commit matched the API, the second request hit the cache and no browser errors were recorded. No imported code ran. GitHub and local imports stay out of SQLite. Hosted CI remains unrun.

## Local import verification · 14 December 2026

37 pytest cases passed. Ruff, mypy, ESLint, Prettier, TypeScript, production build and Playwright passed. Desktop and 320 px screenshots reviewed. Browser checks cover both imports, filtering, JSON export, unsupported input, recovery and navigation. Rebuilt Compose on localhost port 8040. Imported DecayLab's own pyproject.toml through the live endpoint and observed four direct packages. History retained its one sample record. Imports remain ephemeral. The two Lucide warnings persist.

## Verified on 14 December 2026

- Clean checkout with fresh environments and locally cached dependencies. Locked installs passed. 12 pytest cases passed. Ruff checks, formatting, backend mypy, pnpm peer validation, ESLint, Prettier, TypeScript and Vite build passed.
- Playwright with Chrome passed the explorer, export, history, mobile and error recovery walkthrough. See TESTING.md. The application tests do not establish compatibility of either sample.
- Docker Compose built and served localhost on 8040 as UID 10001. One weather-cli analysis saved during verification remained available after restart. Local machine history is separate.
- Two Lucide build warnings, no normal browser console errors. Hosted CI is configured but unrun. No publication or remote push.

## Next

Manual screen-reader and physical-device verification remain open. License selection, release tagging and deployment remain separate decisions.
