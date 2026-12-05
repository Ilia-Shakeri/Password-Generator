"""Tk desktop app for generating and copying passwords."""

import subprocess
import tkinter as tk
from tkinter import ttk

from password_generator import MAX_LENGTH, MIN_LENGTH, generate_password

DEFAULT_LENGTH = 20
GROUPS = (
    ("lowercase", "Lowercase"),
    ("uppercase", "Uppercase"),
    ("digits", "Digits"),
    ("symbols", "Symbols"),
)


class PasswordGeneratorApp:
    def __init__(self, window: tk.Tk):
        self.window = window
        self._on_x11 = window.tk.call("tk", "windowingsystem") == "x11"
        self.window.title("Password Generator")
        self.window.columnconfigure(0, weight=1)

        self.length = tk.StringVar(window, value=str(DEFAULT_LENGTH))
        self.groups = {key: tk.BooleanVar(window, value=True) for key, _ in GROUPS}
        self.password = tk.StringVar(window)
        self.show_password = tk.BooleanVar(window)
        self.status = tk.StringVar(window)

        panel = ttk.Frame(window, padding=16)
        panel.grid(sticky="nsew")
        panel.columnconfigure(1, weight=1)

        ttk.Label(panel, text="Password length").grid(row=0, column=0, sticky="w")
        self.length_input = ttk.Spinbox(
            panel, from_=MIN_LENGTH, to=MAX_LENGTH, width=5, textvariable=self.length,
        )
        self.length_input.grid(row=0, column=1, padx=(8, 0), sticky="w")
        self.length_input.bind("<Return>", self._generate_from_length)
        self.length_input.bind("<KP_Enter>", self._generate_from_length)

        group_panel = ttk.LabelFrame(panel, text="Character groups", padding=(8, 4))
        group_panel.grid(row=1, columnspan=2, pady=12, sticky="ew")
        group_panel.columnconfigure((0, 1), weight=1)
        for index, (key, label) in enumerate(GROUPS):
            ttk.Checkbutton(group_panel, text=label, variable=self.groups[key]).grid(
                row=index // 2, column=index % 2, padx=4, pady=4, sticky="w",
            )

        ttk.Label(panel, text="Generated password").grid(row=2, columnspan=2, sticky="w")
        self.output = ttk.Entry(
            panel, textvariable=self.password, state="readonly", show="*", exportselection=False,
        )
        self.output.grid(row=3, columnspan=2, pady=(4, 8), sticky="ew")
        self.output.bind("<<Copy>>", self._copy_from_output)
        self.output.bind("<<Cut>>", lambda _event: "break")
        ttk.Checkbutton(
            panel, text="Show password", variable=self.show_password, command=self._toggle_visibility,
        ).grid(row=4, columnspan=2, pady=(0, 12), sticky="w")

        actions = ttk.Frame(panel)
        actions.grid(row=5, columnspan=2, sticky="ew")
        self.generate_button = ttk.Button(actions, text="Generate", command=self.generate)
        self.generate_button.grid(row=0, column=0, padx=(0, 8), sticky="w")
        self.copy_button = ttk.Button(actions, text="Copy to Clipboard", command=self.copy)
        self.copy_button.grid(row=0, column=1, sticky="w")
        self.copy_button.state(["disabled"])

        ttk.Label(panel, textvariable=self.status, width=44).grid(
            row=6, columnspan=2, pady=(8, 0), sticky="ew",
        )
        self.length_input.focus_set()
        self.window.update_idletasks()
        self.window.minsize(self.window.winfo_reqwidth(), self.window.winfo_reqheight())

    def _generate_from_length(self, _event):
        self.generate()
        return "break"

    def _toggle_visibility(self):
        self.output.configure(show="" if self.show_password.get() else "*")

    def _copy_from_output(self, _event):
        if self.show_password.get():
            if self.output.selection_present():
                start = self.output.index("sel.first")
                end = self.output.index("sel.last")
                self._copy_text(self.password.get()[start:end], "Selected text copied.")
        elif self.password.get():
            self.status.set("Use Copy to Clipboard for the password.")
        return "break"

    def generate(self):
        self.password.set("")
        self.copy_button.state(["disabled"])
        self.show_password.set(False)
        self._toggle_visibility()

        length_text = self.length.get().strip().lstrip("0")
        length = 0
        if len(length_text) <= len(str(MAX_LENGTH)) and length_text.isascii() and length_text.isdecimal():
            length = int(length_text)
        if not MIN_LENGTH <= length <= MAX_LENGTH:
            self.status.set(f"Enter a whole number from {MIN_LENGTH} to {MAX_LENGTH}.")
            self.length_input.focus_set()
            return

        options = {key: enabled.get() for key, enabled in self.groups.items()}
        try:
            password = generate_password(length, **options)
        except ValueError as error:
            self.status.set(str(error))
            return
        except (OSError, NotImplementedError):
            self.status.set("Secure random source unavailable. Try again.")
            return

        self.password.set(password)
        self.copy_button.state(["!disabled"])
        self.status.set("Password generated.")

    def copy(self):
        self._copy_text(self.password.get(), "Password copied.")

    def _copy_text(self, text: str, success_message: str):
        if not text:
            return
        if self._on_x11:
            try:
                subprocess.run(
                    ["xclip", "-display", self.window.winfo_screen(), "-selection", "clipboard", "-in"],
                    input=text.encode("utf-8"), stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, start_new_session=True, check=True, timeout=2,
                )
            except (OSError, subprocess.SubprocessError):
                success_message = "Copied. Keep the app open until you paste."
            else:
                self.status.set(success_message)
                return
        try:
            self.window.clipboard_clear()
            self.window.clipboard_append(text)
        except tk.TclError:
            self.status.set("Clipboard unavailable. Try again.")
            return
        self.status.set(success_message)


def main():
    try:
        window = tk.Tk()
    except tk.TclError:
        raise SystemExit("Could not open the app. Start it in a desktop session.") from None
    PasswordGeneratorApp(window)
    window.mainloop()
