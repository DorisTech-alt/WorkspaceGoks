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

ROOT = Path(__file__).resolve().parents[1]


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
            self.assertIn('<article class="studio-product" data-goks-node-id="product-1">', page)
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


    def test_edited_source_export_packages_local_assets_and_handles_no_assets(self):
        asset_dir = self.workspace / "design-assets"
        asset_dir.mkdir()
        (asset_dir / "hero.png").write_bytes(PIXEL_PNG)
        html = '<!doctype html><html><head></head><body><img src="/files/design-assets/hero.png"></body></html>'
        archive = design_studio.export_source_project({"title": "Edited shop", "html": html, "css": "body { color: #222; }"})
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            self.assertIn("index.html", zipped.namelist())
            self.assertIn("styles.css", zipped.namelist())
            self.assertIn("assets/hero.png", zipped.namelist())
            self.assertIn('src="assets/hero.png"', zipped.read("index.html").decode())
            self.assertEqual(zipped.read("assets/hero.png"), PIXEL_PNG)
        empty_archive = design_studio.export_source_project({
            "title": "No assets", "html": "<html><body>Text only</body></html>", "css": ""
        })
        with zipfile.ZipFile(io.BytesIO(empty_archive)) as zipped:
            self.assertNotIn("assets/", zipped.namelist())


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

    def test_nested_sections_are_preserved_in_html_and_react_exports(self):
        document = {
            "id": "nested-design-001", "title": "Nested storefront",
            "nodes": [
                {"id": "section-0001", "type": "section", "text": "Hero section",
                 "styles": {"padding": "32px"}},
                {"id": "heading-0001", "type": "heading", "text": "A nested headline",
                 "parent_id": "section-0001", "styles": {"fontSize": "48px"}},
                {"id": "copy-000001", "type": "paragraph", "text": "Nested supporting copy.",
                 "parent_id": "section-0001"},
                {"id": "button-00001", "type": "button", "text": "Shop now",
                 "parent_id": "section-0001"},
            ],
        }
        saved = design_studio.save_document(document)
        self.assertEqual([node["parent_id"] for node in saved["nodes"]], [None, "section-0001", "section-0001", "section-0001"])
        page, _css = design_studio.render_document(saved)
        section_start = page.index('<section class="studio-section"')
        section_end = page.index("</section>", section_start)
        section_markup = page[section_start:section_end]
        self.assertIn("<h1", section_markup)
        self.assertIn("A nested headline", section_markup)
        self.assertIn("Nested supporting copy.", section_markup)
        archive = design_studio.export_react_document(saved)
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            app = zipped.read("src/App.jsx").decode()
            self.assertIn("<SectionBlock", app)
            self.assertIn("<h1", app)
            self.assertLess(app.index("<SectionBlock"), app.index("A nested headline"))
            self.assertIn("src/components/DesignBlocks.jsx", zipped.namelist())

    def test_logo_nodes_render_scalable_svg_and_sanitize_unsafe_fields(self):
        safe = design_studio._safe_document({
            "id": "logo-design-001", "title": "Logo test",
            "nodes": [
                {"id": "logo-000001", "type": "logo", "text": "GX", "alt": "Goks mark",
                 "logo_mark": "hexagon", "logo_bg": "#123c42", "logo_fg": "#a8edce",
                 "styles": {"width": "96px"}},
                {"id": "logo-000002", "type": "logo", "text": "Bad",
                 "logo_mark": "triangle", "logo_bg": "javascript:alert(1)", "logo_fg": "red"},
            ],
        })
        first, second = safe["nodes"]
        self.assertEqual(first["logo_mark"], "hexagon")
        self.assertEqual(first["logo_bg"], "#123c42")
        self.assertEqual(second["logo_mark"], "circle")
        self.assertEqual(second["logo_bg"], "#123c42")
        self.assertEqual(second["logo_fg"], "#a8edce")
        page, _css = design_studio.render_document(safe)
        self.assertIn("<svg", page)
        self.assertIn("GX", page)
        self.assertIn('aria-label="Goks mark"', page)
        self.assertNotIn("javascript:", page)
        self.assertNotIn("triangle", page)
        archive = design_studio.export_react_document(safe)
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            app = zipped.read("src/App.jsx").decode()
            self.assertIn("studio-logo", app)
            self.assertIn("<svg", app)

    def test_invalid_and_cyclic_layer_parents_are_safely_detached(self):
        safe = design_studio._safe_document({
            "id": "cycle-design-01", "title": "Cycle",
            "nodes": [
                {"id": "section-0001", "type": "section", "parent_id": "section-0002"},
                {"id": "section-0002", "type": "section", "parent_id": "section-0001"},
                {"id": "heading-0001", "type": "heading", "parent_id": "heading-0001"},
                {"id": "copy-000001", "type": "paragraph", "parent_id": "missing-0001"},
            ],
        })
        ids = {node["id"] for node in safe["nodes"]}
        self.assertEqual(len(ids), len(safe["nodes"]))
        for node in safe["nodes"]:
            self.assertTrue(node["parent_id"] is None or node["parent_id"] in ids)
            if node["parent_id"]:
                self.assertEqual(next(item for item in safe["nodes"] if item["id"] == node["parent_id"])["type"], "section")
        page, _css = design_studio.render_document(safe)
        self.assertIn("<main class=", page)

    def test_reusable_components_save_list_and_return_nested_children(self):
        storage = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(design_studio, 'COMPONENTS', storage))
        record = design_studio.save_component("Premium Hero", "Premium hero", [
            {"id": "hero-sect-001", "type": "section", "text": "Hero"},
            {"id": "hero-head-001", "type": "heading", "text": "A reusable headline", "parent_id": "hero-sect-001"},
            {"id": "hero-copy-001", "type": "paragraph", "text": "Reusable paragraph", "parent_id": "hero-sect-001"},
        ])
        self.assertEqual(record["name"], "premium-hero")
        self.assertEqual(record["elements"], 3)
        self.assertEqual(record["version"], 1)
        listed = design_studio.list_components()
        self.assertEqual(listed[0]["name"], "premium-hero")
        loaded = design_studio.get_component("premium-hero")
        self.assertEqual(len(loaded["nodes"]), 3)
        self.assertEqual(loaded["nodes"][1]["parent_id"], loaded["nodes"][0]["id"])
        updated = design_studio.save_component("Premium Hero", "Premium hero updated", [
            {"id": "hero-sect-002", "type": "section", "text": "Updated hero"}
        ])
        self.assertEqual(updated["version"], 2)

    def test_react_vite_export_contains_runnable_project_and_local_assets(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary) / "workspace"
            asset_dir = workspace / "design-assets"
            asset_dir.mkdir(parents=True)
            (asset_dir / "shoe.png").write_bytes(PIXEL_PNG)
            with patch.dict(os.environ, {"WORKSPACE": str(workspace)}):
                archive = design_studio.export_react_document({
            "id": "react-export-001", "title": "React store",
            "nodes": [
                {"id": "section-0002", "type": "section", "text": "Featured"},
                {"id": "product-0001", "type": "product", "text": "Limited edition",
                 "alt": "Leather bag", "src": "/files/design-assets/shoe.png",
                 "parent_id": "section-0002"},
                {"id": "button-00002", "type": "button", "text": "Shop collection",
                 "parent_id": "section-0002"},
            ],
                })
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            files = set(zipped.namelist())
            expected = {
                "package.json", "vite.config.js", "index.html", "src/main.jsx",
                "src/App.jsx", "src/components/DesignBlocks.jsx", "src/styles.css",
                "design.json", "ASSET_CREDITS.md", "README.md", "public/assets/shoe.png",
            }
            self.assertTrue(expected.issubset(files))
            package = json.loads(zipped.read("package.json"))
            self.assertEqual(package["scripts"]["dev"], "vite")
            self.assertEqual(package["scripts"]["build"], "vite build")
            vercel = json.loads(zipped.read("vercel.json"))
            self.assertEqual(vercel["buildCommand"], "npm run build")
            self.assertEqual(vercel["outputDirectory"], "dist")
            self.assertIn("react", package["dependencies"])
            app = zipped.read("src/App.jsx").decode()
            self.assertIn("<SectionBlock", app)
            self.assertIn("<ProductCard", app)
            self.assertIn('src={"/assets/shoe.png"}', app)
            self.assertIn("export function SectionBlock", zipped.read("src/components/DesignBlocks.jsx").decode())
            self.assertEqual(zipped.read("public/assets/shoe.png"), PIXEL_PNG)

    def test_layer_document_rejects_duplicate_ids_and_non_section_parent(self):
        safe = design_studio._safe_document({
            "id": "layer-document-01", "title": "Duplicate layer IDs",
            "nodes": [
                {"id": "duplicate-001", "type": "heading", "text": "First"},
                {"id": "duplicate-001", "type": "paragraph", "text": "Second"},
                {"id": "child-00001", "type": "heading", "parent_id": "duplicate-001"},
            ],
        })
        ids = [node["id"] for node in safe["nodes"]]
        self.assertEqual(len(ids), len(set(ids)))
        parent = next(node for node in safe["nodes"] if node["id"] == safe["nodes"][2]["parent_id"]) if safe["nodes"][2]["parent_id"] else None
        self.assertTrue(parent is None or parent["type"] == "section")

    def test_unsplash_download_location_rejects_non_provider_urls(self):
        with patch.dict(os.environ, {"UNSPLASH_ACCESS_KEY":"test-key"}):
            with self.assertRaisesRegex(ValueError, "Invalid Unsplash"):
                design_studio.trigger_unsplash_insert("https://example.com/photos/photo123/download")


    def test_approved_page_template_nodes_render_and_export_with_library_styles(self):
        template = {
            "name": "commerce-storefront", "title": "Approved commerce page",
            "status": "approved", "themePreset": "commerce-atelier",
            "html": '<main class="page shop"><h1>Imported approved storefront</h1></main>',
            "css": ".shop{display:grid;grid-template-columns:1fr 1fr}",
        }
        with patch.object(design_studio.design_lib, "get_template", return_value=template), \
             patch.object(design_studio.design_lib, "tokens_css", return_value=":root{--test-token:1}"), \
             patch.object(design_studio.design_lib, "preset_css", return_value=".preset{}"), \
             patch.object(design_studio.design_lib, "BASE_CSS", ".base{}"):
            saved = design_studio.save_document({
                "id": "approved-template-001", "title": "Imported page",
                "nodes": [{"id": "template-node-01", "type": "template",
                           "template_id": "commerce-storefront"}],
            })
            self.assertEqual(saved["nodes"][0]["template_title"], "Approved commerce page")
            page, css = design_studio.render_document(saved)
            self.assertIn("Imported approved storefront", page)
            self.assertIn(".shop{display:grid;grid-template-columns:1fr 1fr}", css)
            self.assertIn(":root{--test-token:1}", css)

            archive = design_studio.export_react_document(saved)
            with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
                app = zipped.read("src/App.jsx").decode()
                styles = zipped.read("src/styles.css").decode()
            self.assertIn("dangerouslySetInnerHTML", app)
            self.assertIn("Imported approved storefront", app)
            self.assertIn(".shop{display:grid;grid-template-columns:1fr 1fr}", styles)

    def test_template_edit_slots_map_leaf_text_and_apply_edits_safely(self):
        markup = (
            '<main class="page"><h1>Hello <em>world</em></h1><p>Body copy</p>'
            '<div><h2>Nested</h2><span></span></div><p>   </p>'
            '<label>Name <input name="x"></label>'
            '<label for="q">Search term</label>'
            '<button type="button"><svg></svg>Go</button>'
            '<p>Read <a href="#x">more</a></p></main>'
        )
        slots = design_studio._template_edit_slots(markup)
        self.assertEqual([markup[start:end] for start, end in slots],
                         ["Hello <em>world</em>", "Body copy", "Nested", "Search term", "more"])

        edited = design_studio._apply_template_edits(markup, {
            "0": "<strong>Hi</strong><script>alert(1)</script>",
            "2": "Changed <em>nested</em><img src=x onerror=alert(1)>",
            "99": "No such slot",
            "bad": "Ignored key",
        })
        self.assertIn("<h1><strong>Hi</strong></h1>", edited)
        self.assertIn("<h2>Changed <em>nested</em></h2>", edited)
        self.assertIn("<p>Body copy</p>", edited)
        self.assertNotIn("<script", edited)
        self.assertNotIn("onerror", edited)
        self.assertEqual(design_studio._apply_template_edits(markup, {}), markup)
        self.assertEqual(design_studio._apply_template_edits(markup, None), markup)

    def test_inline_text_sanitizer_strips_markup_closes_tags_and_caps_length(self):
        self.assertEqual(
            design_studio._sanitize_inline_html(
                '<em>Hi<script>alert(1)</script><img src=x onerror=alert(1)>'
                '<a href="javascript:alert(1)">link</a></em>'
            ),
            "<em>Hilink</em>",
        )
        self.assertEqual(design_studio._sanitize_inline_html("<strong><em>Open"),
                         "<strong><em>Open</em></strong>")
        self.assertEqual(design_studio._sanitize_inline_html('1 < 2 & 3 > 2<br/>'),
                         "1 &lt; 2 &amp; 3 &gt; 2<br>")
        self.assertEqual(design_studio._sanitize_inline_html("<style>body{display:none}</style>Safe"),
                         "Safe")
        self.assertEqual(len(design_studio._sanitize_inline_html("x" * 5000)), 1200)
        self.assertEqual(design_studio._sanitize_inline_html(
            '<span class="bad" style="color:red" onclick="x()">Safe</span>'), "<span>Safe</span>")

    def test_template_node_edits_are_validated_render_and_export(self):
        template = {
            "name": "demo-page", "title": "Demo page", "status": "approved",
            "themePreset": "creative-studio",
            "html": '<main class="page"><h1>Hello <em>world</em></h1><p>Body copy</p></main>',
            "css": ".page{padding:2rem}",
        }
        raw_edits = {
            "0": "<strong>Hi</strong><script>alert(1)</script>",
            "1": " Updated &amp; clearer ",
            "abc": "bad key",
            "3": 123,
        }
        with patch.object(design_studio.design_lib, "get_template", return_value=template), \
             patch.object(design_studio.design_lib, "tokens_css", return_value=":root{}"), \
             patch.object(design_studio.design_lib, "preset_css", return_value=".preset{}"), \
             patch.object(design_studio.design_lib, "BASE_CSS", ".base{}"):
            raw_saved = design_studio.save_document({
                "id": "template-edit-001", "title": "Unedited template",
                "nodes": [{"id": "template-node-01", "type": "template",
                           "template_id": "demo-page"}],
            })
            page, _ = design_studio.render_document(raw_saved)
            self.assertIn(template["html"], page)
            self.assertEqual(raw_saved["nodes"][0]["template_edits"], {})

            saved = design_studio.save_document({
                "id": "template-edit-001", "title": "Edited template",
                "nodes": [{"id": "template-node-01", "type": "template",
                           "template_id": "demo-page", "template_edits": raw_edits}],
            })
            edits = saved["nodes"][0]["template_edits"]
            self.assertEqual(edits["0"], "<strong>Hi</strong>")
            self.assertEqual(edits["1"], " Updated &amp; clearer ")
            self.assertNotIn("abc", edits)
            self.assertNotIn("3", edits)
            page, css = design_studio.render_document(saved)
            self.assertIn("<h1><strong>Hi</strong></h1>", page)
            self.assertIn("<p> Updated &amp; clearer </p>", page)
            self.assertNotIn("Hello", page)
            self.assertNotIn("script", page)
            self.assertIn(".page{padding:2rem}", css)
            archive = design_studio.export_react_document(saved)
            with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
                app = zipped.read("src/App.jsx").decode()
            self.assertIn("<strong>Hi</strong>", app)
            self.assertIn("Updated &amp; clearer", app)
            self.assertNotIn("script>", app)

    def test_template_edits_are_limited_to_numeric_keys_and_200_entries(self):
        template = {
            "name": "demo-page", "title": "Demo page", "status": "approved",
            "html": "<h1>Hello</h1>",
        }
        edits = {"255": "Late slot", "01": "kept", "abc": "bad", "-1": "bad", "1.5": "bad", "1000": "bad"}
        edits.update({str(index): f"Line {index}" for index in range(260)})
        with patch.object(design_studio.design_lib, "get_template", return_value=template):
            safe = design_studio._safe_document({
                "id": "template-edit-limit", "title": "Limits",
                "nodes": [{"id": "template-node-01", "type": "template",
                           "template_id": "demo-page", "template_edits": edits}],
            })
        stored = safe["nodes"][0]["template_edits"]
        self.assertEqual(len(stored), 200)
        self.assertTrue(all(key.isdigit() for key in stored))
        self.assertEqual(stored["01"], "kept")
        self.assertIn("255", stored)
        self.assertNotIn("abc", stored)
        self.assertNotIn("-1", stored)
        self.assertNotIn("1000", stored)

    def test_event_invitation_templates_are_approved_and_clean(self):
        import design_lib
        for name, title in (("birthday-invitation", "Birthday invitation website"),
                            ("wedding-invitation", "Wedding invitation website")):
            item = design_lib.get_template(name)
            self.assertIsNotNone(item, name)
            self.assertEqual(item["title"], title)
            self.assertEqual(item["status"], "approved")
            self.assertEqual(item["industry"], "Events")
            self.assertEqual(item["category"], "Invitation")
            self.assertEqual(item["themePreset"], "creative-studio")
            self.assertTrue(design_studio._template_edit_slots(item["html"]), name)
            errors = [issue for issue in design_lib.check_all(item["html"], item["css"])
                      if issue["level"] == "error"]
            self.assertEqual(errors, [], name)
            page = design_lib.preview_template_html(name, "light")
            self.assertIn(item["html"], page)
            archive, filename = design_lib.template_export(name)
            self.assertEqual(filename, f"goks-template-{name}.zip")
            with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
                self.assertIn(name + "/index.html", zipped.namelist())
                self.assertIn(item["html"], zipped.read(name + "/index.html").decode())

    def test_asset_token_resolution_is_safe_and_deterministic(self):
        import design_lib
        # A real bundled asset resolves to an embedded data URL.
        resolved = design_lib.resolve_asset_tokens('<img src="{{asset:design/market-lagos.webp}}">')
        self.assertTrue(resolved.startswith('<img src="data:image/webp;base64,'))
        self.assertNotIn("{{asset:", resolved)
        # Resolving twice is stable (cached, deterministic).
        self.assertEqual(resolved, design_lib.resolve_asset_tokens('<img src="{{asset:design/market-lagos.webp}}">'))
        # Missing assets are left untouched rather than crashing or loading something else.
        missing = design_lib.resolve_asset_tokens('<img src="{{asset:design/does-not-exist.webp}}">')
        self.assertIn("{{asset:design/does-not-exist.webp}}", missing)
        # Path traversal and absolute paths are rejected.
        for bad in ("{{asset:../../../etc/passwd}}", "{{asset:/etc/passwd}}",
                    "{{asset:design/../../secret.webp}}", "{{asset:design/x.svg}}"):
            with self.subTest(bad=bad):
                self.assertIn(bad, design_lib.resolve_asset_tokens(f'<img src="{bad}">'))

    def test_photo_templates_embed_real_images_and_credits(self):
        import design_lib
        photo_templates = [
            "portfolio-photographer", "commerce-storefront", "commerce-product-page",
            "real-estate-listing", "agency-marketing-website", "developer-console-dashboard",
        ]
        credits_file = ROOT / "static" / "assets" / "design" / "credits.json"
        self.assertTrue(credits_file.is_file())
        credit_files = {row["file"] for row in json.loads(credits_file.read_text("utf-8"))["photos"]}
        for name in photo_templates:
            item = design_lib.get_template(name)
            self.assertIsNotNone(item, name)
            html = item["html"]
            # No unresolved asset tokens remain after resolution.
            self.assertNotIn("{{asset:", html, name)
            # Real images are embedded as data URLs.
            self.assertIn("data:image/", html, name)
            # Every <img> carries meaningful alt text.
            self.assertNotIn('alt=""', html, name)
            # No accessibility errors.
            errors = [issue for issue in design_lib.check_all(html, item["css"])
                      if issue["level"] == "error"]
            self.assertEqual(errors, [], name)
            # Credits are recorded for the photos actually used.
            credits = item.get("credits") or []
            self.assertTrue(credits, f"{name}: no credits recorded")
            used_assets = {c["asset"].split("/")[-1] for c in credits if "asset" in c}
            for asset in used_assets:
                if asset.startswith("design/"):
                    self.assertIn(asset.split("/", 1)[1], credit_files, f"{name}: {asset} not in credits.json")
            for credit in credits:
                for key in ("title", "asset", "creator", "license", "source"):
                    self.assertIn(key, credit, f"{name}: credit missing {key}")

    def test_template_export_is_self_contained_and_documents_credits(self):
        import design_lib
        name = "portfolio-photographer"
        archive, filename = design_lib.template_export(name)
        self.assertEqual(filename, f"goks-template-{name}.zip")
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            index = zipped.read(f"{name}/index.html").decode()
            readme = zipped.read(f"{name}/README.md").decode()
            template_json = json.loads(zipped.read(f"{name}/template.json").decode())
            # The exported page embeds images and references no external asset files.
            self.assertIn("data:image/", index)
            self.assertNotIn("{{asset:", index)
            self.assertNotIn("static/assets", index)
            # Credits are documented for humans and preserved in metadata.
            self.assertIn("Image credits", readme)
            self.assertTrue(template_json.get("credits"))
            # Exported HTML stays under the 2 MB per-file export limit.
            self.assertLess(len(index), 2 * 1024 * 1024)

    def test_approved_library_component_nodes_are_validated_rendered_and_exported(self):
        component = {
            "name": "product-card", "title": "Approved product card",
            "status": "approved",
            "html": '<article class="gk-product"><h3>Library product</h3></article>',
            "css": ".gk-product{border-radius:12px}",
        }
        with patch.object(design_studio.design_lib, "get_component", return_value=component), \
             patch.object(design_studio.design_lib, "tokens_css", return_value=":root{}"), \
             patch.object(design_studio.design_lib, "BASE_CSS", ".base{}"):
            saved = design_studio.save_document({
                "id": "approved-component-001", "title": "Component import",
                "nodes": [{"id": "library-node-001", "type": "library_component",
                           "library_component_id": "product-card"}],
            })
            self.assertEqual(saved["nodes"][0]["library_component_id"], "product-card")
            self.assertEqual(saved["nodes"][0]["library_component_title"], "Approved product card")
            page, css = design_studio.render_document(saved)
            self.assertIn("Library product", page)
            self.assertIn(".gk-product{border-radius:12px}", css)
            archive = design_studio.export_react_document(saved)
            with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
                self.assertIn("Library product", zipped.read("src/App.jsx").decode())
                self.assertIn(".gk-product{border-radius:12px}", zipped.read("src/styles.css").decode())

    def test_unapproved_or_missing_library_entries_are_not_persisted(self):
        with patch.object(design_studio.design_lib, "get_template", return_value=None), \
             patch.object(design_studio.design_lib, "get_component", return_value=None):
            safe = design_studio._safe_document({
                "id": "rejected-library-001", "title": "Rejected library entries",
                "nodes": [
                    {"id": "unapproved-template", "type": "template", "template_id": "unknown-page"},
                    {"id": "unapproved-component", "type": "library_component",
                     "library_component_id": "unknown-component"},
                ],
            })
        self.assertEqual(safe["nodes"], [])




    def test_vue_vite_export_contains_deployable_project_and_local_asset(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary) / "workspace"
            asset_dir = workspace / "design-assets"
            asset_dir.mkdir(parents=True)
            (asset_dir / "wallet.png").write_bytes(PIXEL_PNG)
            with patch.dict(os.environ, {"WORKSPACE": str(workspace)}):
                archive = design_studio.export_vue_document({
                    "id": "vue-design-0001", "title": "Vue wallet concept",
                    "nodes": [
                        {"id": "vue-heading-0001", "type": "heading", "text": "Wallet UI"},
                        {"id": "vue-image-00001", "type": "image", "src": "/files/design-assets/wallet.png",
                         "alt": "Wallet illustration"},
                    ],
                })
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            files = set(zipped.namelist())
            expected = {
                "package.json", "vite.config.js", "index.html", "src/main.js",
                "src/App.vue", "src/styles.css", "design.json", "README.md",
                "ASSET_CREDITS.md", "DEPLOYMENT.md", "netlify.toml", "vercel.json",
                "wrangler.toml", "public/_redirects", "public/assets/wallet.png",
                "electron-main.cjs", "electron-builder.yml", "Dockerfile", "docker-compose.yml",
                "nginx.conf", "firebase.json", "amplify.yml", "SECURITY.md", ".env.example",
                ".github/workflows/deploy-pages.yml", ".github/workflows/build-desktop.yml", ".github/workflows/ci.yml",
                "public/manifest.webmanifest", "public/service-worker.js", "public/icons/app.svg",
            }
            self.assertTrue(expected.issubset(files))
            package = json.loads(zipped.read("package.json"))
            self.assertIn("vue", package["dependencies"])
            self.assertEqual(package["scripts"]["build"], "vite build")
            self.assertEqual(package["main"], "electron-main.cjs")
            self.assertEqual(package["scripts"]["desktop:dist"], "npm run build && electron-builder")
            self.assertIn("electron", package["devDependencies"])
            self.assertIn('base: "./"', zipped.read("vite.config.js").decode())
            electron = zipped.read("electron-main.cjs").decode()
            self.assertIn("contextIsolation: true", electron)
            self.assertIn("nodeIntegration: false", electron)
            app = zipped.read("src/App.vue").decode()
            self.assertIn("Wallet UI", app)
            self.assertIn("v-html", app)
            self.assertEqual(zipped.read("public/assets/wallet.png"), PIXEL_PNG)
            self.assertIn("cloudflare", zipped.read("DEPLOYMENT.md").decode().lower())

    def test_edited_source_export_includes_javascript_and_static_hosting_presets(self):
        page = (
            '<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<link rel="stylesheet" href="styles.css"></head><body><main>Demo</main></body></html>'
        )
        archive = design_studio.export_source_project({
            "title": "Interactive source demo", "html": page,
            "css": "body { color: #17232b; }",
            "js": "document.body.dataset.ready = 'true';",
        })
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            files = set(zipped.namelist())
            self.assertTrue({
                "index.html", "styles.css", "script.js", "README.md",
                "DEPLOYMENT.md", "netlify.toml", "vercel.json",
                "wrangler.toml", "_redirects",
                "package.json", "electron-main.cjs", "electron-builder.yml", "Dockerfile",
                "firebase.json", "amplify.yml", ".github/workflows/build-desktop.yml", ".github/workflows/ci.yml",
                "manifest.webmanifest", "service-worker.js", "icons/app.svg", "scripts/prepare-static.mjs",
            }.issubset(files))
            exported_html = zipped.read("index.html").decode()
            self.assertIn('src="script.js" defer', exported_html)
            self.assertIn("dataset.ready", zipped.read("script.js").decode())
            self.assertIn('publish = "dist"', zipped.read("netlify.toml").decode())
            self.assertIn("npx netlify deploy", zipped.read("DEPLOYMENT.md").decode())
            package = json.loads(zipped.read("package.json"))
            self.assertEqual(package["scripts"]["build"], "node scripts/prepare-static.mjs")
            self.assertEqual(package["scripts"]["desktop:dist"], "npm run build && electron-builder")
            self.assertIn('rel="manifest"', exported_html)

    def test_react_export_contains_static_hosting_presets(self):
        archive = design_studio.export_react_document({
            "id": "react-deploy-0001", "title": "React deployment demo",
            "nodes": [{"id": "react-heading-001", "type": "heading", "text": "Deploy safely"}],
        })
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            files = set(zipped.namelist())
            self.assertEqual(zipped.namelist().count("DEPLOYMENT.md"), 1)
            self.assertTrue({"netlify.toml", "vercel.json", "wrangler.toml",
                             "public/_redirects", "DEPLOYMENT.md"}.issubset(files))
            self.assertTrue({
                "netlify.toml", "vercel.json", "wrangler.toml", "public/_redirects",
                "DEPLOYMENT.md", "Dockerfile", "docker-compose.yml", "electron-main.cjs",
                "electron-builder.yml", "firebase.json", "amplify.yml",
                "public/manifest.webmanifest", "public/service-worker.js", "public/icons/app.svg",
                ".github/workflows/build-desktop.yml", ".github/workflows/ci.yml",
            }.issubset(files))
            package = json.loads(zipped.read("package.json"))
            self.assertEqual(package["scripts"]["desktop:dist"], "npm run build && electron-builder")
            self.assertIn("npm run build", zipped.read("DEPLOYMENT.md").decode())

    def test_static_design_export_includes_desktop_and_pwa_configuration(self):
        archive = design_studio.export_document({
            "id": "static-software-0001", "title": "Static software export",
            "nodes": [{"id": "static-heading-001", "type": "heading", "text": "Ready to build"}],
        })
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            files = set(zipped.namelist())
            self.assertTrue({
                "package.json", "index.html", "styles.css", "script.js",
                "manifest.webmanifest", "service-worker.js", "icons/app.svg",
                "scripts/prepare-static.mjs", "electron-main.cjs", "electron-builder.yml",
                "Dockerfile", "docker-compose.yml", "firebase.json", "amplify.yml",
                ".github/workflows/deploy-pages.yml", ".github/workflows/build-desktop.yml", ".github/workflows/ci.yml",
            }.issubset(files))
            package = json.loads(zipped.read("package.json"))
            self.assertEqual(package["scripts"]["build"], "node scripts/prepare-static.mjs")
            page = zipped.read("index.html").decode()
            self.assertIn('rel="manifest"', page)
            self.assertIn("serviceWorker.register", page)
            worker = zipped.read("service-worker.js").decode()
            self.assertIn("CACHE_NAME", worker)
            self.assertIn("event.respondWith", worker)
            self.assertIn("npm run desktop:dist", zipped.read("DEPLOYMENT.md").decode())


