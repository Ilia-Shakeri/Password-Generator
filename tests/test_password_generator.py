import itertools
import string
import unittest
from unittest.mock import patch

from password_generator import MAX_LENGTH, MIN_LENGTH, generate_password, parse_length


class PasswordGeneratorTests(unittest.TestCase):
    def test_parse_length_accepts_whole_numbers_in_range(self):
        for text, expected in (("1", 1), (" 00020 ", 20), ("100", 100)):
            with self.subTest(text=text):
                self.assertEqual(parse_length(text), expected)

    def test_parse_length_rejects_bad_or_oversized_input(self):
        for text in ("", " ", "0", "-1", "1.0", "1e2", "101", "１", "9" * 5000):
            with self.subTest(text=text[:12]):
                with self.assertRaisesRegex(ValueError, "whole number from 1 to 100"):
                    parse_length(text)

    def test_every_nonempty_group_combination(self):
        groups = {
            "lowercase": string.ascii_lowercase,
            "uppercase": string.ascii_uppercase,
            "digits": string.digits,
            "symbols": string.punctuation,
        }
        for count in range(1, len(groups) + 1):
            for selected in itertools.combinations(groups, count):
                for length in (count, 20, MAX_LENGTH):
                    with self.subTest(selected=selected, length=length):
                        options = dict.fromkeys(selected, True)
                        password = generate_password(length, **options)
                        allowed = set().union(*(groups[name] for name in selected))
                        self.assertEqual(len(password), length)
                        self.assertTrue(set(password) <= allowed)
                        for name in selected:
                            self.assertFalse(set(password).isdisjoint(groups[name]))

    def test_invalid_lengths(self):
        for length in (-1, MIN_LENGTH - 1, MAX_LENGTH + 1, 10**100, "8", 8.0, True, None):
            with self.subTest(length=length), self.assertRaisesRegex(ValueError, "whole number"):
                generate_password(length, lowercase=True)

    def test_no_groups(self):
        with self.assertRaisesRegex(ValueError, "Pick at least one"):
            generate_password(20)

    def test_fewer_slots_than_groups(self):
        with self.assertRaisesRegex(ValueError, "at least 2 characters"):
            generate_password(1, lowercase=True, symbols=True)

    def test_draw_missing_a_group_is_retried(self):
        with patch("password_generator.core.secrets.choice", side_effect="aa0b") as choice:
            self.assertEqual(generate_password(2, lowercase=True, digits=True), "0b")
        self.assertEqual(choice.call_count, 4)
        for call in choice.call_args_list:
            self.assertEqual(call.args, (string.ascii_lowercase + string.digits,))
