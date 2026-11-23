"""Entry point for a dataset experiment pipeline."""

import sys

from src.cli.main import create_parser

if __name__ == "__main__":
    args = create_parser().parse_args(["pipeline", "run", *sys.argv[1:]])
    raise SystemExit(args.func(args))
