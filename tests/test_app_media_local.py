"""Tests for app.media.local - local media adapter."""
import unittest
from app.media.local import LocalMediaAdapter


class LocalMediaAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = LocalMediaAdapter()

    def test_is_available(self):
        self.assertTrue(self.adapter.is_available())

    def test_generate_png(self):
        result = self.adapter.generate("A test poster for a bakery", fmt="png")
        self.assertTrue(result.success)
        self.assertIsNotNone(result.data)
        self.assertTrue(result.data.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(result.content_type, "image/png")
        self.assertIsNone(result.error)

    def test_generate_jpg(self):
        result = self.adapter.generate("A square icon", fmt="jpg")
        self.assertTrue(result.success)
        self.assertTrue(result.data.startswith(b"\xff\xd8\xff"))
        self.assertEqual(result.content_type, "image/jpeg")

    def test_invalid_format(self):
        result = self.adapter.generate("A test", fmt="gif")
        self.assertFalse(result.success)
        self.assertIsNotNone(result.error)

    def test_create_pdf(self):
        result = self.adapter.create_pdf("Test", "# Hello\n\n- item one\n- item two")
        self.assertTrue(result.success)
        self.assertTrue(result.data.startswith(b"%PDF"))
        self.assertEqual(result.content_type, "application/pdf")

    def test_create_pdf_empty_content(self):
        result = self.adapter.create_pdf("Test", "   ")
        self.assertFalse(result.success)
        self.assertIsNotNone(result.error)


if __name__ == "__main__":
    unittest.main()
