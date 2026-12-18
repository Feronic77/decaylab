import json
import os
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def connect() -> sqlite3.Connection:
    path = Path(os.getenv("DECAYLAB_DB", ".local/history.sqlite3"))
    path.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(path, timeout=5)


def migrate() -> None:
    with closing(connect()) as db, db:
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version == 0:
            db.executescript(Path(__file__).with_name("001.sql").read_text())
        elif version != 1:
            raise RuntimeError("Unsupported database schema")


def save(result: dict[str, Any]) -> dict[str, Any]:
    created = datetime.now(UTC).isoformat()
    with closing(connect()) as db, db:
        row = db.execute(
            "INSERT INTO analyses(sample,created,result) VALUES (?,?,?)",
            (result["sample"], created, json.dumps(result)),
        )
        return {**result, "created": created, "id": row.lastrowid}


def recent() -> list[dict[str, Any]]:
    with closing(connect()) as db:
        db.row_factory = sqlite3.Row
        return [
            dict(row)
            for row in db.execute(
                "SELECT id,sample,created FROM analyses ORDER BY id DESC LIMIT 50"
            )
        ]


def read(key: int) -> dict[str, Any] | None:
    with closing(connect()) as db:
        row = db.execute(
            "SELECT created,result FROM analyses WHERE id=?", (key,)
        ).fetchone()
        return {**json.loads(row[1]), "created": row[0], "id": key} if row else None
