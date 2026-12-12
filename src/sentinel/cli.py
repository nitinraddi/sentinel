"""Run SENTINEL from a terminal."""

import argparse
from pathlib import Path

from .benchmarks import DATA_DIR, write_audit
from .runs import write_json
from .schemas import Circuit


def export_schemas(output_dir: Path) -> None:
    """Export JSON contracts from the same models used at runtime."""
    write_json(output_dir / "circuit.schema.json", Circuit.model_json_schema())


def main(argv: list[str] | None = None) -> int:
    """Dispatch the selected command and report validation problems plainly."""
    parser = argparse.ArgumentParser(prog="sentinel", description="Defensive gate-level netlist review")
    commands = parser.add_subparsers(dest="command", required=True)
    audit = commands.add_parser("benchmarks", help="validate the ISCAS’85 suite and write its audit")
    audit.add_argument("--data-dir", type=Path, default=DATA_DIR)
    audit.add_argument("--output", type=Path, default=Path("results/benchmarks.json"))
    schemas = commands.add_parser("schemas", help="export versioned JSON schemas")
    schemas.add_argument("--output-dir", type=Path, default=Path("docs/schemas"))
    args = parser.parse_args(argv)

    try:
        if args.command == "benchmarks":
            report = write_audit(args.output, args.data_dir)
            print(f"Validated {len(report['circuits'])} circuits; c17 round trip passed. Wrote {args.output}.")
        if args.command == "schemas":
            export_schemas(args.output_dir)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"sentinel: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

