import base64
import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import design_studio


PIXEL_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/lXcAAAAASUVORK5CYII="
)


class DesignStudioStorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.data = root / "data"
        self.docs = self.data / "documents"
        self.manifest = self.data / "assets.json"
        self.workspace = root / "workspace"
        self.workspace.mkdir()
        self.patches = [
            patch.object(design_studio, "ROOT", self.data),
            patch.object(design_studio, "DOCS", self.docs),
            patch.object(design_studio, "MANIFEST", self.manifest),
            patch.dict(os.environ, {"WORKSPACE": str(self.workspace)}),
        ]
        for item in self.patches:
            item.start()

    def tearDown(self):
        for item in reversed(self.patches):
            item.stop()
        self.temp.cleanup()

    def test_upload_saves_validated_raster_image_to_workspace(self):
        asset = design_studio.upload_asset(
            "shoe photo.png", "image/png", base64.b64encode(PIXEL_PNG).decode(), "Running shoe"
        )
        self.assertEqual(asset["mime_type"], "image/png")
        self.assertEqual(asset["alt"], "Running shoe")
        self.assertTrue((self.workspace / "design-assets" / asset["filename"]).is_file())
        self.assertEqual(asset["src"], "/files/design-assets/" + asset["filename"])
        self.assertEqual(len(design_studio.list_local_assets()), 1)

    def test_upload_rejects_mismatched_image_bytes_and_svg(self):
        encoded = base64.b64encode(b"<svg><script>alert(1)</script></svg>").decode()
        with self.assertRaisesRegex(ValueError, "contents do not match"):
            design_studio.upload_asset("icon.svg", "image/png", encoded)
        with self.assertRaisesRegex(ValueError, "SVG"):
            design_studio.upload_asset("icon.svg", "image/svg+xml", encoded)

    def test_document_storage_removes_unsafe_image_urls_and_css_values(self):
        saved = design_studio.save_document({
            "id": "design-doc-0001", "title": "Safe design",
            "nodes": [{
                "id": "node-1", "type": "image", "src": "javascript:alert(1)",
                "styles": {"color": "#17232b", "backgroundColor": "red;position:fixed", "position": "fixed"},
            }],
        })
        node = saved["nodes"][0]
        self.assertEqual(node["src"], "")
        self.assertEqual(node["styles"], {"color": "#17232b"})
        self.assertEqual(design_studio.get_document(saved["id"])["title"], "Safe design")
        self.assertEqual(design_studio.list_documents()[0]["elements"], 1)

    def test_export_packages_local_images_and_rewrites_workspace_urls(self):
        asset_dir = self.workspace / "design-assets"
        asset_dir.mkdir()
        (asset_dir / "shoe.png").write_bytes(PIXEL_PNG)
        archive = design_studio.export_document({
            "id": "export-design-001", "title": "Shoe shop",
            "nodes": [{"id": "img-1", "type": "image",
                       "src": "/files/design-assets/shoe.png", "alt": "Shoe"}],
        })
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            self.assertIn("index.html", zipped.namelist())
            self.assertIn("styles.css", zipped.namelist())
            self.assertIn("design.json", zipped.namelist())
            self.assertIn("ASSET_CREDITS.md", zipped.namelist())
            self.assertIn("assets/shoe.png", zipped.namelist())
            self.assertIn('src="assets/shoe.png"', zipped.read("index.html").decode())
            self.assertEqual(zipped.read("assets/shoe.png"), PIXEL_PNG)

    def test_product_card_exports_selected_local_image(self):
        asset_dir = self.workspace / "design-assets"
        asset_dir.mkdir()
        (asset_dir / "product.png").write_bytes(PIXEL_PNG)
        archive = design_studio.export_document({
            "id": "export-product-01", "title": "Product catalogue",
            "nodes": [{"id": "product-1", "type": "product", "src": "/files/design-assets/product.png",
                       "alt": "Leather shoulder bag"}],
        })
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            page = zipped.read("index.html").decode()
            self.assertIn('<article class="studio-product">', page)
            self.assertIn('src="assets/product.png"', page)
            self.assertIn("Leather shoulder bag", page)
            self.assertEqual(zipped.read("assets/product.png"), PIXEL_PNG)

    def test_unsafe_attribution_urls_are_not_persisted_or_rendered(self):
        saved = design_studio.save_document({
            "id": "safe-links-0001", "title": "Unsafe links",
            "nodes": [{"id": "image-1", "type": "image",
                       "src": "https://images.example/photo.jpg",
                       "attribution": "Photo credit",
                       "source_url": "javascript:alert(1)",
                       "creator_url": "https://user:password@example.com/photo",
                       "license_url": "data:text/html,unsafe"}],
        })
        node = saved["nodes"][0]
        self.assertEqual(node["source_url"], "")
        self.assertEqual(node["creator_url"], "")
        self.assertEqual(node["license_url"], "")
        page, _css = design_studio.render_document(saved)
        self.assertNotIn("javascript:", page)
        self.assertNotIn("data:text/html", page)
        self.assertNotIn("user:password@", page)

    def test_unsplash_export_keeps_hotlinked_image_and_clickable_attribution(self):
        archive = design_studio.export_document({
            "id": "export-design-002", "title": "Editorial store",
            "nodes": [{
                "id": "img-2", "type": "image",
                "src": "https://images.unsplash.com/photo-example?w=1200",
                "alt": "Studio product photograph", "provider": "unsplash",
                "creator": "A Photographer", "creator_url": "https://unsplash.com/@creator?utm_source=workspacegoks&utm_medium=referral",
                "source_url": "https://unsplash.com/photos/example?utm_source=workspacegoks&utm_medium=referral",
                "attribution": "Photo by A Photographer on Unsplash",
            }],
        })
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            html = zipped.read("index.html").decode()
            credits = zipped.read("ASSET_CREDITS.md").decode()
        self.assertIn("https://images.unsplash.com/photo-example?w=1200", html)
        self.assertIn("https://unsplash.com/@creator?utm_source=workspacegoks", html)
        self.assertIn("https://unsplash.com/photos/example?utm_source=workspacegoks", html)
        self.assertIn("hotlinked as required by the Unsplash API", credits)


