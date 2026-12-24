from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class LearningAcademyTests(unittest.TestCase):
    def test_learning_academy_is_linked_from_main_navigation(self):
        html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="learningBtn"', html)
        self.assertIn('id="academy"', html)
        self.assertIn('id="academy-back"', html)
        self.assertIn('/static/learning-academy.js', html)
        self.assertIn('/static/learning-academy.css', html)

    def test_learning_academy_has_requested_starter_subjects(self):
        script = (ROOT / "static" / "learning-academy.js").read_text(encoding="utf-8")
        for course_id in (
            'id:"python"',
            'id:"html"',
            'id:"css"',
            'id:"javascript"',
            'id:"math"',
            'id:"data-science"',
            'id:"machine-learning"',
            'id:"engineering"',
        ):
            with self.subTest(course=course_id):
                self.assertIn(course_id, script)

    def test_lessons_teach_plain_english_and_industry_terms(self):
        script = (ROOT / "static" / "learning-academy.js").read_text(encoding="utf-8")
        html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        for field in ("simple:", "terms:", "practice:", "questions:", "code:"):
            with self.subTest(field=field):
                self.assertIn(field, script)
        self.assertIn("Industry words you should know", html)
        self.assertIn("Questions people may ask you", html)

    def test_learning_progress_is_local_and_notes_are_downloadable(self):
        script = (ROOT / "static" / "learning-academy.js").read_text(encoding="utf-8")
        self.assertIn("workspacegoks:learning-progress:v1", script)
        self.assertIn("academy-download-notes", script)
        self.assertIn("academy-download-pack", script)
        self.assertIn("academy-download-formulas", script)
        self.assertIn("downloadFormulaSheet", script)
        self.assertIn("URL.createObjectURL", script)
        self.assertIn("text/markdown", script)

    def test_learning_academy_respects_hidden_state_and_small_screens(self):
        css = (ROOT / "static" / "learning-academy.css").read_text(encoding="utf-8")
        self.assertIn("#academy[hidden]", css)
        self.assertIn("@media(max-width:700px)", css)



    def test_interactive_practice_quizzes_projects_and_advanced_data_science(self):
        script = (ROOT / "static" / "learning-academy.js").read_text(encoding="utf-8")
        html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        for feature in ("quizBank", "projectBank", "runStudentPreview",
                        "Statistical inference and confidence intervals", "Experiment design and A/B testing",
                        "Time-series analysis and forecasting", "Responsible data practice and privacy"):
            with self.subTest(feature=feature):
                self.assertIn(feature, script)
        self.assertIn('sandbox="allow-scripts"', html)
        self.assertIn('id="academy-code-preview"', html)
        self.assertIn("Content-Security-Policy", script)


    def test_interactive_practice_quizzes_projects_and_advanced_data_science(self):
        script = (ROOT / "static" / "learning-academy.js").read_text(encoding="utf-8")
        html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        for feature in ("quizBank", "projectBank", "runStudentPreview",
                        "Statistical inference and confidence intervals", "Experiment design and A/B testing",
                        "Time-series analysis and forecasting", "Responsible data practice and privacy"):
            with self.subTest(feature=feature):
                self.assertIn(feature, script)
        self.assertIn('sandbox="allow-scripts"', html)
        self.assertIn('id="academy-code-preview"', html)
        self.assertIn("Content-Security-Policy", script)


if __name__ == "__main__":
    unittest.main()

    def test_interactive_practice_quizzes_projects_and_advanced_data_science(self):
        script = (ROOT / "static" / "learning-academy.js").read_text(encoding="utf-8")
        html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        for feature in ("quizBank", "projectBank", "runStudentPreview", "sandbox=\\"allow-scripts\\"",
                        "Statistical inference and confidence intervals", "Experiment design and A/B testing",
                        "Time-series analysis and forecasting", "Responsible data practice and privacy"):
            with self.subTest(feature=feature):
                self.assertIn(feature, script if feature != "sandbox=\\"allow-scripts\\"" else html)
        self.assertIn('id="academy-code-preview"', html)
        self.assertIn("Content-Security-Policy", script)
