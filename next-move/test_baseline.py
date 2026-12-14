import unittest

from baseline import replay


class ReplayTest(unittest.TestCase):
    def test_first_cut_after_a_hold(self):
        rates = [("Mar", 500), ("Apr", 500), ("Jun", 475), ("Jul", 450)]
        self.assertEqual(list(replay(rates)), [
            ("Apr", "Jun", "hold", "cut"),
            ("Jun", "Jul", "cut", "cut"),
        ])

    def test_smaller_hike_is_still_a_hike(self):
        rates = [("Jul", 250), ("Sep", 325), ("Oct", 375)]
        self.assertEqual(list(replay(rates)), [("Sep", "Oct", "hike", "hike")])
