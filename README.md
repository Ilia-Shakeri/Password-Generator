# Password Generator

A small desktop app for making passwords. It uses Python and Tkinter. Setup needs no packages from pip.

## Run

Use Python 3.11 or newer with Tkinter. Run `python -m tkinter` to check that Python can open a Tk window. On Debian or Ubuntu, install `python3-tk` if Tkinter is missing.

```sh
git clone https://github.com/Ilia-Shakeri/Password-Generator.git
cd Password-Generator
python "Password Generator.py"
```

## Use

1. Pick a length from 1 to 100 and choose the character groups you need. The app starts with 20 characters and all four groups selected.
2. Click **Generate**, or press Enter in the length field. Each picked group needs at least one slot and appears at least once.
3. Use **Show password** to see the result. Each new result starts hidden.
4. Click **Copy to Clipboard** to paste the full password where you need it. To copy just part of it, reveal it and select the text. Your system manages the clipboard and its history.

The app uses Python's `secrets` module. Passwords are made on your device and the app does not save them to disk.

On X11, install `xclip` to paste after closing the app. On Debian or Ubuntu, run `sudo apt install xclip`. The app sends the copied text to `xclip` through standard input. If the helper fails or is missing, the app still copies and tells you to leave the window open until you paste. [xclip manual](https://github.com/astrand/xclip)

## Test

Run both commands from the project folder. Desktop checks need a display.

```sh
python -B -m unittest discover -s tests -v
python -B -m unittest discover -s tests/desktop -v
```

On Linux without a desktop, install `xauth` and `xvfb`, then run the desktop command with `xvfb-run -a` in front. [GitHub Actions](https://github.com/Ilia-Shakeri/Password-Generator/actions/workflows/tests.yml) runs both suites on Windows and Ubuntu with Python 3.11 and 3.14. It also runs `python -B -m unittest discover -s tests/clipboard -v` in a test session because that suite replaces clipboard contents. The X11 check needs `xclip` and tests paste after the app exits.

## Screen reader

- [Windows Narrator with Tk 8.6.15]: Reads the window title but misses form labels and status messages. The form fails the spoken-use check.

See the [screen-reader test notes](ROADMAP.md#screen-reader-test) for the test setup and steps.

See the [upgrade map](ROADMAP.md) for the review and step checks. Code is under the [MIT License](LICENSE).