class DesignStudioFreeProviderTests(unittest.TestCase):
    class Response:
        status_code = 200
        headers = {}

        def __init__(self, payload):
            self.payload = payload

        def raise_for_status(self):
            pass

        def json(self):
            return self.payload

    def test_wikimedia_search_filters_non_commercial_licences_and_strips_html(self):
        captured = {}

        class Client:
            def __init__(self, **kwargs):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def get(self, url, params):
                captured["url"], captured["params"] = url, params
                return DesignStudioFreeProviderTests.Response({"query": {"pages": {
                    "1": {"pageid": 1, "title": "File:Harbour at dusk.jpg", "imageinfo": [{
                        "url": "https://upload.wikimedia.org/harbour.jpg",
                        "thumburl": "https://upload.wikimedia.org/harbour-thumb.jpg",
                        "descriptionurl": "https://commons.wikimedia.org/wiki/File:Harbour_at_dusk.jpg",
                        "width": 1600, "height": 900,
                        "extmetadata": {
                            "LicenseShortName": {"value": "CC BY-SA 4.0"},
                            "LicenseUrl": {"value": "https://creativecommons.org/licenses/by-sa/4.0/"},
                            "Artist": {"value": "<a href='https://example.org/jane'>Jane Doe</a>"},
                        },
                    }]},
                    "2": {"pageid": 2, "title": "File:No commercial.jpg", "imageinfo": [{
                        "url": "https://upload.wikimedia.org/no.jpg",
                        "descriptionurl": "https://commons.wikimedia.org/wiki/File:No.jpg",
                        "extmetadata": {"LicenseShortName": {"value": "CC BY-NC 4.0"}},
                    }]},
                    "3": {"pageid": 3, "title": "File:Old map.png", "imageinfo": [{
                        "url": "https://upload.wikimedia.org/map.png",
                        "thumburl": "https://upload.wikimedia.org/map-thumb.png",
                        "descriptionurl": "https://commons.wikimedia.org/wiki/File:Old_map.png",
                        "extmetadata": {"LicenseShortName": {"value": "Public domain"}},
                    }]},
                }}})

        with patch.object(design_studio.httpx, "Client", Client):
            result = design_studio.search_assets("harbour", "wikimedia")
        self.assertEqual(result["provider"], "wikimedia")
        self.assertEqual([row["id"] for row in result["results"]], ["1", "3"])
        first = result["results"][0]
        self.assertEqual(first["provider"], "wikimedia")
        self.assertEqual(first["title"], "Harbour at dusk.jpg")
        self.assertEqual(first["creator"], "Jane Doe")
        self.assertEqual(first["license"], "CC BY-SA 4.0")
        self.assertEqual(first["license_url"], "https://creativecommons.org/licenses/by-sa/4.0/")
        self.assertEqual(first["thumbnail"], "https://upload.wikimedia.org/harbour-thumb.jpg")
        self.assertEqual(result["results"][1]["license"], "Public domain")
        self.assertIn("filetype:bitmap", captured["params"]["gsrsearch"])
        self.assertEqual(captured["params"]["gsrnamespace"], 6)
        self.assertEqual(captured["params"]["action"], "query")

    def test_wikimedia_busy_error_returns_friendly_message(self):
        class Client:
            def __init__(self, **kwargs):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def get(self, url, params):
                return DesignStudioFreeProviderTests.Response(
                    {"error": {"code": "cirrussearch-too-busy-error", "info": "Search is too busy"}}
                )

        with patch.object(design_studio.httpx, "Client", Client):
            result = design_studio.search_assets("leather bag", "wikimedia")
        self.assertEqual(result["results"], [])
        self.assertIn("busy", result["message"].lower())

    def test_met_search_keeps_only_public_domain_artworks_with_images(self):
        class Client:
            def __init__(self, **kwargs):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def get(self, url, params=None):
                if "search" in url:
                    return DesignStudioFreeProviderTests.Response({"objectIDs": [101, 102, 103]})
                if url.endswith("/101"):
                    return DesignStudioFreeProviderTests.Response({
                        "isPublicDomain": True, "primaryImage": "https://images.metmuseum.org/101.jpg",
                        "primaryImageSmall": "https://images.metmuseum.org/101-small.jpg",
                        "title": "Harbour painting", "artistDisplayName": "A Painter",
                        "artistWikidata_URL": "https://www.wikidata.org/wiki/Q1",
                        "objectURL": "https://www.metmuseum.org/art/collection/search/101",
                    })
                if url.endswith("/102"):
                    return DesignStudioFreeProviderTests.Response({
                        "isPublicDomain": False, "primaryImage": "https://images.metmuseum.org/102.jpg",
                        "title": "Restricted work",
                    })
                return DesignStudioFreeProviderTests.Response({
                    "isPublicDomain": True, "primaryImage": "", "title": "No image",
                })

        with patch.object(design_studio.httpx, "Client", Client):
            result = design_studio.search_assets("harbour painting", "met")
        self.assertEqual(len(result["results"]), 1)
        item = result["results"][0]
        self.assertEqual(item["provider"], "met")
        self.assertEqual(item["title"], "Harbour painting")
        self.assertEqual(item["creator"], "A Painter")
        self.assertEqual(item["license"], "Public Domain (CC0)")
        self.assertEqual(item["source_url"], "https://www.metmuseum.org/art/collection/search/101")

    def test_nasa_search_upgrades_agency_links_to_https(self):
        captured = {}

        class Client:
            def __init__(self, **kwargs):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def get(self, url, params):
                captured["url"], captured["params"] = url, params
                return DesignStudioFreeProviderTests.Response({"collection": {"items": [{
                    "data": [{"nasa_id": "iss065e001", "title": "Earth from orbit",
                              "secondary_creator": "NASA astronaut", "center": "JSC"}],
                    "links": [
                        {"href": "http://images-assets.nasa.gov/thumb.jpg", "width": 320},
                        {"href": "http://images-assets.nasa.gov/medium.jpg", "width": 1024},
                    ],
                }]}})

        with patch.object(design_studio.httpx, "Client", Client):
            result = design_studio.search_assets("earth orbit", "nasa")
        self.assertEqual(len(result["results"]), 1)
        item = result["results"][0]
        self.assertEqual(item["provider"], "nasa")
        self.assertEqual(item["src"], "https://images-assets.nasa.gov/medium.jpg")
        self.assertEqual(item["thumbnail"], "https://images-assets.nasa.gov/thumb.jpg")
        self.assertEqual(item["source_url"], "https://images.nasa.gov/details/iss065e001")
        self.assertEqual(captured["params"]["media_type"], "image")

    def test_all_free_sources_combines_deduplicates_and_reports_unavailable_source(self):
        def fake_search(source, query, page):
            if source == "openverse":
                return {"results": [{"id": "o1", "provider": "openverse", "src": "https://cdn.example/one.jpg"}]}
            if source == "wikimedia":
                raise design_studio.httpx.ConnectError("offline")
            if source == "met":
                return {"results": [{"id": "m1", "provider": "met", "src": "https://cdn.example/one.jpg"}]}
            return {"results": [{"id": "n1", "provider": "nasa", "src": "https://cdn.example/two.jpg"}]}

        with patch.object(design_studio, "_search_one", side_effect=fake_search):
            result = design_studio.search_assets("harbour", "all")
        self.assertEqual(result["provider"], "all")
        self.assertEqual([row["id"] for row in result["results"]], ["o1", "n1"])
        self.assertEqual(result["sources"], {"openverse": 1, "wikimedia": 0, "met": 1, "nasa": 1})
        self.assertIn("wikimedia", result["message"].lower())
        self.assertEqual(result["total"], 2)

    def test_missing_unsplash_key_reports_configuration_without_http_call(self):
        with patch.dict(os.environ, {"UNSPLASH_ACCESS_KEY": ""}), \
             patch.object(design_studio, "_search_one") as search:
            result = design_studio.search_assets("harbour", "unsplash")
        search.assert_not_called()
        self.assertFalse(result["configured"])
        self.assertEqual(result["results"], [])
        self.assertIn("UNSPLASH_ACCESS_KEY", result["message"])

    def test_unknown_provider_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Choose Openverse"):
            design_studio.search_assets("harbour", "not-a-provider")

    def test_server_design_asset_search_formats_provider_and_credit_links(self):
        import server

        payload = {
            "provider": "all", "configured": True, "results": [{
                "title": "Harbour", "creator": "Jane Doe", "provider": "wikimedia",
                "src": "https://upload.wikimedia.org/harbour.jpg",
                "license": "CC BY-SA 4.0", "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
                "creator_url": "https://example.org/jane",
                "source_url": "https://commons.wikimedia.org/wiki/File:Harbour.jpg",
                "attribution": "Harbour by Jane Doe",
            }],
        }
        with patch.object(server.design_studio, "search_assets", return_value=payload):
            text = server.design_asset_search("harbour", "all")
        self.assertIn("1 image results from all free sources", text)
        self.assertIn("https://upload.wikimedia.org/harbour.jpg", text)
        self.assertIn("https://creativecommons.org/licenses/by-sa/4.0/", text)
        self.assertIn("https://example.org/jane", text)
        self.assertIn("https://commons.wikimedia.org/wiki/File:Harbour.jpg", text)


if __name__ == "__main__":
    unittest.main()
