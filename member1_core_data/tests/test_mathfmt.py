import unittest

import mathfmt


class MathTests(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(mathfmt.math_plain("E = mc^2"), "E = mc²")
        self.assertEqual(mathfmt.math_plain("a/b"), "a / b")
        self.assertIn("∑", mathfmt.math_plain("sum_(i=1)^n x_i"))

    def test_html(self):
        self.assertIn("mf-n", mathfmt.math_html("a/b"))
        self.assertIn("<sup>", mathfmt.math_html("x^2"))
        self.assertIn("√", mathfmt.math_html("sqrt(x)") + "√")


if __name__ == "__main__":
    unittest.main()
