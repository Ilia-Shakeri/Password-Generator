import sys


def main():
    if sys.platform == "win32":
        try:
            from password_generator_windows import main as run_app
        except ModuleNotFoundError as error:
            if error.name != "PySide6":
                raise
            raise SystemExit("Install Windows support with: python -m pip install -r requirements-windows.txt") from None
    else:
        from password_generator_app import main as run_app
    run_app()


if __name__ == "__main__":
    main()
