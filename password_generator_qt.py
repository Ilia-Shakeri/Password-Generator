"""Accessible desktop form for Linux and Windows."""

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAccessible, QAccessibleAnnouncementEvent, QIcon, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from password_generator import DEFAULT_LENGTH, GROUPS, generate_password, parse_length
from x11_clipboard import copy_to_x11


class PasswordOutput(QLineEdit):
    copy_requested = Signal()

    def keyPressEvent(self, event):
        if event.matches(QKeySequence.StandardKey.Copy):
            self.copy_requested.emit()
            event.accept()
            return
        super().keyPressEvent(event)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        copy_action = menu.addAction("Copy")
        copy_action.setEnabled(self.hasSelectedText() and self.echoMode() == QLineEdit.EchoMode.Normal)
        select_all_action = menu.addAction("Select All")
        select_all_action.setEnabled(bool(self.text()))
        chosen = menu.exec(event.globalPos())
        if chosen == copy_action:
            self.copy_requested.emit()
        elif chosen == select_all_action:
            self.selectAll()
        menu.deleteLater()


class QtPasswordGenerator(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Password Generator")
        self.setWindowIcon(QIcon(str(Path(__file__).with_name("assets") / "logo.png")))
        self.setMinimumWidth(340)
        self._password = ""

        panel = QVBoxLayout(self)
        panel.setContentsMargins(16, 16, 16, 16)
        panel.setSpacing(12)

        self.length_input = QLineEdit(str(DEFAULT_LENGTH))
        self.length_input.setAccessibleName("Password length")
        self.length_input.returnPressed.connect(self.generate)
        length_label = QLabel("&Password length")
        length_label.setBuddy(self.length_input)
        length_row = QFormLayout()
        length_row.addRow(length_label, self.length_input)
        panel.addLayout(length_row)

        group_box = QGroupBox("Character groups")
        group_layout = QGridLayout(group_box)
        self.groups = {}
        for index, (key, label) in enumerate(GROUPS):
            checkbox = QCheckBox(label)
            checkbox.setChecked(True)
            group_layout.addWidget(checkbox, index // 2, index % 2)
            self.groups[key] = checkbox
        panel.addWidget(group_box)

        self.output = PasswordOutput()
        self.output.setAccessibleName("Generated password")
        self.output.setReadOnly(True)
        self.output.setEchoMode(QLineEdit.EchoMode.Password)
        self.output.copy_requested.connect(self._copy_selection)
        panel.addWidget(QLabel("Generated password"))
        panel.addWidget(self.output)

        self.show_password = QCheckBox("Show password")
        self.show_password.toggled.connect(self._update_output)
        panel.addWidget(self.show_password)

        actions = QHBoxLayout()
        self.generate_button = QPushButton("Generate")
        self.generate_button.clicked.connect(self.generate)
        self.copy_button = QPushButton("Copy to Clipboard")
        self.copy_button.clicked.connect(self.copy)
        self.copy_button.setEnabled(False)
        actions.addWidget(self.generate_button)
        actions.addWidget(self.copy_button)
        actions.addStretch()
        panel.addLayout(actions)

        self.status = QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        self.status.setMinimumHeight(2 * self.status.fontMetrics().lineSpacing())
        panel.addWidget(self.status)
        self.length_input.setFocus()

    def _set_status(self, message: str, *, is_error: bool = False):
        self.status.setText(message)
        announcement = QAccessibleAnnouncementEvent(self.status, message)
        if is_error:
            announcement.setPoliteness(QAccessible.AnnouncementPoliteness.Assertive)
        QAccessible.updateAccessibility(announcement)

    def _update_output(self):
        if self.show_password.isChecked():
            self.output.setEchoMode(QLineEdit.EchoMode.Normal)
            self.output.setText(self._password)
        else:
            self.output.setText("*" * len(self._password))
            self.output.setEchoMode(QLineEdit.EchoMode.Password)

    def generate(self):
        self._password = ""
        self.copy_button.setEnabled(False)
        self.show_password.setChecked(False)
        self._update_output()

        try:
            length = parse_length(self.length_input.text())
        except ValueError as error:
            self.length_input.setFocus()
            self._set_status(str(error), is_error=True)
            return

        try:
            options = {key: checkbox.isChecked() for key, checkbox in self.groups.items()}
            self._password = generate_password(length, **options)
        except ValueError as error:
            self._set_status(str(error), is_error=True)
            return
        except (OSError, NotImplementedError):
            self._set_status("Secure random source unavailable. Try again.", is_error=True)
            return

        self._update_output()
        self.copy_button.setEnabled(True)
        self._set_status("Password generated.")

    def copy(self):
        if self._password:
            self._copy_text(self._password, "Password copied.")

    def _copy_selection(self):
        if self.show_password.isChecked():
            selected = self.output.selectedText()
            if selected:
                self._copy_text(selected, "Selected text copied.")
        elif self._password:
            self._set_status("Use Copy to Clipboard for the password.")

    def _write_clipboard(self, text: str) -> bool:
        clipboard = QApplication.clipboard()
        clipboard.setText(text)
        return clipboard.text() == text

    def _copy_text(self, text: str, success_message: str):
        if QApplication.platformName() == "xcb":
            if copy_to_x11(text):
                self._set_status(success_message)
                return
            success_message = "Copied. Keep the app open until you paste."
        if self._write_clipboard(text):
            self._set_status(success_message)
        else:
            self._set_status("Clipboard unavailable. Try again.", is_error=True)


def main():
    app = QApplication([])
    window = QtPasswordGenerator()
    window.show()
    app.exec()
