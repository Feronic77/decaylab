# Analysis history

Migration [001.sql](../backend/001.sql) initializes SQLite on startup. PRAGMA user_version tracks schema 1. The service rejects unfamiliar versions. A new migration should preserve existing snapshots and test upgrades from the previous version.

Analyses have an integer primary key, sample ID, UTC creation timestamp and validated JSON result. The payload includes manifest content, pip environment, hashes, edges and derived paths. Storing an immutable snapshot lets an earlier run survive sample edits. Preview reads never insert. Each save commits one row. The newest 50 records appear in the UI, with older IDs still retrievable. There is no automatic pruning.

Trial snapshots live separately in .local/trial-runs. Each CLI process owns one UUID and replaces its own JSON at stage transitions. The web service has read-only access. Revisit experiment tables if multiple workers need to coordinate ownership.
