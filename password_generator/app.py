"""Start the desktop form for the current platform."""

import sys


def main():
    if sys.platform in ("linux", "win32"):
        try:
            from .desktop.qt import main as run_app
        except ModuleNotFoundError as error:
            if error.name != "PySide6":
                raise
            raise SystemExit(
                "Install desktop support with: python -m pip install -r requirements.txt. "
                "See README.md for setup."
            ) from None
    else:
        from .desktop.tk import main as run_app
    run_app()
