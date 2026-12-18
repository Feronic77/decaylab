# DecayLab roadmap

## Proposed work after 0.1.0

These are priorities for review. No delivery dates are committed.

| Priority | Goal | Completion evidence |
|---|---|---|
| Release verification | Exercise assistive technology, physical mobile hardware and hosted CI | Record the environments, outcomes and unresolved issues in the QA report |
| Experiment coverage | Add an independent reviewed fixture and distinct historical checkpoints | Preserve historical inputs, report exclusions and demonstrate that future observations cannot change estimates |
| Dependency exploration | Accept more precomputed dependency snapshots | Validate provenance and bounds, handle cycles and shared nodes, and preserve read-only imports |
| Local history | Help users manage stored evidence | Preview retention changes, export selected records and test recovery from interrupted writes |

Executing arbitrary repositories is outside the current design. See [security boundaries](SECURITY.md), [known limitations](KNOWN_ISSUES.md) and [current work](TASKS.md).

## Delivery gates for 0.1.0

| Phase | Exit evidence |
|---|---|
| 0 Discovery | Inventory, constraints and competing workflows |
| 1 Design | MVP, trust boundary, architecture and acceptance criteria |
| 2 Foundation | Locked builds, migration, lint, types and startup |
| 3 Explorer | Browser walkthrough of both sample formats with real API responses |
| 4 Intelligence | Static imports, provenance, cached metadata, conflict and runtime fixtures |
| 5 Experiments | Reviewed offline runner, timeouts, cleanup and baseline comparisons |
| 6 Recommendations | Bounded search, exhaustive small-case oracle and benchmarks |
| 7 Extensions | Time-fenced historical dataset and report exports |
| 8 Polish | Accessibility, responsive layout and interaction review |
| 9 QA | Clean install, security review, regression and performance runs |
| 10 Portfolio | Demo, release notes and interview materials. Publication requires approval. |
