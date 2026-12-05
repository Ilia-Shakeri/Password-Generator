"""Password rules shared by the desktop app and its tests."""

import secrets
import string

MIN_LENGTH = 1
MAX_LENGTH = 100
DEFAULT_LENGTH = 20
GROUPS = (
    ("lowercase", "Lowercase"),
    ("uppercase", "Uppercase"),
    ("digits", "Digits"),
    ("symbols", "Symbols"),
)
_LENGTH_ERROR = f"Enter a whole number from {MIN_LENGTH} to {MAX_LENGTH}."


def parse_length(text: str) -> int:
    """Read the length from an editable field without converting oversized input."""
    digits = text.strip().lstrip("0")
    if len(digits) <= len(str(MAX_LENGTH)) and digits.isascii() and digits.isdecimal():
        length = int(digits)
        if MIN_LENGTH <= length <= MAX_LENGTH:
            return length
    raise ValueError(_LENGTH_ERROR)


def generate_password(
    length: int,
    *,
    lowercase: bool = False,
    uppercase: bool = False,
    digits: bool = False,
    symbols: bool = False,
) -> str:
    """Draw a password of the given length with every selected group present."""
    if type(length) is not int or not MIN_LENGTH <= length <= MAX_LENGTH:
        raise ValueError(_LENGTH_ERROR)

    options = (
        (lowercase, string.ascii_lowercase),
        (uppercase, string.ascii_uppercase),
        (digits, string.digits),
        (symbols, string.punctuation),
    )
    groups = [characters for enabled, characters in options if enabled]
    if not groups:
        raise ValueError("Pick at least one character group.")
    if length < len(groups):
        raise ValueError(f"Use at least {len(groups)} characters for these groups.")

    alphabet = "".join(groups)
    while True:
        # Reject incomplete draws to keep all valid passwords equally likely.
        password = "".join(secrets.choice(alphabet) for _ in range(length))
        drawn_characters = set(password)
        if all(not drawn_characters.isdisjoint(group) for group in groups):
            return password
