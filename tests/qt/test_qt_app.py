from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtGui import QAccessible
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLineEdit

from password_generator import DEFAULT_LENGTH
from password_generator.desktop.qt import QtPasswordGenerator


class QtAppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.enterContext(patch.object(QApplication, "platformName", return_value="windows"))
        self.window = QtPasswordGenerator()
        self.addCleanup(self.window.close)
        self.window.show()

    def test_launch_uses_the_qt_form(self):
        script = Path(__file__).resolve().parents[2] / "Password Generator.py"
        with self.subTest(entry="script"):
            with patch("password_generator.desktop.qt.main") as open_window:
                runpy.run_path(str(script), run_name="__main__")
            open_window.assert_called_once_with()
        with self.subTest(entry="module"):
            with patch("password_generator.desktop.qt.main") as open_window:
                runpy.run_module("password_generator", run_name="__main__")
            open_window.assert_called_once_with()
        self.assertFalse(self.window.windowIcon().isNull())

    def test_form_exposes_names_roles_and_states(self):
        widgets = (
            (self.window.length_input, "Password length", QAccessible.Role.EditableText),
            (self.window.output, "Generated password", QAccessible.Role.EditableText),
            (self.window.show_password, "Show password", QAccessible.Role.CheckBox),
            (self.window.groups["lowercase"], "Lowercase", QAccessible.Role.CheckBox),
            (self.window.generate_button, "Generate", QAccessible.Role.Button),
            (self.window.copy_button, "Copy to Clipboard", QAccessible.Role.Button),
        )
        for widget, name, role in widgets:
            with self.subTest(name=name):
                info = QAccessible.queryAccessibleInterface(widget)
                self.assertEqual(info.text(QAccessible.Text.Name), name)
                self.assertEqual(info.role(), role)
        group = QAccessible.queryAccessibleInterface(self.window.groups["lowercase"])
        self.assertTrue(group.state().checked)
        self.window.groups["lowercase"].click()
        self.assertFalse(group.state().checked)
        output = QAccessible.queryAccessibleInterface(self.window.output)
        self.assertTrue(output.state().readOnly)
        self.assertTrue(output.state().passwordEdit)

    def test_enter_generates_and_output_starts_hidden(self):
        QTest.keyClick(self.window.length_input, Qt.Key.Key_Return)
        self.assertEqual(self.window.status.text(), "Password generated.")
        self.assertTrue(self.window.copy_button.isEnabled())
        self.assertEqual(self.window.output.text(), "*" * DEFAULT_LENGTH)

        self.window.show_password.click()
        self.assertEqual(self.window.output.echoMode(), QLineEdit.EchoMode.Normal)
        self.assertEqual(len(self.window.output.text()), DEFAULT_LENGTH)
        self.window.generate_button.click()
        self.assertFalse(self.window.show_password.isChecked())
        self.assertEqual(self.window.output.text(), "*" * DEFAULT_LENGTH)

    def test_bad_length_clears_the_result_and_returns_focus(self):
        self.window.generate_button.click()
        self.window.length_input.setText("101")
        self.window.generate_button.setFocus()
        self.window.generate_button.click()
        self.assertEqual(self.window.status.text(), "Enter a whole number from 1 to 100.")
        self.assertEqual(self.window.focusWidget(), self.window.length_input)
        self.assertFalse(self.window.copy_button.isEnabled())
        self.assertEqual(self.window.output.text(), "")

    def test_no_groups_and_random_source_failure_have_feedback(self):
        for checkbox in self.window.groups.values():
            checkbox.setChecked(False)
        self.window.generate_button.click()
        self.assertEqual(self.window.status.text(), "Pick at least one character group.")
        self.window.groups["lowercase"].setChecked(True)
        with patch("password_generator.desktop.qt.generate_password", side_effect=OSError):
            self.window.generate_button.click()
        self.assertIn("Secure random source unavailable", self.window.status.text())
        self.assertFalse(self.window.copy_button.isEnabled())

    def test_masked_value_stays_out_of_the_field_and_keyboard_copy(self):
        with patch("password_generator.desktop.qt.generate_password", return_value="aZ0!"):
            self.window.generate_button.click()
        self.assertEqual(self.window.output.text(), "****")
        output = QAccessible.queryAccessibleInterface(self.window.output)
        self.assertNotIn("aZ0!", output.text(QAccessible.Text.Value))
        self.window.output.selectAll()
        with patch.object(self.window, "_write_clipboard", return_value=True) as write:
            QTest.keyClick(self.window.output, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier)
            write.assert_not_called()
            self.assertIn("Use Copy to Clipboard", self.window.status.text())

            self.window.copy_button.click()
            write.assert_called_once_with("aZ0!")
            self.assertEqual(self.window.status.text(), "Password copied.")
            write.reset_mock()

            self.window.show_password.click()
            self.window.output.setSelection(1, 2)
            QTest.keyClick(self.window.output, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier)
            write.assert_called_once_with("Z0")
            self.assertEqual(self.window.status.text(), "Selected text copied.")

    def test_clipboard_failure_keeps_copy_available(self):
        self.window.generate_button.click()
        with patch.object(self.window, "_write_clipboard", return_value=False):
            self.window.copy_button.click()
        self.assertEqual(self.window.status.text(), "Clipboard unavailable. Try again.")
        self.assertTrue(self.window.copy_button.isEnabled())

    def test_status_announces_errors_and_each_copy_without_the_password(self):
        sent = []

        def capture(event):
            sent.append((event.object(), event.message(), event.politeness()))

        with patch("password_generator.desktop.qt.QAccessible.updateAccessibility", side_effect=capture), patch(
            "password_generator.desktop.qt.generate_password", return_value="aZ0!"
        ), patch.object(self.window, "_write_clipboard", side_effect=(True, True, False)):
            self.window.length_input.setText("101")
            self.window.generate_button.click()
            self.window.length_input.setText("20")
            self.window.generate_button.click()
            for _ in range(3):
                self.window.copy_button.click()

        polite = QAccessible.AnnouncementPoliteness.Polite
        assertive = QAccessible.AnnouncementPoliteness.Assertive
        self.assertEqual(sent, [
            (self.window.status, "Enter a whole number from 1 to 100.", assertive),
            (self.window.status, "Password generated.", polite),
            (self.window.status, "Password copied.", polite),
            (self.window.status, "Password copied.", polite),
            (self.window.status, "Clipboard unavailable. Try again.", assertive),
        ])

    def test_x11_copy_and_fallback_use_the_same_status_path(self):
        with patch("password_generator.desktop.qt.generate_password", return_value="aZ0!"):
            self.window.generate_button.click()
        with patch.object(QApplication, "platformName", return_value="xcb"), patch(
            "password_generator.desktop.qt.copy_to_x11", side_effect=(True, False)
        ) as keep_copy, patch.object(self.window, "_write_clipboard", return_value=True) as write:
            self.window.copy_button.click()
            keep_copy.assert_called_once_with("aZ0!")
            write.assert_not_called()
            self.assertEqual(self.window.status.text(), "Password copied.")

            self.window.copy_button.click()
            write.assert_called_once_with("aZ0!")
            self.assertEqual(self.window.status.text(), "Copied. Keep the app open until you paste.")
