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

    def test_depth_script_is_linked_and_renders_deep_sections(self):
        import json
        html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        script = (ROOT / "static" / "learning-academy.js").read_text(encoding="utf-8")
        css = (ROOT / "static" / "learning-academy.css").read_text(encoding="utf-8")
        self.assertIn('/static/learning-academy-depth.js', html)
        self.assertIn('id="academy-lesson-depth"', html)
        for feature in ("lessonDepth", "depthText", "renderDepth", "depthMarkdown", "depthAsset"):
            with self.subTest(feature=feature):
                self.assertIn(feature, script)
        # Depth sections are rendered into the lesson panel and counted in read time.
        self.assertIn("renderDepth(entry)", script)
        self.assertIn("depthText(depth)", script)
        for heading in ("Deep dive", "More worked examples", "Common mistakes",
                        "Stretch task", "Interview questions with model answers",
                        "Real code from this repository"):
            with self.subTest(heading=heading):
                self.assertIn(heading, script)
        for selector in (".academy-lesson-depth", ".academy-depth-prose",
                         ".academy-example-grid", ".academy-pitfalls",
                         ".academy-interview-item", ".academy-walkthrough-figure"):
            with self.subTest(selector=selector):
                self.assertIn(selector, css)

    def test_every_lesson_has_structured_depth_content(self):
        import json
        import re
        depth_src = (ROOT / "static" / "learning-academy-depth.js").read_text(encoding="utf-8")
        academy_src = (ROOT / "static" / "learning-academy.js").read_text(encoding="utf-8")
        start = depth_src.index("{", depth_src.index("window.GoksLessonDepth"))
        depth, _ = json.JSONDecoder().raw_decode(depth_src[start:])

        # Course ids in the depth file match the course ids defined in the academy
        # (courses are declared in the array literal and the SQL course is pushed).
        academy_courses = set(re.findall(r'id:"([a-z-]+)",title:"', academy_src))
        self.assertEqual(len(academy_courses), 9)
        self.assertEqual(set(depth.keys()), academy_courses)

        lesson_titles = 0
        for course_id, lessons in depth.items():
            for title, entry in lessons.items():
                lesson_titles += 1
                label = f"{course_id}/{title}"
                # The lesson title must exist in the academy course data.
                self.assertIn(f'title:"{title}"', academy_src, label)
                self.assertGreaterEqual(len(entry.get("deepDive", [])), 2, label)
                self.assertGreaterEqual(len(entry.get("steps", [])), 3, label)
                examples = entry.get("examples", [])
                self.assertEqual(len(examples), 2, label)
                for ex in examples:
                    for key in ("title", "code", "output", "note"):
                        self.assertIn(key, ex, label)
                        self.assertTrue(str(ex[key]).strip(), f"{label} example {key} empty")
                self.assertGreaterEqual(len(entry.get("pitfalls", [])), 3, label)
                stretch = entry.get("stretch", {})
                for key in ("task", "hint", "solution"):
                    self.assertTrue(str(stretch.get(key, "")).strip(), f"{label} stretch {key}")
                interview = entry.get("interview", [])
                self.assertGreaterEqual(len(interview), 3, label)
                for qa in interview:
                    self.assertTrue(str(qa.get("q", "")).strip(), label)
                    self.assertTrue(str(qa.get("a", "")).strip(), label)
        self.assertEqual(lesson_titles, 46)

    def test_depth_walkthroughs_reference_real_captured_screenshots(self):
        import json
        depth_src = (ROOT / "static" / "learning-academy-depth.js").read_text(encoding="utf-8")
        start = depth_src.index("{", depth_src.index("window.GoksLessonDepth"))
        depth, _ = json.JSONDecoder().raw_decode(depth_src[start:])
        provenance = json.loads((ROOT / "static" / "assets" / "academy" / "provenance.json").read_text(encoding="utf-8"))
        # Depth data stores asset paths relative to static/assets/, so walkthrough
        # screenshots are prefixed with the academy/ directory.
        by_file = {f"academy/{row['file']}": row for row in provenance["screenshots"]}
        walkthrough_count = 0
        for course_id, lessons in depth.items():
            for title, entry in lessons.items():
                walk = entry.get("walkthrough")
                if not walk:
                    continue
                walkthrough_count += 1
                label = f"{course_id}/{title}"
                image = walk["image"]
                self.assertTrue(image.startswith("academy/"), f"{label}: {image} not academy-prefixed")
                self.assertIn(image, by_file, f"{label}: {image} not in provenance")
                row = by_file[image]
                # The screenshot must come from a real source file in the repo.
                self.assertTrue((ROOT / row["source"]).is_file(), f"{label}: missing source {row['source']}")
                self.assertEqual(walk["lines"], f"{row['start_line']}–{row['end_line']}", label)
                self.assertEqual(walk["alt"], row["alt"], label)
                for key in ("title", "source", "caption"):
                    self.assertTrue(str(walk.get(key, "")).strip(), f"{label} walkthrough {key}")
                self.assertGreaterEqual(len(walk.get("points", [])), 3, label)
        # Every captured screenshot is used by at least one lesson.
        self.assertGreaterEqual(walkthrough_count, 8)
        used = {entry["walkthrough"]["image"] for lessons in depth.values()
                for entry in lessons.values() if entry.get("walkthrough")}
        self.assertEqual(used, set(by_file.keys()))

    def test_depth_figures_use_real_licensed_photos_with_credits(self):
        import json
        depth_src = (ROOT / "static" / "learning-academy-depth.js").read_text(encoding="utf-8")
        start = depth_src.index("{", depth_src.index("window.GoksLessonDepth"))
        depth, _ = json.JSONDecoder().raw_decode(depth_src[start:])
        design_credits = json.loads((ROOT / "static" / "assets" / "design" / "credits.json").read_text(encoding="utf-8"))
        # Depth data stores photo figures relative to static/assets/, prefixed design/.
        credit_files = {f"design/{row['file']}" for row in design_credits["photos"]}
        figure_count = 0
        for lessons in depth.values():
            for entry in lessons.values():
                fig = entry.get("figure")
                if not fig:
                    continue
                figure_count += 1
                self.assertTrue(fig["image"].startswith("design/"), f"figure {fig['image']} not design-prefixed")
                self.assertIn(fig["image"], credit_files, f"figure {fig['image']} missing from design credits")
                self.assertTrue(str(fig.get("alt", "")).strip())
                self.assertTrue(str(fig.get("caption", "")).strip())
                self.assertTrue(str(fig.get("credit", "")).strip())
        self.assertGreaterEqual(figure_count, 1)

    def test_lesson_downloads_include_depth_content(self):
        script = (ROOT / "static" / "learning-academy.js").read_text(encoding="utf-8")
        # The Markdown export must weave depth sections into the lesson notes.
        self.assertIn("depthMarkdown(depth)", script)
        for marker in ("### Deep dive", "### Worked example", "### Stretch task",
                       "### Interview questions with model answers", "### Common mistakes"):
            with self.subTest(marker=marker):
                self.assertIn(marker, script)

if __name__ == "__main__":
    unittest.main()
