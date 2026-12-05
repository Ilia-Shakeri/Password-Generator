import subprocess
import sys
import time
import tkinter as tk
import unittest
from unittest.mock import patch

from password_generator.desktop.tk import PasswordGeneratorApp

TEST_TEXT = r'''aZ0[]{}!"'\+%&;'''
READ_CLIPBOARD = """
import sys
import tkinter as tk

window = tk.Tk()
window.withdraw()
try:
    sys.exit(0 if window.clipboard_get() == sys.argv[1] else 1)
finally:
    window.destroy()
"""
COPY_AND_CLOSE = """
import sys
import tkinter as tk
from unittest.mock import patch

from password_generator.desktop.tk import PasswordGeneratorApp

window = tk.Tk()
window.withdraw()
try:
    app = PasswordGeneratorApp(window)
    with patch('password_generator.desktop.tk.generate_password', side_effect=('older test text', sys.argv[1])):
        for _ in range(2):
            app.generate_button.invoke()
            app.copy_button.invoke()
            if app.status.get() != 'Password copied.':
                raise SystemExit(app.status.get())
finally:
    window.destroy()
"""
QT_COPY_AND_CLOSE = """
import sys
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from password_generator.desktop.qt import QtPasswordGenerator

app = QApplication([])
window = QtPasswordGenerator()
with patch('password_generator.desktop.qt.generate_password', side_effect=('older test text', sys.argv[1])):
    for _ in range(2):
        window.generate_button.click()
        window.copy_button.click()
        if window.status.text() != 'Password copied.':
            raise SystemExit(window.status.text())
window.close()
"""


class SystemClipboardTests(unittest.TestCase):
    def setUp(self):
        self.window = tk.Tk()
        self.addCleanup(self.window.destroy)
        self.window.withdraw()
        self.app = PasswordGeneratorApp(self.window)
        with patch("password_generator.desktop.tk.generate_password", return_value=TEST_TEXT):
            self.app.generate_button.invoke()

    def test_copy_reaches_a_second_process(self):
        self.app.copy_button.invoke()
        self.addCleanup(self.window.clipboard_clear)
        self.assertEqual(self.app.status.get(), "Password copied.")

        with subprocess.Popen([sys.executable, "-B", "-c", READ_CLIPBOARD, TEST_TEXT]) as reader:
            deadline = time.monotonic() + 10
            # X11 needs the owner to serve requests while the reader runs.
            while reader.poll() is None and time.monotonic() < deadline:
                self.window.update()
                time.sleep(0.01)
            if reader.poll() is None:
                reader.kill()
                self.fail("Clipboard reader timed out.")
            self.assertEqual(reader.returncode, 0)

    def test_masked_copy_and_cut_keep_the_clipboard(self):
        self.window.clipboard_clear()
        self.addCleanup(self.window.clipboard_clear)
        self.window.clipboard_append("clipboard test marker")
        self.app.output.selection_range(0, tk.END)
        self.app.output.event_generate("<<Copy>>")
        self.assertEqual(self.app.status.get(), "Use Copy to Clipboard for the password.")
        self.assertTrue(self.window.clipboard_get() == "clipboard test marker")
        self.app.output.event_generate("<<Cut>>")
        self.assertTrue(self.window.clipboard_get() == "clipboard test marker")

    def test_x11_latest_copy_survives_app_exit(self):
        if self.window.tk.call("tk", "windowingsystem") != "x11":
            self.skipTest("X11 clipboard ownership test")
        self.addCleanup(self.window.clipboard_clear)
        subprocess.run([sys.executable, "-B", "-c", COPY_AND_CLOSE, TEST_TEXT], check=True, timeout=10)
        subprocess.run([sys.executable, "-B", "-c", READ_CLIPBOARD, TEST_TEXT], check=True, timeout=10)

    @unittest.skipUnless(sys.platform in ("linux", "win32"), "Qt clipboard ownership test")
    def test_qt_form_copy_survives_app_exit(self):
        self.addCleanup(self.window.clipboard_clear)
        subprocess.run([sys.executable, "-B", "-c", QT_COPY_AND_CLOSE, TEST_TEXT], check=True, timeout=10)
        subprocess.run([sys.executable, "-B", "-c", READ_CLIPBOARD, TEST_TEXT], check=True, timeout=10)
