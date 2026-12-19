import json
from pathlib import Path

from .models import Mission

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"
DEFAULT_FILENAME = "missions.json"


def export_json(missions: list[Mission], filename: str = DEFAULT_FILENAME) -> Path:
    """Write all missions (with their players) to output/<filename> and return its path."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    target = OUTPUT_DIR / filename
    with open(target, "w", encoding="utf-8") as f:
        json.dump([m.to_dict() for m in missions], f, indent=2, ensure_ascii=False)
    return target