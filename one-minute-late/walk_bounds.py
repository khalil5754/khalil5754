"""Choose a deadline knowing the mean and range of the walk, not its shape."""

from fractions import Fraction

from dispatch import deadlines, decisions, payoff


def worst(curve, average=8):
    """Minimum expected saving and a pair of offsets that attains it."""
    if not isinstance(average, int) or not 0 <= average < len(curve):
        raise ValueError("Use a whole-second mean within the walk range")
    # Mass and mean give two linear constraints. An extreme distribution
    # has at most two positive weights. Include the point mass at the mean.
    result = (curve[average], average, average)
    for a in range(average):
        for b in range(average + 1, len(curve)):
            weight = Fraction(b - average, b - a)
            result = min(result, (weight * curve[a] + (1 - weight) * curve[b], a, b))
    return result


def policies(cases):
    for key, hold, scores in cases:
        curves = [[payoff(hold, d, hold[1] + t) for t in range(21)] for d in range(28)]
        # Commit to a single deadline for both riders before their walk is known.
        floors = [worst(curve)[0] for curve in curves]
        safe = floors.index(max(floors))  # Prefer the shortest wait on a tie.
        early, full, game, grace = deadlines(hold, scores)
        restricted = max((0, early, full), key=floors.__getitem__)
        yield key, {name: (d, curves[d], floors[d])
                    for name, d in (("Game", game), ("Grace", grace),
                                    ("Restricted", restricted), ("Maximin", safe))}


def summary(rows, name):
    choices = [policy[name] for _, policy in rows]
    totals = [sum(values) for values in zip(*(curve for _, curve, _ in choices))]
    original = (3 * totals[0] + 2 * totals[20]) / 5
    # A common distribution minimizes the sum. Separate distributions
    # can minimize each trip individually, giving a weaker guarantee.
    common, a, b = worst(totals)
    separate = sum(floor for _, _, floor in choices)
    return sum(d > 0 for d, _, _ in choices), original, common, separate, a, b


if __name__ == "__main__":
    rows = list(policies(decisions()))
    print(len(rows), "cases, passenger-minutes saved versus leaving on time")
    print("Rule / holds / original / worst shared / worst separate / shared offsets from 3:00")
    for name in ("Game", "Grace", "Restricted", "Maximin"):
        count, original, common, separate, a, b = summary(rows, name)
        print(name, count, *(round(float(v / 60), 2) for v in (original, common, separate)), a, b)
