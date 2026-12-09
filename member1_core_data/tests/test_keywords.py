import unittest

from keywords import extract_keywords, keywords_from_string, keywords_to_string

SAMPLE = """# Machine Learning in Healthcare
Machine learning models help doctors. Machine learning needs data; dataset quality matters.
Bias in the dataset causes unfair results. Healthcare data privacy is important.
"""


class KeywordTests(unittest.TestCase):
    def test_finds_main_topic_first(self):
        result = extract_keywords(SAMPLE)
        self.assertEqual(result[0], "machine learning")
        self.assertIn("healthcare", result)

    def test_top_n_limit(self):
        self.assertLessEqual(len(extract_keywords(SAMPLE, top_n=3)), 3)
        self.assertEqual(extract_keywords(SAMPLE, top_n=0), [])

    def test_empty_and_whitespace(self):
        self.assertEqual(extract_keywords(""), [])
        self.assertEqual(extract_keywords("   \n "), [])
        self.assertEqual(extract_keywords(None), [])

    def test_only_stopwords(self):
        self.assertEqual(extract_keywords("the and of to in it is"), [])

    def test_ignores_markdown_code_links_and_shortcodes(self):
        text = ("Neural networks everywhere. Neural networks again.\n```\nsecretcode secretcode secretcode\n```\n"
                "![figure](images/secretimage.png) [flow]alpha<br>beta[/flow] https://secret.example.com/x "
                "`inlinecode` [link text](https://hidden.example)")
        result = " ".join(extract_keywords(text, top_n=20))
        for word in ("secretcode", "secretimage", "flow", "example", "inlinecode", "hidden"):
            self.assertNotIn(word, result)
        self.assertIn("neural networks", result)

    def test_case_insensitive(self):
        result = extract_keywords("Python python PYTHON Rust")
        self.assertEqual(result[0], "python")

    def test_heading_words_get_a_boost(self):
        text = "# Quantum\nsomething apples apples bananas\n"
        self.assertEqual(extract_keywords(text, top_n=1), ["quantum"])

    def test_no_phrase_across_two_headings(self):
        text = "# Healthcare\n\n## Training pipeline\n\nhealthcare training pipeline healthcare"
        self.assertNotIn("healthcare training", extract_keywords(text, top_n=20))

    def test_short_words_dropped(self):
        self.assertNotIn("ai", extract_keywords("ai ai ai ai models models"))

    def test_string_round_trip(self):
        self.assertEqual(keywords_to_string(["a", "b c"]), "a, b c")
        self.assertEqual(keywords_from_string("a, b c ,, A"), ["a", "b c"])
        self.assertEqual(keywords_from_string(None), [])


if __name__ == "__main__":
    unittest.main()
