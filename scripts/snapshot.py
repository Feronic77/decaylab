"""Trim maintainer-provided pip reports for the two reviewed samples only."""

import json
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

for name, filename in [
    ("weather-cli", "requirements.txt"),
    ("markdown-viewer", "pyproject.toml"),
]:
    report = Path(".local") / f"{name}.json"
    data = json.loads(report.read_bytes())
    folder = Path("samples") / name
    manifest = (folder / filename).read_text(encoding="utf8")
    snapshot = {
        "manifest_sha256": sha256(manifest.encode()).hexdigest(),
        "captured": datetime.fromtimestamp(report.stat().st_mtime, UTC).isoformat(),
        "pip": data["pip_version"],
        "environment": data["environment"],
        "packages": [
            {
                **{
                    key: item["metadata"].get(key)
                    for key in (
                        "name",
                        "version",
                        "requires_dist",
                        "requires_python",
                        "summary",
                    )
                },
                "sha256": item["download_info"]["archive_info"]["hashes"]["sha256"],
            }
            for item in data["install"]
        ],
    }
    (folder / "resolution.json").write_text(
        json.dumps(snapshot, indent=2) + "\n", encoding="utf8"
    )
