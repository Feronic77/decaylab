# Historical backtesting

Open **Trials → Historical backtest**. Select a UTC cutoff and Python runtime. Compare the nine rows, then use **Export JSON** for the evidence or **Print report** to print or save a PDF.

## What the two checkpoints represent

| DecayLab commit | Cutoff on 14 December 2026 (UTC) | Configured Python |
|---|---|---|
| 9d29eb1 | 16:17:26 | 3.12 |
| c3da9e3 | 16:32:43 | 3.12 and 3.13 |

These are Git committer times. The second checkpoint added a pinned Python runtime. Both have the same synthetic wheel catalog and tests. Both 3.12 reports use the same later observation. They are repeated comparisons and should never be pooled as independent evidence.

The archive reconstructs the declared environment from the reviewed fixture files in each Git tree. It contains the pinned base image, fixture digest, declared Python bounds, Adapter dependency and ordered Core / Adapter pairs. The trial with an empty suite repeats the baseline pins. A missing version is a definite blocker only because this wheelhouse is closed. An absent catalog or missing bound yields an unknown estimate.

## Prediction and evaluation

1. Read the selected snapshot from [checkpoints.json](../samples/backtest/checkpoints.json). Accept only a runtime configured in that snapshot. Check the exact pins against the available versions, Python bounds and Adapter requirement. Ignore case names, source behavior, old trial results and later observations.
2. After computing every estimate, read [outcomes.json](../samples/backtest/outcomes.json). Require a run starting strictly after the cutoff, matching runtime, image base, fixture digest and ordered pins. Verify the baseline passed. The actual interpreter patch, pip, pytest and built image ID are observed evidence.
3. Score installation against pip exit status. Score application compatibility using eligibility as a prediction of successful installation and passing tests. A failed installation is incompatible. Exclude unknown estimates, missing tests, collection changes, skipped tests and test errors from the compatibility score. Show both denominators.

The recorded matrices each match 9 of 9 installations and 7 of 8 scorable compatibility outcomes. Core 2.0 with Adapter 1.0 satisfies all requirements but fails both assertions. Core 3.0 requires Python 3.13 and fails installation on 3.12. The empty suite is excluded from application scoring.

This is a retrospective demonstration on known examples. It cannot estimate general accuracy on unseen repositories. The archive has no historical public index, yanks, platform matrix or long-term release timeline. It uses fresh runs of unchanged fixtures under the later harness. No imported project is executed.

## Reproduce the archive

From a full local checkout with both commits and a Linux Docker engine, run the two [controlled matrices](TRIALS.md).

```powershell
uv run python scripts/run_trials.py --python 3.12
uv run python scripts/run_trials.py --python 3.13
```

To deliberately replace the archived observations, substitute the two saved report paths in the following command and review the resulting diff before committing.

```powershell
uv run python -m scripts.archive_backtest PATH_TO_312_JSON PATH_TO_313_JSON
uv run pytest tests/test_backtest.py
```

The maintainer command reads fixed Git blobs, verifies the reviewed digest and extracts literal metadata without importing old code. It stores test names, counts and exit codes separately from the checkpoint inputs. Run IDs, image IDs and timestamps can change. The web service reads bundled JSON only and needs neither Git nor Docker access.