class DesignStudioProviderTests(unittest.TestCase):
    def test_openverse_search_requests_commercial_licences_and_filters_results(self):
        class Response:
            status_code = 200
            def raise_for_status(self): pass
            def json(self):
                return {"result_count": 2, "results": [
                    {"id":"allowed-1","title":"Leather bag","url":"https://cdn.example/bag.jpg",
                     "thumbnail":"https://cdn.example/thumb.jpg","license":"by","license_version":"4.0",
                     "license_url":"https://creativecommons.org/licenses/by/4.0/","creator":"Maker",
                     "creator_url":"https://example.com/creator","foreign_landing_url":"https://example.com/photo",
                     "attribution":"Leather bag by Maker"},
                    {"id":"excluded-1","title":"Non commercial","url":"https://cdn.example/no.jpg",
                     "thumbnail":"https://cdn.example/no-thumb.jpg","license":"by-nc","creator":"Other"},
                ]}
        class Client:
            def __init__(self, **kwargs): self.params = None
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def get(self, url, params):
                self.params = params
                captured["params"] = params
                return Response()
        captured = {}
        with patch.object(design_studio.httpx, "Client", Client):
            result = design_studio.search_assets("leather bag", "openverse")
        self.assertEqual(len(result["results"]), 1)
        self.assertEqual(result["results"][0]["license"], "BY 4.0")
        self.assertEqual(captured["params"]["license_type"], "commercial")
        self.assertEqual(set(captured["params"]["license"].split(",")), design_studio.ALLOWED_LICENSES)

    def test_unsplash_selection_uses_exact_validated_download_location(self):
        calls = {}
        class Response:
            def raise_for_status(self): pass
            def json(self): return {"url":"https://images.unsplash.com/photo"}
        class Client:
            def __init__(self, **kwargs): pass
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def get(self, url, headers):
                calls["url"], calls["headers"] = url, headers
                return Response()
        location = "https://api.unsplash.com/photos/photo123/download?ixid=example"
        with patch.dict(os.environ, {"UNSPLASH_ACCESS_KEY":"test-key"}), patch.object(design_studio.httpx, "Client", Client):
            result = design_studio.trigger_unsplash_insert(location)
        self.assertTrue(result["download_event"])
        self.assertEqual(calls["url"], location)
        self.assertEqual(calls["headers"]["Authorization"], "Client-ID test-key")

    def test_openverse_export_retains_source_and_license_even_without_attribution_text(self):
        archive = design_studio.export_document({
            "id": "openverse-credits-01", "title": "Product photography",
            "nodes": [{"id": "openverse-image", "type": "image",
                       "src": "https://images.example/bag.jpg", "alt": "Leather bag",
                       "provider": "openverse", "creator": "Studio Artist", "attribution": "",
                       "source_url": "https://openverse.org/image/abc",
                       "license": "BY 4.0", "license_url": "https://creativecommons.org/licenses/by/4.0/"}],
        })
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            page = zipped.read("index.html").decode()
            credits = zipped.read("ASSET_CREDITS.md").decode()
        self.assertIn("View source", page)
        self.assertIn("BY 4.0", page)
        self.assertIn("Studio Artist", page)
        self.assertIn("https://openverse.org/image/abc", credits)
        self.assertIn("https://creativecommons.org/licenses/by/4.0/", credits)

    def test_unsplash_download_location_rejects_non_provider_urls(self):
        with patch.dict(os.environ, {"UNSPLASH_ACCESS_KEY":"test-key"}):
            with self.assertRaisesRegex(ValueError, "Invalid Unsplash"):
                design_studio.trigger_unsplash_insert("https://example.com/photos/photo123/download")


if __name__ == "__main__":
    unittest.main()
