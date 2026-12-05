# Password Generator

A small desktop app for making passwords. It uses Qt on Linux and Windows, and Tk on other desktops.

## Run

Use Python 3.11 or newer. The launch command is the same on each desktop.

```sh
git clone https://github.com/Ilia-Shakeri/Password-Generator.git
cd Password-Generator
```

On Windows, install the Qt Widgets package before the first run.

```sh
python -m pip install -r requirements-windows.txt
```

On Ubuntu 24.04, set up Qt and the X11 clipboard helper in a virtual environment.

```sh
sudo apt install python3-venv xclip libegl1 libgl1 libx11-xcb1 libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libxcb-shape0 libxkbcommon-x11-0
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-desktop.txt
```

On other desktops, run `python -m tkinter` to check for Tk.

Run the whole line below. Keep the quotes around the filename in PowerShell.

```sh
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

Run the checks from the project folder. Desktop checks need a display.

```sh
python -B -m unittest discover -s tests -v
python -B -m unittest discover -s tests/desktop -v
```

On Linux and Windows, also run `python -B -m unittest discover -s tests/qt -v` after installing the Qt package. Install `python3-tk` on Ubuntu to run the Tk checks.

On Linux without a desktop, install `xauth` and `xvfb`, then run the desktop command with `xvfb-run -a` in front. [GitHub Actions](https://github.com/Ilia-Shakeri/Password-Generator/actions/workflows/tests.yml) runs both suites on Windows and Ubuntu with Python 3.11 and 3.14. It also runs `python -B -m unittest discover -s tests/clipboard -v` in a test session because that suite replaces clipboard contents. The X11 check needs `xclip` and tests paste after the app exits.

## Screen reader

On Windows, Narrator reads the form labels and checkbox states. It also announces validation errors, generation, and copy feedback. Each new password starts hidden. The hidden text sent to assistive tools contains mask marks alone.

See the [live Narrator check](ROADMAP.md#windows-narrator-check) for the test setup and speech results.

On Linux, the Qt form exposes labels, checkbox states, and status messages to Orca through AT-SPI. [Orca test notes](ROADMAP.md#linux-orca-fix-steps)

See the [upgrade map](ROADMAP.md) for the review and step checks. Code is under the [MIT License](LICENSE).
