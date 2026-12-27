import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

from ranking import gaps, report_paths, report_sources
from replay import Line, first_revision_sources, replay, revision_paths


class RevisionPathTest(unittest.TestCase):
    def setUp(self):
        self.months = [f"{2010+i//12}-{i%12+1:02d}" for i in range(65)]
        self.data = {i: {m: 100+j for j, m in enumerate(self.months[:62+i])}
                     for i in range(4)}
        self.data[1][self.months[61]] = 159
        self.data[2][self.months[61]] = 155

    def test_count_only_available_releases_and_match_original_replay(self):
        rows = list(replay(self.data))
        paths = list(revision_paths(self.data, rows))
        self.assertEqual([len(p) for _, p in paths], [4, 3, 2])
        for row, (month, path) in zip(rows, paths):
            self.assertEqual(month, row[1])
            self.assertEqual((path[0], path[-1]), gaps(row))
        self.assertEqual(next(revision_paths(self.data, rows, 1))[1], paths[0][1][:2])
        self.assertNotEqual(paths[0][1][1], paths[0][1][2])

    def test_later_target_revisions_never_change_the_first_path(self):
        def first():
            return next(revision_paths(self.data, replay(self.data)))

        original = first()
        self.data[2][self.months[62]] = 999
        self.data[2][self.months[63]] = 1
        self.assertEqual(first(), original)

    def test_recompute_baseline_on_common_months(self):
        paths = [("2020-01", [1, 2, 3]), ("2020-02", [-5, 4])]
        with redirect_stdout(StringIO()) as output:
            report_paths(paths, horizon=2)
        lines = output.getvalue().splitlines()
        self.assertIn("0 -2 0", lines)
        self.assertIn("0 1 0", lines)
        self.assertIn("2 3 2", lines)

    def test_sources_add_to_first_revision_even_with_later_data(self):
        rows = list(replay(self.data))
        sources = list(first_revision_sources(self.data, rows))
        self.assertEqual(len(sources), len(rows))
        for source, (month, path) in zip(sources, revision_paths(self.data, rows)):
            target, start, end, last, refit = source
            self.assertEqual((target, start, end), (month, *path[:2]))
            self.assertAlmostEqual(last + refit, end - start)
        # Change the answer in the second file and history in the third.
        # With the first score fixed, neither may affect the first comparison.
        self.data[1][self.months[62]] = 999
        self.data[2][self.months[61]] = 1000
        self.assertEqual(next(first_revision_sources(self.data, rows)), sources[0])

    def test_average_both_orders_when_fit_and_input_interact(self):
        for day, level in enumerate((125, 175)):
            self.data[day][self.months[60]] = 100
            self.data[day][self.months[61]] = level
        # Last growth goes from 25 to 75, actual is 50. The old line
        # matches persistence. Doubling its slope gives gaps of -25 and 75.
        with patch("replay.fit", side_effect=[Line(0, 0, 1), Line(0, 0, 2)]):
            row = next(first_revision_sources(self.data, [(0, "target", 50)]))
        self.assertEqual(row, ("target", 0, 75, 50, 25))

    def test_omit_largest_absolute_refit_only_from_scoring(self):
        rows = [("2020-01", 2, -1, 1, -4), ("2020-02", 0, 3, 0, 3),
                ("2021-01", 1, 2, 1, 0)]
        with redirect_stdout(StringIO()) as output:
            report_sources(rows)
        self.assertIn("Without 2020-01 2 0.5 2.5 0.5 1.5", output.getvalue())
        self.assertIn("Without 2020 1 1 2 1 0", output.getvalue())
