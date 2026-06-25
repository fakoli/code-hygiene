"""Source-layout import shim for local checkout execution.

This lets ``python -m code_hygiene.worker`` work from an uninstalled checkout
while the implementation lives under ``src/code_hygiene``.
"""

from pathlib import Path

_SRC_PACKAGE = Path(__file__).resolve().parent.parent / "src" / "code_hygiene"
if _SRC_PACKAGE.is_dir():
    __path__.append(str(_SRC_PACKAGE))

__all__ = ["__version__"]
__version__ = "0.1.0"
