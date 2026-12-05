"""Drive the app on an isolated X11 display and check Orca's speech output."""

import argparse
from contextlib import contextmanager
from itertools import cycle
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
FIXTURE = "aZ0!-OnlyTest-00012$"
CONTROL = "Orca speech check ready"
GTK_CONTROL = """
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import GLib, Gtk
window = Gtk.Window(title='Orca test control')
box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
first = Gtk.Button(label='Start speech check')
button = Gtk.Button(label='Orca speech check ready')
box.add(first)
box.add(button)
window.add(box)
window.show_all()
first.grab_focus()
GLib.timeout_add(1200, button.grab_focus)
Gtk.main()
"""


@contextmanager
def launch(*command, log):
    process = subprocess.Popen(command, stdout=log, stderr=log, cwd=ROOT)
    try:
        yield process
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)


def run(*command):
    return subprocess.run(command, check=True, capture_output=True, text=True, timeout=15).stdout


def activate(title):
    ids = run("xdotool", "search", "--sync", "--onlyvisible", "--name", f"^{title}$").splitlines()
    run("xdotool", "windowactivate", "--sync", ids[0])


def keys(*strokes):
    run("xdotool", "key", "--clearmodifiers", "--delay", "130", *strokes)


def set_length(text):
    keys("Home", "Shift+End")
    run("xdotool", "type", "--clearmodifiers", text)


def read_log(path):
    return path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""


def speech_lines(path):
    return [line.partition("SPEECH OUTPUT:")[2] for line in read_log(path).splitlines() if "SPEECH OUTPUT:" in line]


def heard(path, phrase, timeout):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if any(phrase.casefold() in line.casefold() for line in speech_lines(path)):
            return True
        time.sleep(0.1)
    return False


def fixture():
    sys.path.insert(0, str(ROOT))
    characters = cycle(FIXTURE)

    def choose(alphabet):
        return next(char for char in characters if char in alphabet)

    with patch("password_generator.secrets.choice", side_effect=choose):
        runpy.run_path(str(ROOT / "Password Generator.py"), run_name="__main__")


def drive_app(service_log):
    with launch(sys.executable, "-B", __file__, "--fixture", log=service_log):
        activate("Password Generator")
        time.sleep(0.6)
        keys("Tab")
        time.sleep(0.4)
        keys("Shift+Tab")
        set_length("101")
        keys("Return")
        time.sleep(0.5)
        set_length("20")
        keys("Return")
        time.sleep(0.5)
        for _ in range(8):
            keys("Tab")
            time.sleep(0.3)
        keys("space")
        time.sleep(0.5)
        if run("xclip", "-selection", "clipboard", "-out") != FIXTURE:
            raise RuntimeError("The keyboard copy did not reach the test clipboard.")
        keys("Alt+p")
        for _ in range(4):
            keys("Tab", "space")
            time.sleep(0.3)
        keys("Alt+p", "Return")
        time.sleep(0.5)


def check_speech(speech_log):
    # Orca can buffer the last phrase until shutdown.
    lines = speech_lines(speech_log)
    if any("onlytest" in line.casefold() for line in lines):
        raise RuntimeError("Orca exposed the hidden test password.")
    checks = (
        ("length label", "Password length"),
        ("group label", "Lowercase check box checked"),
        ("length error", "Enter a whole number from 1 to 100"),
        ("generation feedback", "Password generated"),
        ("uppercase label and state", "Uppercase check box checked"),
        ("digits label and state", "Digits check box checked"),
        ("symbols label and state", "Symbols check box checked"),
        ("output label and mask", "Generated password read only password text"),
        ("show password label and state", "Show password check box not checked"),
        ("generate label", "Generate push button"),
        ("copy label", "Copy to Clipboard"),
        ("copy feedback", "Password copied"),
        ("missing groups error", "Pick at least one character group"),
    )
    results = {}
    start = 0
    for name, phrase in checks:
        match = next((index for index in range(start, len(lines)) if phrase.casefold() in lines[index].casefold()), None)
        results[name] = match is not None
        if match is not None:
            start = match + 1
    return results


