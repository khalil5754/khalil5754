import unittest
from itertools import chain

from occupancy import BANDS, decide


class OccupancyTest(unittest.TestCase):
    def test_bands_cover_every_load_and_preserve_ambiguous_boundary(self):
        loads = list(chain.from_iterable(BANDS.values()))
        self.assertEqual(set(loads), set(range(52)))
        self.assertEqual([n for n in range(52) if loads.count(n) > 1], [15])
        self.assertIn(40, BANDS["Busy"])
        self.assertIn(41, BANDS["Very busy"])

    def test_choose_by_worst_loss_rather_than_number_of_favourable_trips(self):
        table = {0: (5, 1), 1: (1, -6), 2: (2, -2)}
        self.assertEqual(decide(table, table), ("leave", 5))
        self.assertEqual(decide(table, [0, 2]), ("hold", 2))
        self.assertEqual(decide(table, [2]), ("leave", 2))
        self.assertEqual(decide(table, [0]), ("hold", 0))
        self.assertEqual(decide({51: (-1, -2)}, [51]), ("leave", 0))
