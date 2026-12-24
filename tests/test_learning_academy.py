from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_learning_academy_is_linked_from_main_navigation():
    html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    assert 'id="learningBtn"' in html
    assert 'id="academy"' in html
    assert 'id="academy-back"' in html
    assert '/static/learning-academy.js' in html
    assert '/static/learning-academy.css' in html


def test_learning_academy_has_requested_starter_subjects():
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
        assert course_id in script


def test_lessons_teach_plain_english_and_industry_terms():
    script = (ROOT / "static" / "learning-academy.js").read_text(encoding="utf-8")
    for field in ("simple:", "terms:", "practice:", "questions:", "code:"):
        assert field in script
    assert "Industry words you should know" in (ROOT / "static" / "index.html").read_text(encoding="utf-8")
    assert "Questions people may ask you" in (ROOT / "static" / "index.html").read_text(encoding="utf-8")


def test_learning_progress_is_local_and_notes_are_downloadable():
    script = (ROOT / "static" / "learning-academy.js").read_text(encoding="utf-8")
    assert "workspacegoks:learning-progress:v1" in script
    assert "academy-download-notes" in script
    assert "URL.createObjectURL" in script
    assert "text/markdown" in script


def test_learning_academy_respects_hidden_state_and_small_screens():
    css = (ROOT / "static" / "learning-academy.css").read_text(encoding="utf-8")
    assert "#academy[hidden]" in css
    assert "@media(max-width:700px)" in css
