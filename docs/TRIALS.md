# Controlled compatibility trials

The label formatter is a deliberately small Python application contract. Its caller expects a trimmed uppercase string. Two synthetic, pure Python packages model a library and its adapter. Their source and metadata are defined in [build_wheels.py](../lab/build_wheels.py). The [same tests](../lab/fixtures/contract.py) exercise each installed pair except the explicit no-tests control.

## Reproduce

Run from the repository root with uv and a local Linux Docker engine.

```powershell
uv run python scripts/run_trials.py
```

The command verifies the fixture source digest, builds a pinned CPython image and runs all named cases. Image preparation may use the network to retrieve the pinned base and hash-checked pytest harness. The synthetic packages are assembled into deterministic wheels during the build. The individual trial containers are offline. No project folder, host credentials or socket is mounted.

Each invocation publishes a separate `.local/trial-runs/<id>.json` using atomic replacement at stage changes. Open **Trials**, refresh **Run history**, then choose the runtime and start time. Active runs refresh automatically. Export evidence saves the selected snapshot, including partial results. The bundled [reviewed recording](../frontend/src/label-trials.json) stays available offline. The previous single-file report is left untouched.

```powershell
uv run python scripts/run_trials.py --python 3.13
uv run python scripts/run_trials.py --python 3.12 --budget 3
```

Omit the budget to run nine scenarios and a timeout probe. With a budget of 1 to 3, the CLI checks the baseline and reproduces the regression before trying up to that many eligible upgrades. Open **View passing tests** to inspect a repair. See [search rules](ALGORITHMS.md#bounded-repair-search).

Press Ctrl+C or run `uv run python scripts/run_trials.py --cancel RUN_ID` in another terminal using the first field printed by the active CLI. Cancellation is cooperative. Allow any Docker setup and cleanup calls to finish. A cancelled run exits 130. Harness failures leave a failed snapshot with the exception type. Both retain completed trials. Rerun the original command to start a new attempt. Expected scenario failures are part of a successful matrix.

## What the results establish

| Case | Core / Adapter | Recorded evidence |
|---|---|---|
| Baseline | 1.0 / 1.0 | Two tests passed on older available versions |
| Regression | 2.0 / 1.0 | Installation succeeded. Both assertions received dictionaries instead of strings |
| Core patch | 2.1 / 1.0 | Both passed after restoring the old default return type |
| Adapter upgrade | 2.0 / 2.0 | Both passed with an adapter that extracts the dictionary value |
| Upgrade both | 2.1 / 2.0 | Both passed with two changes from the regression |
| Conflicting pins | 2.0 / 3.0 | pip reports the adapter needs Core >=2.1 |
| Python excluded | 3.0 / 1.0 | pip rejects Python 3.12.16 against >=3.13 |
| Missing release | 99.0 / 1.0 | No such release in the offline wheelhouse |
| No test suite | 1.0 / 1.0 | Installation succeeded. Pytest collected zero tests and exited 5 |

Core 3.0 failed installation on 3.12.16 and passed both tests on 3.13.18. The other eight outcomes matched. Searches on both runtimes found the Core patch and the Adapter upgrade as equally small repairs. The conclusions apply only to these versions, environments and assertions.

## Evidence and safeguards

The fixture digest covers the ordered input list in scripts/run_trials.py with LF-normalized contents. For intentional fixture edits review each input, then run `uv run python -c "from scripts.run_trials import source_digest; print(source_digest())"` and record the reviewed value in lab/reviewed.sha256. Never auto-approve a changed digest. The digest detects drift and assumes a trusted local checkout.

The CLI uses the image ID returned by Docker. It checks isolation before starting the container and removes it in a finally block. An intentionally short deadline exercises the timeout path. Ordinary stages have 15-second subprocess limits and a 40-second outer start deadline. Trial elapsed time includes creation, inspection and execution, excluding image build and cleanup. pip and pytest durations are measured separately. Each log retains up to 4096 characters with non-printing characters removed or replaced. This is suitable only for the controlled, secret-free fixtures.

JUnit results distinguish passed, failed, skipped and error counts. The runner compares collected case names to the baseline. A failed baseline, reduced coverage or skipped tests prevent a conclusive comparison. Installation failures have no pytest counts. See the [pytest exit codes](https://docs.pytest.org/en/stable/reference/exit-codes.html) and the [wheel format](https://packaging.python.org/en/latest/specifications/binary-distribution-format/).
