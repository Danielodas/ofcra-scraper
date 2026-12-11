import os
import re


def clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def to_int(text: str) -> int:
    """Parse a table cell into an int. Empty cells, "-", "N/A"... give 0.
    Thousands separators such as "1,234" are handled."""
    cleaned = re.sub(r"[,\s]", "", text or "")
    match = re.search(r"-?\d+", cleaned)
    return int(match.group()) if match else 0


def normalize_name(name: str) -> str:
    """Case-insensitive, whitespace-insensitive form used to compare player names."""
    return name.strip().casefold()