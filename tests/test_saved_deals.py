import tempfile
import unittest
from pathlib import Path

from utils.saved_deals import load_saved_deals, save_deal


class SavedDealsTests(unittest.TestCase):
    def test_save_and_load_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            base_dir = Path(tmp_dir)
            deal = {"deal_id": "abc123", "deal_size": 500000, "equipment_segment": "Construction"}
            save_deal(deal, base_dir=base_dir)
            stored = load_saved_deals(base_dir=base_dir)
            self.assertEqual(len(stored), 1)
            self.assertEqual(stored[0]["deal_id"], "abc123")


if __name__ == "__main__":
    unittest.main()
