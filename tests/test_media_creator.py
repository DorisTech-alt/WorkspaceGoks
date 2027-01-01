import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from pypdf import PdfReader

import media_creator
import server


class LocalImageCreationTests(unittest.TestCase):
    def test_png_and_jpg_render_real_images_with_expected_format_and_size(self):
        for requested, expected_format, expected_ext in (("png", "PNG", "png"), ("jpg", "JPEG", "jpg")):
            with self.subTest(format=requested):
                data, extension = media_creator.render_image_bytes(
                    "A calm blue poster for a coffee shop", requested
                )
                self.assertEqual(extension, expected_ext)
                image = Image.open(io.BytesIO(data))
                self.assertEqual(image.format, expected_format)
                self.assertEqual(image.size, (1200, 800))
                image.verify()

    def test_prompt_size_hints_produce_portrait_square_and_banner_images(self):
        cases = {
            "A square profile icon for a bakery": (1080, 1080),
            "A vertical story poster for a festival": (1080, 1350),
            "A wide banner for a harbour restaurant": (1280, 720),
        }
        for prompt, size in cases.items():
            with self.subTest(prompt=prompt):
                data, _ = media_creator.render_image_bytes(prompt, "png")
                self.assertEqual(Image.open(io.BytesIO(data)).size, size)

    def test_invalid_image_format_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "PNG or JPG"):
            media_creator.render_image_bytes("A poster", "gif")


class LocalPdfCreationTests(unittest.TestCase):
    def test_pdf_bytes_are_valid_multipage_with_title_and_page_footer(self):
        body = "# Summary\n\nHello **world**.\n\n- First point\n- Second point\n\n" + "\n\n".join(
            "Paragraph " + str(index) + ": " + ("detail " * 35) for index in range(60)
        )
        data = media_creator.pdf_bytes("Quarterly Report", body)
        self.assertTrue(data.startswith(b"%PDF"))
        reader = PdfReader(io.BytesIO(data))
        self.assertGreaterEqual(len(reader.pages), 2)
        first_text = reader.pages[0].extract_text()
        self.assertIn("Quarterly Report", first_text)
        self.assertIn("Summary", first_text)
        self.assertIn("Page 1 of", first_text)
        last_text = reader.pages[-1].extract_text()
        self.assertIn("Page " + str(len(reader.pages)) + " of " + str(len(reader.pages)), last_text)

    def test_pdf_rejects_empty_content(self):
        with self.assertRaisesRegex(ValueError, "Enter the text"):
            media_creator.pdf_bytes("Title", "   \n")

    def test_create_pdf_saves_unique_workspace_files_and_adds_pdf_suffix(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp).resolve()
            with patch.object(server, "WORKSPACE", workspace), \
                 patch.object(server, "SETTINGS", {"scope": "workspace"}):
                first = server.create_pdf(content="# Hello\n\n- one\n- two", title="Test Report")
                second = server.create_pdf(content="# Hello again\n\nBody text.", title="Test Report")
                custom = server.create_pdf(path="reports/custom.txt", content="Body", title="Custom")
                default_title = server.create_pdf(content="Body only")

            self.assertIn("Saved documents/test-report.pdf", first)
            self.assertIn("PDF document", first)
            self.assertIn("Saved documents/test-report-2.pdf", second)
            self.assertIn("Saved reports/custom.pdf", custom)
            self.assertIn("Saved documents/document.pdf", default_title)
            self.assertTrue((workspace / "documents" / "test-report.pdf").is_file())
            self.assertTrue((workspace / "documents" / "test-report-2.pdf").is_file())
            self.assertTrue((workspace / "reports" / "custom.pdf").is_file())
            self.assertTrue((workspace / "documents" / "document.pdf").read_bytes().startswith(b"%PDF"))

    def test_create_pdf_rejects_empty_content_and_unsafe_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp).resolve()
            with patch.object(server, "WORKSPACE", workspace), \
                 patch.object(server, "SETTINGS", {"scope": "workspace"}):
                with self.assertRaisesRegex(ValueError, "Enter the content"):
                    server.create_pdf(content="", title="Empty")
                with self.assertRaisesRegex(ValueError, "outside the allowed area"):
                    server.create_pdf(path="../outside.pdf", content="Body")
                with self.assertRaisesRegex(ValueError, "Blocked"):
                    server.create_pdf(path=".env.pdf", content="Body")


class GenerateImageTests(unittest.TestCase):
    def test_missing_image_service_falls_back_to_builtin_png_or_jpg_renderer(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp).resolve()
            with patch.object(server, "WORKSPACE", workspace), \
                 patch.object(server, "_media_service_settings", return_value=("", "", "not connected")):
                png_result = server.generate_image("A minimal poster for a bakery", "png")
                jpg_result = server.generate_image("A square icon for a coffee shop", "jpg")

            self.assertIn("built-in local graphic renderer", png_result)
            self.assertIn("No external AI image-generation API endpoint", png_result)
            self.assertIn(".png", png_result)
            self.assertIn("built-in local graphic renderer", jpg_result)
            self.assertIn(".jpg", jpg_result)
            png_files = list((workspace / "images").glob("*.png"))
            jpg_files = list((workspace / "images").glob("*.jpg"))
            self.assertEqual(len(png_files), 1)
            self.assertEqual(len(jpg_files), 1)
            self.assertTrue(png_files[0].read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertTrue(jpg_files[0].read_bytes().startswith(b"\xff\xd8\xff"))
            with Image.open(jpg_files[0]) as jpg_image:
                self.assertEqual(jpg_image.size, (1080, 1080))

    def test_configured_external_image_service_is_still_preferred(self):
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(server, "WORKSPACE", Path(tmp).resolve()), \
             patch.object(server, "_media_service_settings", return_value=("https://image.example/generate", "key", "hosted")), \
             patch.object(server, "_call_media_service", return_value="Saved images/external.png (hosted)") as call:
            result = server.generate_image("A photo of a harbour at dusk", "png")
        call.assert_called_once_with(
            "https://image.example/generate", "key", "A photo of a harbour at dusk", "image"
        )
        self.assertEqual(result, "Saved images/external.png (hosted)")

    def test_image_and_pdf_tools_are_available_without_media_service(self):
        with patch.object(server, "_media_service_settings", return_value=("", "", "not connected")):
            names = {tool["function"]["name"] for tool in server.active_tools()}
        self.assertIn("generate_image", names)
        self.assertIn("create_pdf", names)
        self.assertIn("social_search", names)
        self.assertNotIn("generate_video", names)


if __name__ == "__main__":
    unittest.main()
