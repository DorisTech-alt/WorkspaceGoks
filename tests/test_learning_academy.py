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
        for directive in ("connect-src", "form-action", "object-src", "base-uri", "frame-src"):
            with self.subTest(csp_directive=directive):
                self.assertIn(directive, script)
        self.assertNotIn('sandbox="allow-scripts allow-same-origin"', html)


    def test_practice_tools_are_limited_to_supported_course_types(self):
        script = (ROOT / "static" / "learning-academy.js").read_text(encoding="utf-8")
        self.assertIn('webPractice.hidden=!["html","css","javascript"].includes(c.id)', script)
        self.assertIn('sqlPractice.hidden=c.id!=="sql"', script)
        self.assertIn('pythonPractice.hidden=!["python","data-science","machine-learning"].includes(c.id)', script)


    def test_advanced_machine_learning_course_covers_real_world_evaluation(self):
        script = (ROOT / "static" / "learning-academy.js").read_text(encoding="utf-8")
        for topic in ("Confusion matrix and classification metrics",
                      "Cross-validation and data pipelines",
                      "Class imbalance and decision thresholds",
                      "Deployment, drift and model monitoring"):
            with self.subTest(topic=topic):
                self.assertIn(topic, script)
        self.assertIn("precision_recall_curve", script)
        self.assertIn("cross_val_score", script)

    def test_quizzes_explain_answers_and_projects_have_assessable_rubrics(self):
        script = (ROOT / "static" / "learning-academy.js").read_text(encoding="utf-8")
        for feature in ("quizExplanations", "academy-quiz-scores:v1", "academy-quiz-feedback",
                        "projectRubrics", "data-rubric", "data-evidence"):
            with self.subTest(feature=feature):
                self.assertIn(feature, script)
        css = (ROOT / "static" / "learning-academy.css").read_text(encoding="utf-8")
        self.assertIn(".academy-rubric", css)

    def test_python_practice_is_available_for_data_science_and_machine_learning(self):
        script = (ROOT / "static" / "learning-academy.js").read_text(encoding="utf-8")
        self.assertIn('"data-science","machine-learning"', script)
        self.assertIn("pythonStarters", script)
        self.assertIn('saved["python:"+c.id]', script)

    def test_sql_course_and_read_only_practice_are_available(self):
        script = (ROOT / "static" / "learning-academy.js").read_text(encoding="utf-8")
        html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id:"sql",title:"SQL and databases"', script)
        self.assertIn('id="academy-sql-editor"', html)
        self.assertIn('id="academy-run-sql"', html)
        self.assertIn('fetch("/api/academy/sql"', script)
        self.assertIn("Only SELECT queries", (ROOT / "academy_sql.py").read_text(encoding="utf-8"))

    def test_academy_has_course_outline_lesson_navigation_and_materials_menu(self):
        script = (ROOT / "static" / "learning-academy.js").read_text(encoding="utf-8")
        html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        css = (ROOT / "static" / "learning-academy.css").read_text(encoding="utf-8")
        for element_id in (
            "academy-course-category",
            "academy-course-modules",
            "academy-module-count",
            "academy-lesson-meta",
            "academy-copy-example",
            "academy-prev-lesson",
            "academy-next-lesson",
            "academy-prev-lesson-title",
            "academy-next-lesson-title",
        ):
            with self.subTest(element=element_id):
                self.assertIn('id="' + element_id + '"', html)
        for feature in (
            "courseEntries",
            "renderModules",
            "restoreLocation",
            "saveLocation",
            "goLesson",
            "workspacegoks:academy-location:v1",
            "Success criteria",
            "lessonView(entry,keepActivities)",
        ):
            with self.subTest(feature=feature):
                self.assertIn(feature, script)
        for class_name in (
            ".academy-curriculum",
            ".academy-lesson-meta",
            ".academy-lesson-footer",
            ".academy-materials-menu",
            ".academy-project-kicker",
        ):
            with self.subTest(selector=class_name):
                self.assertIn(class_name, css)

if __name__ == "__main__":
    unittest.main()
