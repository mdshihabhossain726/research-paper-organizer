import unittest

import diagrams
import geometry


def build(name, attrs="", body=""):
    """Call a diagram function like the shortcode engine does: [name attrs]body[/name]."""
    opts, _positional = diagrams.parse_options(attrs)
    module = geometry if name in ("circle", "angle", "triangle", "shape") else diagrams
    return getattr(module, name)(opts, body)


class DiagramTests(unittest.TestCase):
    def test_all_kinds(self):
        cases = [("graph", "type=bar", "A: 1\nB: 2"), ("graph", "type=line", "A: 1\nB: 2"),
                 ("graph", "type=pie", "A: 1\nB: 2"), ("graph", "type=scatter", "1, 2\n2, 3"),
                 ("plot", "x=-3..3", "y = x^2"), ("circle", "radius=5", ""),
                 ("angle", "", "60"), ("triangle", "a=3 b=4 c=5", ""),
                 ("shape", "", "rectangle w=6 h=4")]
        for name, attrs, body in cases:
            diagram = build(name, attrs, body)
            self.assertIn("<svg", diagram.svg, (name, attrs))
            self.assertTrue(diagram.caption)

    def test_errors_are_friendly(self):
        with self.assertRaises(diagrams.DiagramError):
            build("plot", "", "y = __import__('os')")
        with self.assertRaises(diagrams.DiagramError):
            build("triangle", "a=1 b=1 c=9")
        with self.assertRaises(diagrams.DiagramError):
            build("graph", "type=bar", "nonsense")

    def test_plot_formula_is_safe(self):
        for bad in ("y = open('x')", "y = x.__class__", "y = [1]"):
            with self.assertRaises(diagrams.DiagramError):
                build("plot", "", bad)

    def test_nice_ticks(self):
        ticks = diagrams.nice_ticks(0, 97)
        self.assertLessEqual(ticks[0], 0)
        self.assertGreaterEqual(ticks[-1], 97)


if __name__ == "__main__":
    unittest.main()
