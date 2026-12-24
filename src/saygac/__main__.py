"""Starts Saygac. `--demo` shows made-up data, `--hidden` starts next to the clock."""
import sys


def main() -> int:
    from .ui.app import run_app

    return run_app(demo="--demo" in sys.argv, hidden="--hidden" in sys.argv)


if __name__ == "__main__":
    sys.exit(main())
