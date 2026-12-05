# Password Generator

A small desktop app for making passwords. It uses Qt on Linux and Windows, and Tk on other desktops.

## Windows download

Extract the Windows x64 ZIP once, then double-click **Password Generator.exe**. Keep the `_internal` folder next to it. The bundle includes Python and Qt. [Download ZIP](https://github.com/Ilia-Shakeri/Password-Generator/releases/latest/download/Password-Generator-Windows-x64.zip) · [SHA-256](https://github.com/Ilia-Shakeri/Password-Generator/releases/latest/download/Password-Generator-Windows-x64.zip.sha256)

The v1.0.0 launcher is unsigned. Windows may show a SmartScreen warning. [How SmartScreen checks downloads](https://learn.microsoft.com/windows/apps/package-and-deploy/smartscreen-reputation)

### Code signing policy

The project is preparing for free code signing through SignPath. The [repository owner](https://github.com/Ilia-Shakeri) manages commit access, reviews outside changes, and approves release signing requests. The signing request covers `Password Generator.exe` built from this repository. Python and Qt keep their upstream files. Password generation runs offline. The app sends no passwords or usage data over the network. [SignPath program terms](https://signpath.org/terms)

## Run from source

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

On Linux without a desktop, install `xauth` and `xvfb`, then run the desktop command with `xvfb-run -a` in front. The hosted workflow runs the core, Tk, and Qt suites on Windows and Ubuntu with Python 3.11 and 3.14. It also runs `python -B -m unittest discover -s tests/clipboard -v` in a test session because that suite replaces clipboard contents. The X11 check needs `xclip` and tests paste after the app exits. [Hosted tests](https://github.com/Ilia-Shakeri/Password-Generator/actions/workflows/tests.yml)

## Screen reader

On Windows, Narrator reads the form labels and checkbox states. It also announces validation errors, generation, and copy feedback. Each new password starts hidden. The hidden text sent to assistive tools contains mask marks alone.

See the [live Narrator check](ROADMAP.md#windows-narrator-check) for the test setup and speech results.

On Ubuntu, the Orca speech checks passed on X11 and native Wayland. They cover field names, checkbox states, errors, copy feedback, and the masked output. [X11 check](ROADMAP.md#linux-orca-check) · [Wayland check](ROADMAP.md#wayland-and-windows-bundle)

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

## Build the Windows bundle

Run these commands on Windows with x64 Python. The build uses a small Windows launcher and the official embeddable Python runtime. It keeps the files in one folder for direct launch. [Python embeddable package](https://docs.python.org/3.14/using/windows.html#the-embeddable-package)

```powershell
python -m pip install -r requirements-windows.txt
python scripts/build_windows.py
.\scripts\test_windows_bundle.ps1
```

Open `dist/Password Generator/Password Generator.exe` to run the build. The ZIP and SHA-256 file are in `dist`. Keep `_internal` beside the `.exe` when moving the app.

### Sign a Windows release

To use SignPath, start with the [free project application](https://signpath.org/apply). After approval, connect the repository as a trusted GitHub build source, import [the launcher configuration](packaging/SignPath.xml), and set up a signing policy with manual approval. In GitHub, add the submitter token as the `SIGNPATH_API_TOKEN` Actions secret. Add `SIGNPATH_ORGANIZATION_ID`, `SIGNPATH_PROJECT_SLUG`, and `SIGNPATH_SIGNING_POLICY_SLUG` as Actions variables. Run **Windows release build check** from the release tag with **Request SignPath signing** checked. After signing and verification, use the signed artifact's ZIP and checksum for the matching GitHub release. [SignPath setup guide](https://docs.signpath.io/trusted-build-systems/github)

### Sign with a local certificate

Use a publicly trusted code signing certificate in `Cert:\CurrentUser\My` with access to its signing key. Put the Windows SDK's `signtool.exe` on `PATH`. Set `$thumbprint` to the certificate thumbprint and `$timestampUrl` to the signing provider's RFC 3161 timestamp URL. [Microsoft SignTool guide](https://learn.microsoft.com/windows/win32/seccrypto/using-signtool-to-sign-a-file)

```powershell
python scripts/build_windows.py --version $version --certificate-thumbprint $thumbprint --timestamp-url $timestampUrl
& '.\dist\Password Generator\_internal\python.exe' -B -m unittest discover -s tests/qt -v
.\scripts\test_windows_bundle.ps1 -RequireSignature
```

Set `$version` to the release version without the `v` prefix, such as `1.0.1`. Run the checks in order. Continue after each one passes. The build signs and verifies the launcher before making the ZIP and checksum. The bundle test verifies the signature again from a fresh extract. Version tags run a build check. Publish the ZIP and checksum from the signed build on the matching release tag.

Run the [Windows download check](https://github.com/Ilia-Shakeri/Password-Generator/actions/workflows/windows-download.yml) with the release tag to test the public ZIP. To check SmartScreen, use a fresh Windows 11 desktop with default protection and network access. Download the ZIP in Edge, check the checksum, and use **Extract All** in File Explorer. Double-click the `.exe` once and record what Edge and Windows each show. Keep the download's Internet zone mark in place. A new signed file can still show a reputation warning. [SmartScreen rules](https://learn.microsoft.com/windows/apps/package-and-deploy/smartscreen-reputation)

See the [upgrade map](ROADMAP.md) for the review and step checks. Code is under the [MIT License](LICENSE).
