import unittest

from preview import render_markdown_html as render


class PreviewTests(unittest.TestCase):
    def test_heading_bold_italic(self):
        html = render("# Title\n\n**b** and *i*")
        self.assertIn("Title</h1>", html)
        self.assertIn("<strong>b</strong>", html)
        self.assertIn("<em>i</em>", html)

    def test_list_table_code(self):
        self.assertIn("<li>one</li>", render("- one\n- two"))
        self.assertIn("<table>", render("| A | B |\n|---|---|\n| 1 | 2 |"))
        self.assertIn("<code", render("```\nprint(1)\n```"))

    def test_flow_shortcode(self):
        html = render("[flow]Collect<br>Analyze<br>Report[/flow]")
        for step in ("Collect", "Analyze", "Report"):
            self.assertIn(step, html)
        self.assertEqual(html.count("↓"), 2)

    def test_math_fraction(self):
        html = render("[math]E = mc/2[/math]")
        self.assertIn("mc", html)
        self.assertIn("mf-n", html)

    def test_math_without_fraction(self):
        self.assertIn("x + y", render("[math]x + y[/math]"))

    def test_shortcode_case_insensitive(self):
        self.assertIn("↓", render("[FLOW]a<br>b[/FLOW]"))

    def test_image_tag(self):
        self.assertIn('src="images/a.png"', render("![cap](images/a.png)"))

    def test_scripts_are_removed(self):
        html = render("hello <script>alert(1)</script> world")
        self.assertNotIn("<script", html.lower())

    def test_empty(self):
        self.assertEqual(render("").strip(), "")


if __name__ == "__main__":
    unittest.main()
