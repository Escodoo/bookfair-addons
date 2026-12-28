# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import re


def normalize_isbn(value):
    """Keep only digits and a final X: "978-85-333-0227-3" -> "9788533302273"."""
    if not value:
        return value
    return re.sub(r"[^0-9X]", "", value.upper())


def is_valid_isbn(value):
    if len(value) == 10 and re.fullmatch(r"[0-9]{9}[0-9X]", value):
        digits = [10 if char == "X" else int(char) for char in value]
        return sum((10 - pos) * digit for pos, digit in enumerate(digits)) % 11 == 0
    if len(value) == 13 and value.isdigit():
        total = sum(int(char) * (3 if pos % 2 else 1) for pos, char in enumerate(value))
        return total % 10 == 0
    return False
