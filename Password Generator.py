import sys


def main():
    if sys.platform in ("linux", "win32"):
        try:
            from password_generator_qt import main as run_app
        except ModuleNotFoundError as error:
            if error.name != "PySide6":
                raise
            raise SystemExit(
                "Install desktop support with: python -m pip install -r requirements-desktop.txt. "
                "See README.md for setup."
            ) from None
    else:
        from password_generator_app import main as run_app
    run_app()


if __name__ == "__main__":
    main()
