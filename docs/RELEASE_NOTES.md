# DecayLab 0.1.0 · Local release candidate

Updated 18 December 2026. This candidate uses the version in [pyproject.toml](../pyproject.toml). No public release, tag or hosted deployment has been created.

## What you can do

- Trace paths and inspect recorded versions in two sample projects. Save analyses in SQLite, compare Python targets offline and export JSON.
- Inspect a local manifest or the root files of a public GitHub repository. Public imports include the resolved commit. PyPI metadata checks are opt-in for public and sample packages.
- Compare nine controlled trial scenarios on Python 3.12 and 3.13. Follow progress, cancel from the host CLI and reopen completed or partial results.
- Search up to three reviewed upgrade pairs after verifying a baseline and a regression. Inspect tied repairs alongside their passing tests.
- Replay two historical checkpoints and export a JSON or printable backtest report.

## Explore the candidate

Try the [one-minute regression walkthrough](../README.md#try-the-regression-in-one-minute), inspect the [architecture diagrams](ARCHITECTURE.md) or run the [API examples](API_SPECIFICATION.md). The [narrated demo generator](DEMO.md) is optional and requires Windows, Chrome, FFmpeg and a local speech voice.

## Start and upgrade

Use [local setup](../README.md#start-locally). The recorded demo is bundled. A clean installation starts without personal history. Schema 1 initializes at startup. The local SQLite database and Compose volume are separate. This candidate needs no migration from the previous schema 1 development build. Prior single-file trial reports remain untouched. The picker shows per-run files from `.local/trial-runs`.

## Verification and limits

[Release QA](RELEASE_QA.md) records 140 passing Python tests, four browser workflows, performance measurements and Docker checks. Two non-blocking Lucide build warnings remain. Hosted Actions, real mobile hardware and a manual screen-reader review are outstanding.

Only the reviewed Linux label formatter runs in Docker. Imported projects never run. The backtest reuses known fixtures across two same-day checkpoints. Results do not establish general prediction accuracy or production readiness. The app has no authentication. Keep it on loopback.

[Demo](DEMO.md) · [Deployment and rollback](DEPLOYMENT.md) · [Known issues](KNOWN_ISSUES.md) · [Changelog](../CHANGELOG.md)
