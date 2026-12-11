import json
from pathlib import Path

PLAYERS_FILE = Path(__file__).resolve().parent.parent / "players.json"


def load_players(path: Path = PLAYERS_FILE) -> list[str]:
    """Load player names from a JSON file: ["Alice", "Bob"] or {"players": [...]}."""
    # utf-8-sig also accepts files saved with a BOM (common with Windows editors)
    with open(path, encoding="utf-8-sig") as f:
        data = json.load(f)

    if isinstance(data, dict):
        data = data.get("players", [])
    if not isinstance(data, list) or not all(isinstance(n, str) for n in data):
        raise ValueError('expected a JSON array of names, e.g. ["Alice", "Bob"]')

    return [n.strip() for n in data if n.strip()]