"""How much onboard delay can the existing hold decisions afford?"""

from fractions import Fraction
from math import ceil
from typing import NamedTuple

from boarding import departure
from downstream import connections, extra_wait, select
from service_days import snapshots


class Impact(NamedTuple):
    transfer_gain: Fraction
    later_cost: Fraction
    delay: Fraction

    def net(self, onboard):
        """Expected passenger-seconds saved relative to leaving on time."""
        if onboard < 0:
            raise ValueError("Passenger count cannot be negative")
        return self.transfer_gain - self.later_cost - onboard * self.delay


def expected(hold, later_gaps=None):
    """Split five arrivals per minute evenly across the supplied stop intervals."""
    _, wait, before, after = hold
    gaps = [(before, after)] if later_gaps is None else list(later_gaps)
    if not gaps:
        raise ValueError("Need at least one later stop")
    rate = Fraction(5, len(gaps))
    gain = cost = elapsed = 0
    for error, probability in ((0, Fraction(3, 5)), (20, Fraction(2, 5))):
        delay, caught = departure(wait + error, boarding=3, deadline="finish")
        if caught:
            gain += probability * 2 * (after - delay)
        cost += probability * sum(extra_wait(a, b, delay, rate) for a, b in gaps)
        elapsed += probability * delay
    return Impact(gain, cost, elapsed)


def last_profitable_load(impacts):
    """Largest common whole passenger count with a strictly positive total."""
    budget = delay = Fraction(0)
    for item in impacts:
        budget += item.net(0)
        delay += item.delay
    if budget <= 0:
        return None
    return ceil(budget / delay) - 1


def evaluate_load(arrivals, departures, rate, onboard):
    # Both original lists assume 30 aboard. The extra check can only cancel
    # a planned hold. It counts later stops regardless of the original rule.
    holds = select(connections(arrivals, departures), buffer=15, per_minute=rate)
    impacts = [expected(hold) for hold in holds]
    fixed = [item.net(onboard) for item in impacts]
    kept = [value for value in fixed if value > 0]
    return (last_profitable_load(impacts), len(fixed), float(sum(fixed) / 60),
            len(kept), float(sum(kept) / 60))


if __name__ == "__main__":
    print("Date / later arrivals per minute used to select holds / last profitable load"
          " / aboard / fixed holds and"
          " minutes saved / holds and minutes saved after checking load")
    for day, times in snapshots().items():
        for rate in (0, 5):
            for n in (30, 35, 40):
                limit, count, fixed, kept, saved = evaluate_load(**times, rate=rate, onboard=n)
                print(day, rate, limit, n, count, round(fixed, 2), kept, round(saved, 2))
