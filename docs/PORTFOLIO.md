# Presenting DecayLab

[Two-page case study](../output/pdf/DecayLab-case-study.pdf) · [Demo script and screenshots](DEMO.md) · [QA measurements](RELEASE_QA.md) · [Release notes](RELEASE_NOTES.md)

## Portfolio description

DecayLab helps Python maintainers investigate a runtime upgrade. It traces dependency paths from recorded pip plans, checks Python constraints and compares installation outcomes with test results. A controlled example shows how a return-type change can break an application even when every declared requirement is satisfied. Two independent repairs pass the same tests. The web app can inspect imported manifests without executing them.

## Résumé bullets

Use the two most relevant to the role. Keep the measurement conditions attached to any number.

- Built a Python dependency explorer with FastAPI, NetworkX, SQLite and React that explains transitive paths, compares runtime constraints and exports reproducible evidence.
- Developed an offline Docker test harness for nine controlled scenarios on Python 3.12 and 3.13. Verified two single-package repairs and tested the ranking against all 14 outcome and budget combinations.
- Reduced median warm trial-history latency from 71.12 ms to 3.23 ms in a local 250-report benchmark by caching validated summaries and detecting file replacement.
- Added keyboard and accessibility regression checks across Chrome, Edge, Firefox and WebKit, fixing focus loss after dialog dismissal and saved-analysis navigation.

## Opening pitch

“I wanted to know what evidence would justify an upgrade. I built a small application that deliberately breaks when a library changes its return type. The packages still install, so a metadata-only check misses the failure. DecayLab shows the failing assertions and two different one-package repairs. I separated the code that reads public manifests from the code that runs experiments so a repository URL can never start a container.”

## Five-minute technical presentation

| Time | Visual | Point to explain |
|---|---|---|
| 0:00–0:35 | [Failed upgrade](comparison.png) | Identify the consumer contract. Ask which signal would catch a changed return type. |
| 0:35–1:25 | [Static analysis](analysis.png) | Show the difference between declared dependencies and a graph backed by a recorded resolver plan. |
| 1:25–2:15 | [Search sequence](search-flow.png) | Explain why the baseline and reproduced regression come before candidate trials. |
| 2:15–3:05 | [Two repairs](search.png) | Count changed pins relative to the failing configuration. Show how a budget of one would hide a tie. |
| 3:05–4:00 | [Time boundary](replay.png) and [missed regression](predictions.png) | Explain why nine correct installation estimates can coexist with seven correct application estimates out of eight. |
| 4:00–5:00 | [QA results](RELEASE_QA.md) | Discuss the Windows file-sharing failure, cache trade-offs and the next experiment with independent data. |

## Interview questions and answers

### Why choose a modular monolith?

One process can serve static assets, parse a small file and answer a graph query. Splitting those calls into services would add network failure modes. The Docker runner is a separate host tool because it needs different privileges. The [API](../backend/main.py) only reads its outputs.

### Why breadth-first search?

A dependency edge costs one step. Breadth-first traversal reaches each package by a minimum-hop path. The visited set limits expansion on cycles, but the analyzer must still retain every incoming constraint. A shortest explanation path alone cannot tell us whether two parents disagree. See [the traversal](../backend/report.py).

### What does the runtime report actually simulate?

It keeps recorded package versions, platform and other marker inputs fixed while changing the Python target. A Windows-specific edge may stay active. A newly active package that lacks a recorded release is unknown. A fresh resolver could select a different graph.

### Why can a successful install still break the app?

Version constraints cannot express every behavior a caller expects. Core 2.0 returned a dictionary and Adapter 1.0 passed it through. [Two tests](../lab/fixtures/contract.py) check a padded label and a blank label. A passing result covers only those assertions.

### How do you know the search result is minimal?

The [generator](../scripts/repair_search.py) visits configurations by increasing count of changed pins. The runner evaluates only named pairs within the budget. It returns every tested pass tied for the smallest change count. The full space grows as `(k+1)^n - 1` with n packages and k alternatives each. [Exhaustive tests](../tests/test_search.py) validate the ordering and ranking on small inputs. There is no global claim about untested versions.

### Why store reports as files alongside SQLite?

SQLite handles saved analyses, ordering and lookup. One CLI owns each trial file. Atomic replacement lets the web app read progress without database write access to the experiments. A Windows reader briefly blocked replacement in testing. Six bounded retries now preserve the previous complete snapshot during contention. A permanent failure still surfaces. See [the regression test](../tests/test_trials.py).

### How did you measure the performance change?

The [benchmark](../scripts/benchmark_api.py) creates 250 reports and times repeated TestClient requests after warm-up. The summary cache reduced repeated file parsing. Mixed-workload p95 fell from 303.86 to 49.93 ms, while the median rose from 10.36 to 17.79 ms. I would repeat the experiment on multiple machines before generalizing. Cold directory scans still cost work.

### How do you prevent future information from influencing predictions?

The predictor reads the selected Git snapshot first. Only after estimating the pairs does it read later observations. The scorer checks chronology, input digests, runtime, ordered pins and baseline. A [mutation test](../tests/test_backtest.py) changes later evidence and confirms earlier estimates stay fixed. The two checkpoints share the same fixture catalog, so I cannot claim accuracy on unseen repositories.

### What would need to change before running arbitrary repositories?

Keep that feature disabled. It would require a separately reviewed sandbox, resource scheduling, controlled access to dependencies, log redaction and a stronger trust model. The current runner accepts only digest-reviewed fixtures. [Security boundaries](SECURITY.md) explain what is enforced today.

### What would you build next?

Collect independently dated manifests and observed outcomes with permission. Freeze the evaluation rules before scoring. Measure how often the system abstains as well as how often its predictions match. That would test whether the current approach transfers beyond the synthetic examples.
