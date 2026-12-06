# Omar Mashal - 260680 | Command-line Backtracking entry point
"""Manual core checks: python -m src.cli --file data/example.col."""
import argparse
from pathlib import Path
from .backtracking import solve
from .graph_io import parse_dimacs, parse_manual
from .models import SolverSettings
from .reporting import result_json


def main(argv=None):
    """Read the options, solve the graph and print JSON."""
    parser = argparse.ArgumentParser(description="Exact graph colouring")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--file", type=Path, help="DIMACS .col file")
    source.add_argument("--vertices", type=int, help="Manual vertex count")
    parser.add_argument("--edges", default="", help="Edges separated by semicolons or newlines")
    parser.add_argument("--base", type=int, choices=(0, 1), default=1)
    parser.add_argument("--k", type=int, help="Fixed colour target; omit to find the minimum")
    parser.add_argument("--seconds", type=float, default=30)
    parser.add_argument("--max-calls", type=int)
    args = parser.parse_args(argv)
    try:
        parsed = (parse_dimacs(args.file.read_bytes(), args.file.name) if args.file else
                  parse_manual(args.vertices, args.edges.replace(";", "\n"), args.base))
        settings = SolverSettings(goal="fixed_k" if args.k is not None else "minimum",
                                  k=args.k, time_limit_s=args.seconds, max_calls=args.max_calls)
        result = solve(parsed.graph, settings)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(result_json(parsed.graph, result))


if __name__ == "__main__":
    main()
