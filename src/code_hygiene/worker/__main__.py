"""Command-line entrypoint for ``python -m code_hygiene.worker``."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())

