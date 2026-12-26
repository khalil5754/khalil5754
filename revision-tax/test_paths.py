import unittest
from contextlib import redirect_stdout
from io import StringIO

from ranking import gaps, report_paths
from replay import replay, revision_paths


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
