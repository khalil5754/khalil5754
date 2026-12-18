import unittest

from kipling import penalty, seconds


class TransferTest(unittest.TestCase):
    def test_exact_connection_and_one_second_miss(self):
        self.assertEqual(penalty(0, [180, 780], 180, 0), 0)
        self.assertEqual(penalty(0, [180, 780], 180, 1), 600)

    def test_overnight(self):
        a = seconds("26:16:15")
        self.assertGreater(a, seconds("23:59:59"))
        self.assertIsNone(penalty(a, [seconds("26:20:00")], 180, 60))
        with self.assertRaises(ValueError):
            penalty(a, [seconds("26:20:00")], 240, 60)

    def test_delay_can_skip_two_departures(self):
        self.assertEqual(penalty(60, [180, 240, 480], 120, 61), 300)
