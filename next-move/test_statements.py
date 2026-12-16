import unittest

from statements import extract


class StatementTest(unittest.TestCase):
    body = """<p>Latest news</p><div class="post-content">
              <p>The <em>overnight rate</em> is 1&nbsp;percent.</p>
              <p>Growth &amp; inflation slowed.</p>"""

    def test_exclude_navigation_schedule_and_related_news(self):
        for note in ("<h2>Information notes</h2>", "<h2>Information note:</h2>",
                     "<p><strong>Information note</strong></p>",
                     "<h2>&#8203;Information note</h2>"):
            with self.subTest(note=note):
                html = self.body + note + "<p>Schedule</p></div><p>Later news</p>"
                self.assertEqual(extract(html), "The overnight rate is 1 percent.\n\n"
                                                "Growth & inflation slowed.")

    def test_note_outside_article_cannot_end_statement(self):
        with self.assertRaisesRegex(ValueError, "Missing"):
            extract(self.body + "</div><h2>Information note</h2>")

    def test_unrelated_article(self):
        with self.assertRaisesRegex(ValueError, "opening"):
            extract(self.body.replace("overnight rate", "weather") + "<h2>Information note</h2>")
