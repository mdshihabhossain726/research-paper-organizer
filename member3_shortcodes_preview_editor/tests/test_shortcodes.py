import unittest

import shortcodes
from editor_assist import CURSOR, SNIPPETS, SNIPPET_GROUPS


def web(text):
    return shortcodes.render(text, "web").html


class ShortcodeTests(unittest.TestCase):
    def test_boxes(self):
        for name in ("note", "tip", "warning", "abstract"):
            self.assertIn(f"sc-{name}", web(f"[{name}]hello[/{name}]"))
        self.assertIn("Term", web("[definition]Term | meaning[/definition]"))

    def test_compare(self):
        html = web("[compare]\nA\n- x\n|||\nB\n- y\n[/compare]")
        self.assertIn("sc-compare", html)

    def test_inline(self):
        self.assertIn("<mark>hi</mark>", web("[highlight]hi[/highlight]"))
        self.assertIn("<sup>2</sup>", web("x[sup]2[/sup]"))
        self.assertIn("<sub>i</sub>", web("x[sub]i[/sub]"))
        self.assertIn("mf", web("[m]a/b[/m]"))

    def test_toc_and_pagebreak(self):
        html = web("[toc]\n\n# One\n\n## Two\n")
        self.assertIn("One", html)
        self.assertIn('href="#one"', html)
        self.assertIn("sc-pagebreak", web("[pagebreak]"))

    def test_code_stays_literal(self):
        html = web("`[note]x[/note]`\n\n```\n[graph]\n```")
        self.assertNotIn("sc-note", html)

    def test_unknown_and_unclosed_stay_literal(self):
        self.assertIn("[note]", web("[note]never closed"))
        self.assertIn("[foo]", web("[foo]bar[/foo]"))

    def test_script_removed(self):
        self.assertNotIn("<script", web("<script>alert(1)</script>"))

    def test_docx_target(self):
        r = shortcodes.render('[graph type=bar]\nA: 1\n[/graph]\n\n[compare]\nA\n|||\nB\n[/compare]', "docx")
        self.assertEqual(len(r.diagrams), 1)
        self.assertIn("<table", r.html)
        self.assertNotIn("SCPH", r.html)


class LineMarkTests(unittest.TestCase):
    def test_markers_only_at_top_level_blocks(self):
        src = "# A\n\ntext\n\n- a\n- b\n\n[note]\nx\n\ny\n[/note]\n\n```\n\ncode\n```\n\nend"
        html = shortcodes.render(src, "web", True).html
        lines = [int(n) for n in __import__("re").findall(r'data-l="(\d+)"', html)]
        self.assertEqual(lines, [0, 2, 7, 13, 18])
        self.assertEqual(html.count("<ul>"), 1)          # list is not split
        self.assertNotIn("srcln", shortcodes.render(src, "web").html)


class SnippetTests(unittest.TestCase):
    def test_one_cursor_marker_each(self):
        for key, (_desc, text) in SNIPPETS.items():
            self.assertEqual(text.count(CURSOR), 1, key)

    def test_groups_reference_real_snippets(self):
        for _title, keys in SNIPPET_GROUPS:
            for key in keys:
                self.assertIn(key, SNIPPETS)

    def test_snippets_render_without_error(self):
        for key, (_d, text) in SNIPPETS.items():
            sample = text.replace(CURSOR, "")
            if key in ("h1", "h2", "h3", "image", "link"):
                continue
            self.assertNotIn("sc-error", web(sample), key)


if __name__ == "__main__":
    unittest.main()
