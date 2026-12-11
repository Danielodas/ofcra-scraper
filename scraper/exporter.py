import json
from pathlib import Path

from .models import Mission


def export_json(missions: list[Mission], path: str = "output/missions.json") -> Path:
    """Write all missions (with their players) to a JSON file and return its path."""
    data = [m.to_dict() for m in missions]
    target = Path(path)
    with open(target, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return target