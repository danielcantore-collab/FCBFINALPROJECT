import json
from pathlib import Path
from typing import Any, Optional
from uuid import uuid4

BASE_DIR = Path(__file__).resolve().parents[1]


def get_saved_deals_path(base_dir: Optional[Path] = None) -> Path:
    target_dir = base_dir or BASE_DIR
    path = target_dir / "output" / "saved_deals.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def load_saved_deals(base_dir: Optional[Path] = None) -> list[dict[str, Any]]:
    path = get_saved_deals_path(base_dir)
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if isinstance(data, list):
        return [deal for deal in data if isinstance(deal, dict)]
    return []


def save_deal(deal_dict: dict[str, Any], base_dir: Optional[Path] = None) -> None:
    deal_copy = dict(deal_dict)
    if not deal_copy.get("deal_id"):
        deal_copy["deal_id"] = str(uuid4())[:8]
    path = get_saved_deals_path(base_dir)
    deals = load_saved_deals(base_dir)
    deals.append(deal_copy)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(deals, handle, indent=2)
