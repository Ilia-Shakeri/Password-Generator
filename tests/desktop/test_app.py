from pathlib import Path
import runpy
import subprocess
import tkinter as tk
import unittest
from unittest.mock import patch

from password_generator import DEFAULT_LENGTH
from password_generator.desktop.tk import PasswordGeneratorApp, main


class DesktopTests(unittest.TestCase):
    def setUp(self):
        self.window = tk.Tk()
        self.addCleanup(self.window.destroy)
        self.window.withdraw()
        self.app = PasswordGeneratorApp(self.window)
        self.app._on_x11 = False

    def test_defaults_generate_a_masked_readonly_password(self):
        self.assertTrue(self.app.copy_button.instate(["disabled"]))
        self.assertEqual(self.app.password.get(), "")
        self.app.generate_button.invoke()
        self.assertEqual(len(self.app.password.get()), DEFAULT_LENGTH)
        self.assertTrue(self.app.output.instate(["readonly"]))
        self.assertEqual(self.app.output.cget("show"), "*")
        self.assertTrue(self.app.copy_button.instate(["!disabled"]))

    def test_invalid_lengths_clear_the_result(self):
        for value in ("", " ", "word", "1e2", "3.5", "-8", "0", "101", "9" * 5000):
            with self.subTest(value=value[:20]):
                self.app.length.set("20")
                self.app.generate_button.invoke()
                self.app.length.set(value)
                self.app.generate_button.invoke()
                self.assertIn("whole number", self.app.status.get())
                self.assertEqual(self.app.password.get(), "")
                self.assertTrue(self.app.copy_button.instate(["disabled"]))

    def test_length_accepts_outer_space_and_leading_zeros(self):
        self.app.length.set(" 00012 ")
        self.app.generate_button.invoke()
        self.assertEqual(len(self.app.password.get()), 12)

    def test_bad_group_settings(self):
        for enabled in self.app.groups.values():
            enabled.set(False)
        self.app.generate_button.invoke()
        self.assertIn("Pick at least one", self.app.status.get())

        self.app.groups["uppercase"].set(True)
        self.app.groups["digits"].set(True)
        self.app.length.set("1")
        self.app.generate_button.invoke()
        self.assertIn("at least 2", self.app.status.get())
        self.assertTrue(self.app.copy_button.instate(["disabled"]))

    def test_show_hide_and_reset_on_new_password(self):
        self.app.generate_button.invoke()
        self.app.show_password.set(True)
        self.app._toggle_visibility()
        self.assertEqual(self.app.output.cget("show"), "")
        self.app.show_password.set(False)
        self.app._toggle_visibility()
        self.assertEqual(self.app.output.cget("show"), "*")
        self.app.show_password.set(True)
        self.app.generate_button.invoke()
        self.assertFalse(self.app.show_password.get())
        self.assertEqual(self.app.output.cget("show"), "*")

    def test_keyboard_generates_from_length(self):
        self.window.deiconify()
        self.window.update()
        self.app.length_input.focus_force()
        self.window.update()
        self.app.length_input.event_generate("<Return>")
        self.window.update()
        self.assertEqual(len(self.app.password.get()), DEFAULT_LENGTH)

        self.app.length.set("101")
        self.app.generate_button.focus_force()
        self.window.update()
        self.app.generate_button.invoke()
        self.window.update()
        self.assertEqual(self.window.focus_get(), self.app.length_input)

    def test_copy_only_accepts_a_generated_result(self):
        with patch.object(self.window, "clipboard_clear") as clear, patch.object(
            self.window, "clipboard_append"
        ) as append:
            self.app.copy()
            clear.assert_not_called()
            append.assert_not_called()

            self.app.generate_button.invoke()
            self.app.copy_button.invoke()
            clear.assert_called_once_with()
            self.assertEqual(append.call_count, 1)
            self.assertTrue(append.call_args.args[0] == self.app.password.get())
            self.assertEqual(self.app.status.get(), "Password copied.")

            self.app.length.set("bad")
            self.app.generate_button.invoke()
            self.app.copy()
            self.assertEqual(append.call_count, 1)

    def test_clipboard_failure_keeps_the_result(self):
        self.app.generate_button.invoke()
        with patch.object(self.window, "clipboard_clear", side_effect=tk.TclError):
            self.app.copy_button.invoke()
        self.assertIn("Clipboard unavailable", self.app.status.get())
        self.assertTrue(self.app.copy_button.instate(["!disabled"]))
        self.assertEqual(len(self.app.password.get()), DEFAULT_LENGTH)

    def test_x11_helper_gets_text_through_stdin(self):
        self.app._on_x11 = True
        with patch("password_generator.desktop.tk.generate_password", return_value="aZ0!"):
            self.app.generate_button.invoke()
        with patch("password_generator.desktop.x11_clipboard.subprocess.run") as run, patch.object(
            self.window, "clipboard_clear"
        ) as clear:
            self.app.copy_button.invoke()
        run.assert_called_once_with(
            ["xclip", "-selection", "clipboard", "-in", "-display", self.window.winfo_screen()],
            input=b"aZ0!", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True, check=True, timeout=2,
        )
        clear.assert_not_called()
        self.assertEqual(self.app.status.get(), "Password copied.")

    def test_x11_helper_failure_falls_back_to_the_desktop_clipboard(self):
        self.app._on_x11 = True
        with patch("password_generator.desktop.tk.generate_password", return_value="aZ0!"):
            self.app.generate_button.invoke()
        failures = (FileNotFoundError(), subprocess.CalledProcessError(1, "xclip"),
                    subprocess.TimeoutExpired("xclip", 2))
        for failure in failures:
            with self.subTest(failure=type(failure).__name__), patch(
                "password_generator.desktop.x11_clipboard.subprocess.run", side_effect=failure
            ), patch.object(self.window, "clipboard_clear"), patch.object(
                self.window, "clipboard_append"
            ) as append:
                self.app.copy_button.invoke()
                append.assert_called_once_with("aZ0!")
                self.assertIn("Keep the app open", self.app.status.get())

    def test_revealed_selection_copy_uses_the_selected_text(self):
        with patch("password_generator.desktop.tk.generate_password", return_value="aZ0!"):
            self.app.generate_button.invoke()
        self.app.show_password.set(True)
        self.app._toggle_visibility()
        self.app.output.selection_range(1, 3)
        with patch.object(self.window, "clipboard_clear"), patch.object(
            self.window, "clipboard_append"
        ) as append:
            self.app.output.event_generate("<<Copy>>")
        append.assert_called_once_with("Z0")
        self.assertEqual(self.app.status.get(), "Selected text copied.")

    def test_random_source_failure_clears_the_result(self):
        self.app.generate_button.invoke()
        with patch("password_generator.desktop.tk.generate_password", side_effect=OSError):
            self.app.generate_button.invoke()
        self.assertIn("Secure random source unavailable", self.app.status.get())
        self.assertTrue(self.app.copy_button.instate(["disabled"]))
        self.assertEqual(self.app.password.get(), "")


class LaunchTests(unittest.TestCase):
    def test_original_script_opens_the_window(self):
        script = Path(__file__).resolve().parents[2] / "Password Generator.py"
        titles = []

        def inspect_window(window):
            try:
                titles.append(window.title())
                self.assertTrue(window.winfo_ismapped())
            finally:
                window.destroy()

        with patch("sys.platform", "darwin"), patch.object(tk.Tk, "mainloop", inspect_window):
            runpy.run_path(str(script), run_name="__main__")
        self.assertEqual(titles, ["Password Generator"])

    def test_launch_without_a_display_has_a_helpful_exit(self):
        with patch("password_generator.desktop.tk.tk.Tk", side_effect=tk.TclError):
            with self.assertRaisesRegex(SystemExit, "Start it in a desktop session"):
                main()
