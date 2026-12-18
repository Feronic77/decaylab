# How DecayLab handles evidence

[System overview](../README.md#architecture-and-technology-stack) · [Static analysis](analysis.png) · [Search sequence](search-flow.png) · [Backtest](replay.png)

The application runs on one machine. A FastAPI process serves the React client and answers analysis requests. A separately invoked Python CLI owns the Docker experiments. The only connection between them is a directory of reports.

## Static analysis and storage

```mermaid
flowchart TB
    UI[React explorer] -->|same-origin HTTP| API[FastAPI]
    API -->|sample ID| Graph[NetworkX analysis]
    Plans[Manifests and saved pip plans] --> Graph
    API -->|save or reopen sample| DB[(SQLite)]
    API -->|local file| Parser[Declaration parser]
    API -->|public URL| Import[GitHub client]
    Import -->|commit and root files| GitHub[api.github.com]
    Import --> Parser
    API -->|explicit public package check| Index[PyPI metadata cache]
    Index -->|name only| PyPI[pypi.org]
    API -->|fixed versions| Report[Runtime comparison]
    API -->|read only| Runs[Trial JSON]
```

- [Sample analysis](../backend/analysis.py) checks the manifest digest and evaluates dependency markers against the recorded platform. Directed edges point from consumer to requirement. [Runtime comparison](../backend/report.py) traverses the fixed snapshot again under the target interpreter.
- [Local files](../backend/manifests.py) and [commit-pinned GitHub files](../backend/github.py) share one bounded parser. Neither is a complete resolved graph. The UI restricts [online checks](../backend/pypi.py) to samples and public imports.
- [SQLite](DATABASE_DESIGN.md) stores immutable sample analyses. [Trial history](../backend/trial_history.py) caches validated summaries and reads full details from disk. The bundled [demo](../frontend/src/label-trials.json) is a separately reviewed build input.

## One bounded search

```mermaid
sequenceDiagram
    actor Operator
    participant CLI as Host CLI
    participant Lab as Offline container
    participant Disk as Run directory
    participant API as Read-only trial API
    Operator->>CLI: Choose runtime and budget
    CLI->>CLI: Verify fixture digest and prepare pinned image
    CLI->>Disk: Publish initial snapshot
    loop Baseline then regression
        CLI->>Lab: Create, inspect and start a fresh container
        Lab-->>CLI: Installation exit and test evidence
        CLI->>Disk: Replace snapshot after cleanup
    end
    alt Baseline passed and regression reproduced
        loop Up to the candidate budget
            CLI->>Lab: Test an approved version pair
            Lab-->>CLI: Return outcomes and coverage
            CLI->>Disk: Preserve completed trials
        end
        CLI->>Disk: Publish minimum passing ties
    else Evidence insufficient
        CLI->>Disk: Publish inconclusive comparison
    end
    API->>Disk: Read selected run when browser polls
    Disk-->>API: Report with provenance
```

[The CLI](../scripts/run_trials.py) verifies its inputs before building. Build preparation can use the network. During execution the host checks isolation before starting each container and removes it in a finally block. Ctrl+C or a cancellation marker stops pending work. Completed rows remain in the report. The web API offers no execution or cancellation endpoint. See [trial safeguards](SECURITY.md).

## Backtesting without future inputs

```mermaid
flowchart LR
    Git[Selected Git tree] --> Snapshot[Archived bounds and pins]
    Snapshot --> Estimate[Estimate eligibility]
    Estimate --> Score[Compare outcomes]
    Later[Later Docker evidence] --> Gate{Matching inputs and later start?}
    Gate -->|yes| Score
    Gate -->|no| Reject[Reject pairing]
    Score --> Export[Scores and exclusions]
```

[The predictor](../backend/backtest.py) computes all estimates before opening the observations. A shared fixture digest, matching base, ordered pins and a passing baseline are prerequisites for scoring. The [mutation test](../tests/test_backtest.py) changes later data and verifies that earlier predictions stay fixed.

## Design limits

The small sample graphs use SVG edges and HTML buttons. Arbitrary repository graphs would require a layout that handles cycles and many shared dependencies. Multiple writers coordinating long-running trials would need durable job ownership and an execution service with a stronger isolation model. See the [design log](DECISIONS.md) and [known issues](KNOWN_ISSUES.md).