def smoke(baseline):
    with tempfile.TemporaryDirectory(prefix="password-orca-") as folder:
        work = Path(folder)
        os.environ["LC_ALL"] = "C.UTF-8"
        os.environ["QT_QPA_PLATFORM"] = "xcb"
        os.environ["XDG_CONFIG_HOME"] = str(work / "config")
        os.environ["XDG_CACHE_HOME"] = str(work / "cache")
        runtime = work / "runtime"
        runtime.mkdir(mode=0o700)
        os.environ["XDG_RUNTIME_DIR"] = str(runtime)
        socket = runtime / "speech.sock"
        os.environ["SPEECHD_ADDRESS"] = f"unix_socket:{socket}"
        config = work / "speech-config"
        config.mkdir()
        (config / "speechd.conf").write_text(
            'AddModule "dummy" "sd_dummy" ""\nDefaultModule dummy\nAudioOutputMethod "alsa"\nAudioALSADevice "null"\n',
            encoding="utf-8",
        )
        speech_log = work / "speech.log"
        service_path = work / "services.log"
        for name in ("IsEnabled", "ScreenReaderEnabled"):
            run("dbus-send", "--session", "--print-reply", "--dest=org.a11y.Bus", "/org/a11y/bus",
                "org.freedesktop.DBus.Properties.Set", "string:org.a11y.Status", f"string:{name}", "variant:boolean:true")
        try:
            with service_path.open("w", encoding="utf-8") as service_log, launch("openbox", log=service_log), launch(
                "speech-dispatcher", "--run-single", "--config-dir", str(config), "--socket-path", str(socket),
                "--pid-file", str(runtime / "speech.pid"), log=service_log
            ) as dispatcher:
                deadline = time.monotonic() + 10
                while not socket.is_socket() and dispatcher.poll() is None and time.monotonic() < deadline:
                    time.sleep(0.1)
                if not socket.is_socket():
                    raise RuntimeError("The silent Speech Dispatcher session did not start.")
                with launch("orca", "--enable=speech", "--debug-file=" + str(speech_log), log=service_log):
                    if not heard(speech_log, "Screen reader on", timeout=15):
                        raise RuntimeError("Orca did not start its speech output.")
                    with launch("/usr/bin/python3", "-c", GTK_CONTROL, log=service_log):
                        activate("Orca test control")
                        if not heard(speech_log, CONTROL, timeout=10):
                            raise RuntimeError("Orca did not read the GTK control label.")
                    print("PASS: Orca read the GTK control label.")
                    drive_app(service_log)
        except (RuntimeError, subprocess.SubprocessError):
            print(read_log(service_path)[-4000:], file=sys.stderr)
            print(read_log(speech_log)[-5500:], file=sys.stderr)
            raise

        results = check_speech(speech_log)
        for name, spoken in results.items():
            print(f"{'PASS' if spoken else 'MISS'}: {name}")
        if not baseline and not all(results.values()):
            evidence = [line for line in read_log(speech_log).splitlines()
                        if "SPEECH OUTPUT:" in line or "object:announcement" in line]
            print("\n".join(line for line in evidence[-38:] if "OnlyTest" not in line), file=sys.stderr)
            raise SystemExit("Orca missed required form speech.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", action="store_true", help="Report missing speech without failing the run.")
    parser.add_argument("--fixture", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--session", action="store_true", help=argparse.SUPPRESS)
    arguments = parser.parse_args()
    if arguments.fixture:
        fixture()
    elif arguments.session:
        smoke(arguments.baseline)
    else:
        command = ["dbus-run-session", "--", "xvfb-run", "-a", sys.executable, "-B", __file__, "--session"]
        if arguments.baseline:
            command.append("--baseline")
        os.execvp(command[0], command)
