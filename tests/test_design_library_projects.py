import io
import unittest
import zipfile

import design_lib


class DesignLibraryStarterProjectTests(unittest.TestCase):
    def test_birthday_project_has_separate_html_css_and_js_files(self):
        projects = {item["name"]: item for item in design_lib.list_projects()}
        birthday = projects["birthday-invitation"]
        self.assertIn("Birthday.html", birthday["files"])
        self.assertIn("Birthday.css", birthday["files"])
        self.assertIn("Birthday.js", birthday["files"])

    def test_beauty_storefront_has_multiple_pages_and_shared_assets(self):
        projects = {item["name"]: item for item in design_lib.list_projects()}
        beauty = projects["beauty-storefront"]
        for filename in ("index.html", "shop.html", "about.html", "contact.html", "styles.css", "script.js"):
            self.assertIn(filename, beauty["files"])

    def test_starter_project_source_can_be_opened_in_visual_studio(self):
        project = design_lib.get_project("beauty-storefront")
        self.assertIsNotNone(project)
        self.assertIn("<title>Luma Beauty", project["files"]["index.html"])
        self.assertIn("menu-toggle", project["files"]["script.js"])
        self.assertIn("styles.css", project["files"]["index.html"])

    def test_export_contains_editable_birthday_source_files(self):
        payload, filename = design_lib.project_export("birthday-invitation")
        self.assertEqual(filename, "goks-birthday-invitation-starter.zip")
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            names = archive.namelist()
        self.assertIn("birthday-invitation/Birthday.html", names)
        self.assertIn("birthday-invitation/Birthday.css", names)
        self.assertIn("birthday-invitation/Birthday.js", names)

    def test_flutter_starter_has_real_dart_app_theme_screens_and_test(self):
        projects = {item["name"]: item for item in design_lib.list_projects()}
        flutter = projects["flutter-beauty-store"]
        self.assertEqual(flutter["category"], "Flutter / mobile app")
        for filename in (
            "pubspec.yaml",
            "lib/main.dart",
            "lib/app.dart",
            "lib/core/theme/app_theme.dart",
            "lib/features/home/presentation/home_screen.dart",
            "lib/features/shop/presentation/shop_screen.dart",
            "lib/features/bag/presentation/bag_screen.dart",
            "lib/features/profile/presentation/profile_screen.dart",
            "test/widget_test.dart",
        ):
            self.assertIn(filename, flutter["files"])

    def test_flutter_source_can_be_read_from_design_library(self):
        project = design_lib.get_project("flutter-beauty-store")
        self.assertIsNotNone(project)
        self.assertIn("runApp(const LumaApp())", project["files"]["lib/main.dart"])
        self.assertIn("NavigationBar", project["files"]["lib/app.dart"])
        self.assertIn("flutter_test", project["files"]["pubspec.yaml"])

    def test_flutter_export_zip_keeps_dart_source_and_project_manifest(self):
        payload, filename = design_lib.project_export("flutter-beauty-store")
        self.assertEqual(filename, "goks-flutter-beauty-store-starter.zip")
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            names = set(archive.namelist())
            self.assertIn("flutter-beauty-store/pubspec.yaml", names)
            self.assertIn("flutter-beauty-store/lib/main.dart", names)
            self.assertIn("flutter-beauty-store/lib/features/shop/presentation/shop_screen.dart", names)
            self.assertIn("flutter-beauty-store/test/widget_test.dart", names)


    def test_project_export_rejects_path_traversal(self):
        with self.assertRaises(ValueError):
            design_lib.project_export("../server")


if __name__ == "__main__":
    unittest.main()
