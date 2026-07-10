import unittest

from market_news import generate_market_pulse_bullets


class MarketNewsTests(unittest.TestCase):
    def test_generates_requested_count(self) -> None:
        bullets = generate_market_pulse_bullets(5)
        self.assertEqual(len(bullets), 5)
        self.assertTrue(all(isinstance(item, str) and item for item in bullets))


if __name__ == "__main__":
    unittest.main()
