BEGIN IMMEDIATE;
CREATE TABLE IF NOT EXISTS analyses(
    id INTEGER PRIMARY KEY,
    sample TEXT NOT NULL,
    created TEXT NOT NULL,
    result TEXT NOT NULL CHECK(json_valid(result))
);
PRAGMA user_version=1;
COMMIT;
