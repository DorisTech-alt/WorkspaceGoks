import io
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import design_studio


class MultiPageDesignStudioTests(unittest.TestCase):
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
            patch.object(design_studio, "COMPONENTS", self.data / "components"),
            patch.object(design_studio, "MANIFEST", self.manifest),
            patch.dict(os.environ, {"WORKSPACE": str(self.workspace)}),
        ]
        for item in self.patches:
            item.start()

    def tearDown(self):
        for item in reversed(self.patches):
            item.stop()
        self.temp.cleanup()

    def website_document(self):
        return {
            "id": "multi-page-site-01",
            "title": "Luma Beauty website",
            "active_page_id": "home-page-0001",
            "pages": [
                {
                    "id": "home-page-0001",
                    "title": "Home",
                    "slug": "index",
                    "source": {
                        "html": '<!doctype html><html><head><link rel="stylesheet" href="styles.css"></head><body><main><h1>Home source file</h1></main><script src="script.js"></script></body></html>',
                        "css": 'body{background:url("/files/design-assets/hero.png") center/cover}',
                        "js": "console.log('home source');",
                    },
                    "nodes": [
                        {"id": "home-section-01", "type": "section", "text": "Welcome to Luma"},
                        {"id": "home-heading-01", "type": "heading", "text": "Skin, softly.", "parent_id": "home-section-01"},
                        {"id": "home-button-001", "type": "button", "text": "Shop now", "href": "pages/shop.html", "parent_id": "home-section-01"},
                    ],
                },
                {
                    "id": "shop-page-00001",
                    "title": "Shop",
                    "slug": "shop",
                    "source": {
                        "html": '<!doctype html><html><head><link rel="stylesheet" href="styles.css"></head><body><main><h1>Shop source file</h1></main><script src="script.js"></script></body></html>',
                        "css": "body{color:#333}",
                        "js": "console.log('shop source');",
                    },
                    "nodes": [
                        {"id": "shop-section-001", "type": "section", "text": "The collection"},
                        {"id": "shop-heading-001", "type": "heading", "text": "Everyday essentials", "parent_id": "shop-section-001"},
                        {"id": "shop-shape-0001", "type": "shape", "shape_kind": "ellipse",
                         "parent_id": "shop-section-001", "styles": {"width": "80px", "height": "80px", "backgroundColor": "#b76f73"}},
                        {"id": "shop-divider-001", "type": "divider", "parent_id": "shop-section-001",
                         "styles": {"width": "100%", "borderColor": "#cccccc"}},
                    ],
                },
            ],
        }

    def test_document_keeps_all_pages_and_active_page(self):
        saved = design_studio.save_document(self.website_document())
        self.assertEqual(len(saved["pages"]), 2)
        self.assertEqual(saved["active_page_id"], "home-page-0001")
        self.assertEqual(saved["nodes"][0]["id"], "home-section-01")
        reopened = design_studio.get_document(saved["id"])
        self.assertEqual([page["slug"] for page in reopened["pages"]], ["index", "shop"])
        self.assertEqual(reopened["pages"][1]["nodes"][1]["text"], "Everyday essentials")
        self.assertIn("Home source file", reopened["pages"][0]["source"]["html"])

    def test_document_rejects_unsafe_navigation_and_css_values(self):
        saved = design_studio._safe_document({
            "id": "safe-multipage-01",
            "title": "Safe links",
            "pages": [{
                "id": "home-page-safe01", "title": "Home", "slug": "index",
                "nodes": [
                    {"id": "button-safe-01", "type": "button", "text": "Unsafe", "href": "javascript:alert(1)"},
                    {"id": "shape-safe-001", "type": "shape",
                     "styles": {"backgroundColor": "red;position:fixed", "width": "120px", "position": "fixed"}},
                ],
            }],
        })
        self.assertEqual(saved["pages"][0]["nodes"][0]["href"], "")
        self.assertEqual(saved["pages"][0]["nodes"][1]["styles"], {"width": "120px"})

    def test_static_export_contains_every_page_navigation_and_visual_elements(self):
        archive_data = design_studio.export_document(self.website_document())
        with zipfile.ZipFile(io.BytesIO(archive_data)) as archive:
            names = set(archive.namelist())
            home = archive.read("index.html").decode()
            shop = archive.read("pages/shop.html").decode()
            css = archive.read("styles.css").decode()
            self.assertIn("pages/shop.html", names)
            self.assertIn('href="pages/shop.html"', home)
            self.assertIn('href="../index.html"', shop)
            self.assertIn("Skin, softly.", home)
            self.assertIn("Everyday essentials", shop)
            self.assertIn("studio-shape-ellipse", shop)
            self.assertIn("studio-divider", shop)
            self.assertIn(".studio-site-nav", css)
            self.assertIn("website contains 2 page(s)", archive.read("README.md").decode())
            self.assertIn("Home source file", archive.read("source/index.html").decode())
            self.assertIn("Shop source file", archive.read("source/pages/shop.html").decode())
            self.assertIn("styles-shop.css", archive.read("source/pages/shop.html").decode())
            self.assertIn("shop source", archive.read("source/pages/script-shop.js").decode())
            self.assertIn("source/README.md", names)

    def test_react_export_contains_page_switcher_and_all_page_content(self):
        archive_data = design_studio.export_react_document(self.website_document())
        with zipfile.ZipFile(io.BytesIO(archive_data)) as archive:
            app = archive.read("src/App.jsx").decode()
            blocks = archive.read("src/components/DesignBlocks.jsx").decode()
            self.assertIn("const websitePages", app)
            self.assertIn("setActivePageId", app)
            self.assertIn("Skin, softly.", app)
            self.assertIn("Everyday essentials", app)
            self.assertIn("studio-shape-ellipse", app)
            self.assertIn("data-goks-node-id", blocks)
            self.assertIn("website with 2 page(s)", archive.read("README.md").decode())
            self.assertIn("Home source file", archive.read("source/index.html").decode())
            self.assertIn("Shop source file", archive.read("source/pages/shop.html").decode())

    def test_vue_export_contains_page_state_navigation_and_all_page_content(self):
        archive_data = design_studio.export_vue_document(self.website_document())
        with zipfile.ZipFile(io.BytesIO(archive_data)) as archive:
            app = archive.read("src/App.vue").decode()
            css = archive.read("src/styles.css").decode()
            self.assertIn("const pages =", app)
            self.assertIn("activePageId", app)
            self.assertIn("Skin, softly.", app)
            self.assertIn("Everyday essentials", app)
            self.assertIn("studio-shape-ellipse", archive.read("src/App.vue").decode() + css)
            self.assertIn("website with 2 page(s)", archive.read("README.md").decode())
            self.assertIn("Shop source file", archive.read("source/pages/shop.html").decode())

    def test_saved_document_list_counts_every_page_and_element(self):
        design_studio.save_document(self.website_document())
        listed = design_studio.list_documents()[0]
        self.assertEqual(listed["pages"], 2)
        self.assertEqual(listed["elements"], 7)


if __name__ == "__main__":
    unittest.main()
