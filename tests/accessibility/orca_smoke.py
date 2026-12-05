"""Drive the app on an isolated desktop and check Orca's speech output."""

import argparse
from contextlib import contextmanager
from itertools import cycle
import json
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
def launch(*command, log, env=None):
    process = subprocess.Popen(command, stdout=log, stderr=log, cwd=ROOT, env=env)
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


class Desktop:
    def __init__(self, backend):
        self.backend = backend

    def activate(self, title):
        if self.backend == "x11":
            ids = run("xdotool", "search", "--sync", "--onlyvisible", "--name", f"^{title}$").splitlines()
            run("xdotool", "windowactivate", "--sync", ids[0])
            return

        deadline = time.monotonic() + 12
        while time.monotonic() < deadline:
            nodes = [json.loads(run("swaymsg", "-r", "-t", "get_tree"))]
            while nodes:
                node = nodes.pop()
                if node.get("type") == "con" and node.get("name") == title:
                    run("swaymsg", f"[con_id={node['id']}]", "focus")
                    return
                nodes.extend(node.get("nodes", ()))
                nodes.extend(node.get("floating_nodes", ()))
            time.sleep(0.1)
        raise RuntimeError(f"Wayland window did not open: {title}")

    def keys(self, *strokes):
        if self.backend == "x11":
            run("xdotool", "key", "--clearmodifiers", "--delay", "130", *strokes)
            return
        for stroke in strokes:
            *modifiers, key = stroke.split("+")
            held = [part for modifier in modifiers for part in ("-M", modifier.lower())]
            released = [part for modifier in reversed(modifiers) for part in ("-m", modifier.lower())]
            run("wtype", *held, "-k", key, *released)
            time.sleep(0.13)

    def set_length(self, text):
        self.keys("Home", "Shift+End")
        if self.backend == "x11":
            run("xdotool", "type", "--clearmodifiers", text)
        else:
            run("wtype", "--", text)

    def clipboard(self):
        if self.backend == "x11":
            return run("xclip", "-selection", "clipboard", "-out")
        return run("wl-paste", "--no-newline")


@contextmanager
def desktop_session(backend, work, log):
    if backend == "x11":
        os.environ["QT_QPA_PLATFORM"] = "xcb"
        with launch("openbox", log=log):
            yield Desktop(backend)
        return

    os.environ.pop("DISPLAY", None)
    os.environ.pop("WAYLAND_DISPLAY", None)
    os.environ["XDG_SESSION_TYPE"] = "wayland"
    os.environ["GDK_BACKEND"] = "wayland"
    os.environ["QT_QPA_PLATFORM"] = "wayland"
    os.environ["WLR_BACKENDS"] = "headless"
    os.environ["WLR_RENDERER"] = "pixman"
    os.environ["WLR_LIBINPUT_NO_DEVICES"] = "1"
    config = work / "sway.conf"
    config.write_text("xwayland disable\noutput * resolution 1280x1024\n", encoding="utf-8")
    runtime = Path(os.environ["XDG_RUNTIME_DIR"])
    with launch("sway", "--config", str(config), log=log) as compositor:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and compositor.poll() is None:
            wayland = next((path for path in runtime.glob("wayland-*") if path.is_socket()), None)
            ipc = next((path for path in runtime.glob("sway-ipc.*.sock") if path.is_socket()), None)
            if wayland and ipc:
                os.environ["WAYLAND_DISPLAY"] = wayland.name
                os.environ["SWAYSOCK"] = str(ipc)
                with launch("wtype", "-s", "120000", log=log):
                    yield Desktop(backend)
                return
            time.sleep(0.1)
        raise RuntimeError("The private Wayland compositor did not start.")


def read_log(path):
    return path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""


def speech_lines(path):
    return [line.partition("SPEECH OUTPUT:")[2] for line in read_log(path).splitlines() if "SPEECH OUTPUT:" in line]


