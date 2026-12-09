import os
import tempfile
import unittest

from images import import_image, markdown_for_image, resolve_image_path, is_image_file


class ImageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.src_dir = os.path.join(self.tmp.name, "src")
        self.base = os.path.join(self.tmp.name, "app")
        os.makedirs(self.src_dir)
        os.makedirs(self.base)

    def tearDown(self):
        self.tmp.cleanup()

    def _file(self, name, data=b"png-bytes"):
        path = os.path.join(self.src_dir, name)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def test_copies_into_images_folder(self):
        rel = import_image(self._file("pic.png"), self.base)
        self.assertEqual(rel, "images/pic.png")
        self.assertTrue(os.path.isfile(os.path.join(self.base, "images", "pic.png")))

    def test_same_file_twice_reuses_copy(self):
        src = self._file("pic.png")
        self.assertEqual(import_image(src, self.base), import_image(src, self.base))

    def test_different_file_same_name_not_overwritten(self):
        first = import_image(self._file("pic.png", b"one"), self.base)
        os.remove(os.path.join(self.src_dir, "pic.png"))
        second = import_image(self._file("pic.png", b"two!"), self.base)
        self.assertNotEqual(first, second)
        self.assertEqual(second, "images/pic_1.png")

    def test_unsafe_names_are_cleaned(self):
        rel = import_image(self._file("my photo (1) [x].JPG"), self.base)
        self.assertRegex(rel, r"^images/[A-Za-z0-9._-]+\.jpg$")

    def test_unicode_name(self):
        rel = import_image(self._file("ছবি.png"), self.base)
        self.assertEqual(rel, "images/image.png")

    def test_rejects_unsupported_type(self):
        with self.assertRaises(ValueError):
            import_image(self._file("doc.pdf"), self.base)

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            import_image(os.path.join(self.src_dir, "nope.png"), self.base)

    def test_markdown_and_paths(self):
        self.assertEqual(markdown_for_image("images/my_pic.png"), "![my pic](images/my_pic.png)")
        self.assertEqual(markdown_for_image("images/a.png", "Alt [x]"), "![Alt (x)](images/a.png)")
        self.assertTrue(resolve_image_path("images/a.png", self.base).endswith(os.path.join("images", "a.png")))
        self.assertTrue(is_image_file("X.PNG"))
        self.assertFalse(is_image_file("x.txt"))


if __name__ == "__main__":
    unittest.main()
