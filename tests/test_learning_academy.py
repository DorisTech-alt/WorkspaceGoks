"""Regression checks for the Goks Learning Academy's static learning experience."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class LearningAcademyTests(unittest.TestCase):
    def test_learning_page_loads_its_assets(self):
        page = (ROOT / "static" / "learning.html").read_text(encoding="utf-8")
        self.assertIn('/static/learning.css', page)
        self.assertIn('/static/learning.js', page)
        self.assertIn('id="course-grid"', page)
        self.assertIn('id="lesson-view"', page)

    def test_workspace_has_learning_academy_navigation(self):
        page = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="learningBtn"', page)
        self.assertIn('/static/learning.html', page)

    def test_curriculum_includes_core_paths_and_workplace_terms(self):
        script = (ROOT / "static" / "learning.js").read_text(encoding="utf-8")
        for course in (
            "Python programming", "HTML, CSS and JavaScript",
            "Mathematics for computing", "Data science foundations",
            "Machine learning foundations", "Professional software engineering",
            "Advanced data science and AI",
        ):
            self.assertIn(course, script)
        for phrase in (
            "How this is used at work", "Know the real term",
            "Mark lesson complete", "goks-learning-progress",
            "goks-learning-theme",
        ):
            self.assertIn(phrase, script)

    def test_course_content_uses_plain_language_and_real_terms(self):
        script = (ROOT / "static" / "learning.js").read_text(encoding="utf-8")
        lowered = script.lower()
        for term in (
            "syntax", "debugging", "data type", "version control",
            "feature", "training", "deployment", "mlops",
        ):
            self.assertIn(term, lowered)


if __name__ == "__main__":
    unittest.main()
