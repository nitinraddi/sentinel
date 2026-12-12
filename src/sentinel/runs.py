"""Write reproducible run metadata alongside measured results."""

import json
import subprocess
from pathlib import Path


def run_metadata(*, seed: int | None, config: dict) -> dict:
    """Record the current commit when the command runs inside a Git checkout."""
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except (FileNotFoundError, subprocess.CalledProcessError):
        commit = None
    return {"schema_version": 1, "git_commit": commit, "seed": seed, "config": config}


def write_json(path: Path, payload: dict) -> None:
    """Create the output directory and write readable JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")

