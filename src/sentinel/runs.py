"""Write reproducible run metadata alongside measured results."""

import json
import subprocess
from pathlib import Path
from tempfile import NamedTemporaryFile


def run_metadata(*, seed: int | None, config: dict) -> dict:
    """Record the current commit when the command runs inside a Git checkout."""
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except (FileNotFoundError, subprocess.CalledProcessError):
        commit = None
    return {"schema_version": 1, "git_commit": commit, "seed": seed, "config": config}


def write_json(path: Path, payload: dict) -> None:
    """Replace a report only after its complete JSON has been written."""
    write_text(path, json.dumps(payload, indent=2, allow_nan=False) + "\n")


def write_text(path: Path, document: str) -> None:
    """Write a complete UTF-8 file before replacing the previous version."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=path.parent, delete=False) as temp:
            temporary_path = Path(temp.name)
            temp.write(document)
        temporary_path.replace(path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

