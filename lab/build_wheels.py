"""Build deterministic, inert pure-Python fixtures inside the runner image."""

from base64 import urlsafe_b64encode
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo


def wheel(
    name: str, version: str, source: str, *, python: str = ">=3.9", dependency: str = ""
) -> None:
    stem = f"{name}-{version}"
    info = stem + ".dist-info"
    metadata = f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\nRequires-Python: {python}\n"
    if dependency:
        metadata += f"Requires-Dist: {dependency}\n"
    files = {
        f"{name}.py": source,
        f"{info}/METADATA": metadata + "\n",
        f"{info}/WHEEL": "Wheel-Version: 1.0\nGenerator: decaylab\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
    }
    records = []
    with ZipFile(Path("wheels") / f"{stem}-py3-none-any.whl", "w") as archive:
        for path, text in files.items():
            body = text.encode()
            digest = urlsafe_b64encode(sha256(body).digest()).decode().rstrip("=")
            records.append(f"{path},sha256={digest},{len(body)}\n")
            archive.writestr(ZipInfo(path), body)
        record = f"{info}/RECORD"
        archive.writestr(ZipInfo(record), "".join(records) + record + ",,\n")


if __name__ == "__main__":
    Path("wheels").mkdir()
    legacy = "def label(name):\n    return name.strip().upper()\n"
    structured = 'def label(name):\n    return {"text": name.strip().upper()}\n'
    restored = 'def label(name, structured=False):\n    value = name.strip().upper()\n    return {"text": value} if structured else value\n'
    old = "import lab_core\n\ndef render(name):\n    return lab_core.label(name)\n"
    flexible = 'import lab_core\n\ndef render(name):\n    value = lab_core.label(name)\n    return value["text"] if isinstance(value, dict) else value\n'
    wheel("lab_core", "1.0", legacy)
    wheel("lab_core", "2.0", structured)
    wheel("lab_core", "2.1", restored)
    wheel("lab_core", "3.0", restored, python=">=3.13")
    wheel("lab_adapter", "1.0", old, dependency="lab-core>=1")
    wheel("lab_adapter", "2.0", flexible, dependency="lab-core>=1")
    wheel("lab_adapter", "3.0", flexible, dependency="lab-core>=2.1")
