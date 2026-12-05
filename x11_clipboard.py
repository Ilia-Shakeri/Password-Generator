"""Hand X11 clipboard ownership to a process that can outlive the app."""

import subprocess


def copy_to_x11(text: str, display: str | None = None) -> bool:
    command = ["xclip", "-selection", "clipboard", "-in"]
    if display:
        command.extend(["-display", display])
    try:
        subprocess.run(
            command, input=text.encode("utf-8"), stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, start_new_session=True, check=True, timeout=2,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return True
