import unittest
from itertools import combinations, product
from math import exp
from statistics import mean

from early_exit import sweep
from queues import replay


class EarlyExitTest(unittest.TestCase):
    def test_every_trip_against_individual_riders(self):
        gaps = [(4, 12)] * 5
        delays = [2, 2, 2, 1, 0]

        def total(phases, profile, trip):
            # Each rider starts on the next bus unless they get a place.
            riding = [0, 1, 2]
            seconds = sum(profile[:3])
            for i, phase in enumerate(phases):
                riding = [d for d in riding if d > i]
                for k, t in enumerate(range(phase - 4, 12, 3)):
                    dest = trip[1] if trip and trip[0] == i and k == 0 else 4
                    if t < profile[i] and len(riding) < cap:
                        riding.append(dest)
                        seconds += profile[dest]
                    else:
                        seconds += 12
            return seconds

        for cap in (3, 4, 8):
            base, scores = sweep(gaps, delays, capacity=cap, aboard=3, farr=4, spacing=3)
            self.assertEqual(set(scores), set(combinations(range(4), 2)))
            scores[None] = base
            for trip, saved in scores.items():
                direct = mean(total(p, [0]*5, trip) - total(p, delays, trip)
                              for p in product(range(3), repeat=4))
                self.assertAlmostEqual(saved, direct)

    def test_random_arrivals_need_a_rider_at_both_stops_for_reuse(self):
        # One place, one original exit at stop 0. The tagged rider
        # pays the remaining delay even if nobody takes their place.
        gaps = [(2, 10)] * 3
        delays = [2, 1, 0]
        args = dict(capacity=1, aboard=1, farr=2, spacing=2)
        base, scores = sweep(gaps, delays, True, **args)
        self.assertAlmostEqual(base, replay(gaps, delays, group=1, **args).seconds)
        on_time = 10 * (1 - exp(-1))**2
        held = (1 - exp(-2)) * (10 * (1 - exp(-1.5)) - 1)
        self.assertAlmostEqual(scores[0, 1] - base, held - on_time)

    def test_no_delay_and_unsupported_schedules(self):
        gaps = [(4, 12)] * 4
        args = dict(capacity=3, aboard=2, farr=3, spacing=3)
        base, scores = sweep(gaps, [0]*4, **args)
        self.assertEqual({base, *scores.values()}, {0})
        with self.assertRaises(ValueError):
            sweep(gaps, [2]*4, **args)
        with self.assertRaises(ValueError):
            sweep([(4, 11)] + gaps[1:], [2, 2, 1, 0], **args)