def heard(path, phrase, timeout, start=0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if any(phrase.casefold() in line.casefold() for line in speech_lines(path)[start:]):
            return True
        time.sleep(0.1)
    return False


def fixture():
    sys.path.insert(0, str(ROOT))
    characters = cycle(FIXTURE)

    def choose(alphabet):
        return next(char for char in characters if char in alphabet)

    with patch("password_generator.core.secrets.choice", side_effect=choose):
        runpy.run_path(str(ROOT / "Password Generator.py"), run_name="__main__")


def drive_app(desktop, service_log, speech_log, baseline):
    def act_and_listen(phrase, action):
        start = len(speech_lines(speech_log))
        action()
        heard(speech_log, phrase, 0.5 if baseline else 6, start)

    start = len(speech_lines(speech_log))
    with launch(sys.executable, "-B", __file__, "--fixture", log=service_log):
        desktop.activate("Password Generator")
        heard(speech_log, "Password length", 0.5 if baseline else 6, start)
        act_and_listen("Lowercase check box checked", lambda: desktop.keys("Tab"))
        desktop.keys("Shift+Tab")
        desktop.set_length("101")
        act_and_listen("Enter a whole number from 1 to 100", lambda: desktop.keys("Return"))
        desktop.set_length("20")
        act_and_listen("Password generated", lambda: desktop.keys("Return"))
        for phrase in (
            "Lowercase check box checked", "Uppercase check box checked", "Digits check box checked",
            "Symbols check box checked", "Generated password read only password text",
            "Show password check box not checked", "Generate push button", "Copy to Clipboard",
        ):
            act_and_listen(phrase, lambda: desktop.keys("Tab"))
        act_and_listen("Password copied", lambda: desktop.keys("space"))
        if desktop.clipboard() != FIXTURE:
            raise RuntimeError("The keyboard copy did not reach the test clipboard.")
        desktop.keys("Alt+p")
        for _ in range(4):
            desktop.keys("Tab", "space")
            time.sleep(0.3)
        act_and_listen("Pick at least one character group", lambda: desktop.keys("Alt+p", "Return"))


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


def smoke(backend, baseline):
    with tempfile.TemporaryDirectory(prefix="password-orca-") as folder:
        work = Path(folder)
        os.environ["LC_ALL"] = "C.UTF-8"
        os.environ["XDG_CONFIG_HOME"] = str(work / "config")
        os.environ["XDG_CACHE_HOME"] = str(work / "cache")
        os.environ["XDG_DATA_HOME"] = str(work / "data")
        profile = work / "data" / "orca"
        profile.mkdir(parents=True)
        (profile / "orca-customizations.py").write_text(
            "from orca import debug\n"
            "if debug.debugFile is not None:\n"
            "    debug.debugFile.reconfigure(line_buffering=True)\n",
            encoding="utf-8",
        )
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
        x_display = os.environ["DISPLAY"]
        for name in ("IsEnabled", "ScreenReaderEnabled"):
            run("dbus-send", "--session", "--print-reply", "--dest=org.a11y.Bus", "/org/a11y/bus",
                "org.freedesktop.DBus.Properties.Set", "string:org.a11y.Status", f"string:{name}", "variant:boolean:true")
        try:
            with (
                service_path.open("w", encoding="utf-8") as service_log,
                desktop_session(backend, work, service_log) as desktop,
                launch(
                    "speech-dispatcher", "--run-single", "--config-dir", str(config), "--socket-path", str(socket),
                    "--pid-file", str(runtime / "speech.pid"), log=service_log,
                ) as dispatcher,
            ):
                deadline = time.monotonic() + 10
                while not socket.is_socket() and dispatcher.poll() is None and time.monotonic() < deadline:
                    time.sleep(0.1)
                if not socket.is_socket():
                    raise RuntimeError("The silent Speech Dispatcher session did not start.")
                # Orca 46 reads X keymaps at startup even with a Wayland application.
                reader_env = {**os.environ, "DISPLAY": x_display}
                with launch("orca", "--enable=speech", "--debug-file=" + str(speech_log), log=service_log, env=reader_env):
                    if not heard(speech_log, "Screen reader on", timeout=15):
                        raise RuntimeError("Orca did not start its speech output.")
                    with launch("/usr/bin/python3", "-c", GTK_CONTROL, log=service_log):
                        desktop.activate("Orca test control")
                        if not heard(speech_log, CONTROL, timeout=10):
                            raise RuntimeError("Orca did not read the GTK control label.")
                    print("PASS: Orca read the GTK control label.")
                    drive_app(desktop, service_log, speech_log, baseline)
        except (RuntimeError, subprocess.SubprocessError):
            print(read_log(service_path)[-4000:], file=sys.stderr)
            lines = read_log(speech_log).splitlines()
            evidence = [line for line in lines
                        if "Orca test control" in line or "SPEECH OUTPUT:" in line or "Traceback" in line]
            print("\n".join(evidence[-25:]) or "\n".join(lines[-25:]), file=sys.stderr)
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
    parser.add_argument("--backend", choices=("x11", "wayland"), default="x11")
    parser.add_argument("--baseline", action="store_true", help="Report missing speech without failing the run.")
    parser.add_argument("--fixture", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--session", action="store_true", help=argparse.SUPPRESS)
    arguments = parser.parse_args()
    if arguments.fixture:
        fixture()
    elif arguments.session:
        smoke(arguments.backend, arguments.baseline)
    else:
        command = ["dbus-run-session", "--", "xvfb-run", "-a", sys.executable, "-B",
                   __file__, "--session", "--backend", arguments.backend]
        if arguments.baseline:
            command.append("--baseline")
        os.execvp(command[0], command)
