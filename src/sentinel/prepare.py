"""Restore pinned inputs locally without redistributing benchmark files."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from .benchmarks import DATA_DIR, catalog
from .synthetic import DEFAULT_OUTPUT_DIR, build_synthetic_case


def ensure(path, expected, fetch):
    data = path.read_bytes() if path.exists() else fetch()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"{path} failed SHA-256 verification")
    if not path.exists():
        with path.open("xb") as stream:
            stream.write(data)


def main():
    reference = catalog()
    for name, entry in reference["circuits"].items():
        path = DATA_DIR / f"{name}.bench"

        def download():
            with urlopen(reference["source_base"] + path.name, timeout=30) as response:
                return response.read()

        ensure(path, entry["sha256"], download)

    for sidecar in sorted(DEFAULT_OUTPUT_DIR.glob("*.labels.json")):
        record = json.loads(sidecar.read_bytes())
        path = sidecar.with_name(sidecar.name.removesuffix(".labels.json") + ".bench")

        def rebuild():
            with TemporaryDirectory() as tmp:
                result = build_synthetic_case(
                    record["base_circuit"], seed=record["seed"],
                    trigger_width=record["trigger"]["width"], output_dir=Path(tmp),
                )
                return result["circuit"].read_bytes()

        ensure(path, record["circuit_sha256"], rebuild)
    print("Verified local benchmark and synthetic fixture checksums.")


if __name__ == "__main__":
    main()
