<img src="password_generator/assets/logo.png" width="96" height="96" alt="Password Generator logo">

# Password Generator

A small desktop app for making passwords. It uses Qt on Linux and Windows, and Tk on other desktops.

## Windows download

**[Download Password Generator v1.1.1 for Windows x64](https://github.com/Ilia-Shakeri/Password-Generator/releases/download/v1.1.1/Password-Generator.exe)** · [SHA-256 checksum](https://github.com/Ilia-Shakeri/Password-Generator/releases/download/v1.1.1/Password-Generator.exe.sha256)

Double-click the downloaded `.exe`. It includes Python and Qt. First launch extracts the app files under `%LOCALAPPDATA%\Password Generator\bundles`. Later launches reuse them. The file is 86.2 MiB.

The download is unsigned. Windows may show a SmartScreen warning. [How SmartScreen checks downloads](https://learn.microsoft.com/windows/apps/package-and-deploy/smartscreen-reputation)

SHA-256 for the Windows v1.1.1 `.exe`

```text
8d5e63a6c782c7fb0946f3e6de5c5c6a1691e83ada944df1cec434c5a9e05ce5
```

## Screenshots

<p>
  <img src="docs/screenshots/windows-generator.png" width="320" alt="Windows app with all four groups picked and the generated password masked">
  <img src="docs/screenshots/windows-validation.png" width="320" alt="Windows app with length 0 and an error asking for a whole number from 1 to 100">
</p>

## Run from source

Use Python 3.11 or newer. The launch command is the same on each desktop.

```sh
git clone https://github.com/Ilia-Shakeri/Password-Generator.git
cd Password-Generator
```

On Windows, install the Qt Widgets package before the first run.

```sh
python -m pip install -r requirements.txt
```

On Ubuntu 24.04, set up Qt and the X11 clipboard helper in a virtual environment.

```sh
sudo apt install python3-venv xclip libegl1 libgl1 libx11-xcb1 libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libxcb-shape0 libxkbcommon-x11-0
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On other desktops, run `python -m tkinter` to check for Tk.

```sh
python -m password_generator
```

The original launch command still works. Use `python "Password Generator.py"`.

## Project layout

| Path | Contents |
| --- | --- |
| [password_generator/](password_generator/) | Password rules, desktop forms, and app artwork |
| [tests/](tests/) | Generator, desktop, clipboard, and screen-reader checks |
| [scripts/](scripts/) and [packaging/](packaging/) | Windows build scripts, launchers, and bundled license texts |
| [docs/](docs/) | Screenshots and the upgrade map |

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

On Linux without a desktop, install `xauth` and `xvfb`, then run the desktop command with `xvfb-run -a` in front. The hosted workflow runs the core, Tk, and Qt suites on Windows and Ubuntu with Python 3.11 and 3.14. It also runs `python -B -m unittest discover -s tests/clipboard -v` in a test session because that suite replaces clipboard contents. The X11 check needs `xclip` and tests paste after the app exits. [Hosted tests](https://github.com/Ilia-Shakeri/Password-Generator/actions/workflows/tests.yml)

## Screen reader

On Windows, Narrator reads the form labels and checkbox states. It also announces validation errors, generation, and copy feedback. Each new password starts hidden. The hidden text sent to assistive tools contains mask marks alone.

See the [live Narrator check](docs/ROADMAP.md#windows-narrator-check) for the test setup and speech results.

On Ubuntu, the Orca speech checks passed on X11 and native Wayland. They cover field names, checkbox states, errors, copy feedback, and the masked output. [X11 check](docs/ROADMAP.md#linux-orca-check) · [Wayland check](docs/ROADMAP.md#wayland-and-windows-bundle)

To repeat the Orca check on Ubuntu, use the Linux Qt setup above and run these commands. The script starts its own display, runs Orca with silent audio, and checks its speech log.

```sh
sudo apt install --no-install-recommends orca speech-dispatcher dbus-x11 openbox xdotool xauth xvfb
python -B tests/accessibility/orca_smoke.py
```

Run these commands as well to check a private Sway Wayland session.

```sh
sudo apt install --no-install-recommends sway wtype wl-clipboard
python -B tests/accessibility/orca_smoke.py --backend wayland
```

## Build the Windows downloads

Run these commands on Windows with x64 Python. The build uses the Windows .NET Framework compiler and the official embeddable Python runtime. [Python embeddable package](https://docs.python.org/3.14/using/windows.html#the-embeddable-package)

```powershell
python -m pip install -r requirements.txt
python scripts/build_windows.py
.\scripts\test_windows_bundle.ps1 -Executable 'dist/Password Generator.exe'
.\scripts\test_windows_bundle.ps1
```

Find the standalone `.exe`, portable ZIP, and ZIP checksum in `dist`. Extract the ZIP and keep its `_internal` folder beside its own `.exe`. The launcher icon and favicon use [favicon.ico](favicon.ico). [Hosted download checks](https://github.com/Ilia-Shakeri/Password-Generator/actions/workflows/windows-download.yml)

See the [upgrade map](docs/ROADMAP.md) for the review and step checks. Code is under the [MIT License](LICENSE).
