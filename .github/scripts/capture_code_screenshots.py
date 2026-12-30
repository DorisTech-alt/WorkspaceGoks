"""Capture real, line-numbered code screenshots from the Goks repository.

Run from the repository root:

    python .github/scripts/capture_code_screenshots.py

The script reads the live source files, renders the selected line ranges in
Chromium with a small deterministic highlighter, and writes WebP screenshots
to static/assets/academy. It does not invent code: every image is rendered
directly from the checked-out repository.
"""
from __future__ import annotations

import base64
import json
import pathlib
import re
import sys

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "static" / "assets" / "academy"

SHOTS = [
    {
        "id": "python-isolation",
        "source": "academy_python.py",
        "start": 126,
        "end": 140,
        "out": "code-python-isolation.webp",
        "title": "Isolated Python runner arguments",
        "alt": "Real Goks code from academy_python.py lines 126 to 140 showing Docker network, read-only, capability and resource limits.",
    },
    {
        "id": "sql-authorizer",
        "source": "academy_sql.py",
        "start": 56,
        "end": 78,
        "out": "code-sql-authorizer.webp",
        "title": "Read-only SQL authoriser",
        "alt": "Real Goks code from academy_sql.py lines 56 to 78 showing SELECT validation and the SQLite authorizer.",
    },
    {
        "id": "learning-academy-ui",
        "source": "static/learning-academy.js",
        "start": 171,
        "end": 180,
        "out": "code-learning-academy-ui.webp",
        "title": "Lesson completion state and navigation",
        "alt": "Real Goks code from static/learning-academy.js lines 171 to 180 showing accessible completion state and previous/next lesson controls.",
    },
    {
        "id": "academy-responsive-css",
        "source": "static/learning-academy.css",
        "start": 334,
        "end": 363,
        "out": "code-academy-responsive-css.webp",
        "title": "Responsive Academy layout rules",
        "alt": "Real Goks CSS from static/learning-academy.css lines 334 to 363 showing tablet and phone responsive rules.",
    },
    {
        "id": "academy-accessible-markup",
        "source": "static/index.html",
        "start": 483,
        "end": 500,
        "out": "code-academy-markup.webp",
        "title": "Accessible lesson header and materials menu",
        "alt": "Real Goks HTML from static/index.html lines 483 to 500 showing lesson headings, the materials menu and the completion button.",
    },
    {
        "id": "design-contrast",
        "source": "design_lib.py",
        "start": 41,
        "end": 50,
        "out": "code-design-contrast.webp",
        "title": "WCAG contrast calculation",
        "alt": "Real Goks Python from design_lib.py lines 41 to 50 showing relative luminance and contrast ratio calculations.",
    },
    {
        "id": "task-tuning",
        "source": "model_tuning.py",
        "start": 20,
        "end": 50,
        "out": "code-task-tuning.webp",
        "title": "Bounded task-aware model settings",
        "alt": "Real Goks Python from model_tuning.py lines 20 to 50 showing task profiles, local context and online output limits.",
    },
    {
        "id": "release-compatibility",
        "source": "release_updates.py",
        "start": 13,
        "end": 31,
        "out": "code-release-compatibility.webp",
        "title": "Goks and legacy release asset names",
        "alt": "Real Goks Python from release_updates.py lines 13 to 31 showing Goks asset names and legacy WorkspaceGoks fallback names.",
    },
]

TOKEN_RE = re.compile(
    r"(?P<comment>(?:\/\/|#).*$)"
    r"|(?P<string>\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`)"
    r"|(?P<keyword>\b(?:def|return|if|else|elif|for|while|in|import|from|as|try|except|finally|with|class|and|or|not|is|None|True|False|"
    r"const|let|var|function|new|true|false|null|async|await|export|default|SELECT|FROM|WHERE|JOIN|GROUP|ORDER|BY|LIMIT|WITH|AS|AND|OR|NOT|"
    r"insert|into|values|create|table|int|text|real)\b)"
    r"|(?P<number>\b\d+(?:\.\d+)?\b)"
)


def highlight_line(line: str, language: str) -> str:
    escaped = (
        line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    )
    if language == "html":
        escaped = re.sub(
            r"(&lt;\/?)([a-zA-Z0-9-]+)",
            r"\1<span class='tag'>\2</span>",
            escaped,
        )
        escaped = re.sub(
            r"([a-zA-Z-]+)=(&quot;|')(.*?)\2",
            r"<span class='attr'>\1</span>=\2<span class='str'>\3</span>\2",
            escaped,
        )
        escaped = escaped.replace("&lt;!--", "<span class='com'>&lt;!--").replace(
            "--&gt;", "--&gt;</span>"
        )
        return escaped
    out = []
    pos = 0
    for match in TOKEN_RE.finditer(escaped):
        out.append(escaped[pos : match.start()])
        kind = match.lastgroup
        cls = {"comment": "com", "string": "str", "keyword": "kw", "number": "num"}[kind]
        out.append(f"<span class='{cls}'>{match.group(0)}</span>")
        pos = match.end()
    out.append(escaped[pos:])
    return "".join(out)


def language_for(path: str) -> str:
    if path.endswith(".py"):
        return "py"
    if path.endswith(".js"):
        return "js"
    if path.endswith(".css"):
        return "css"
    if path.endswith(".html"):
        return "html"
    return "txt"


def source_excerpt(spec: dict) -> tuple[str, list[str]]:
    source = ROOT / spec["source"]
    lines = source.read_text(encoding="utf-8").splitlines()
    if spec["start"] < 1 or spec["end"] > len(lines):
        raise ValueError(f"{spec['source']}: line range outside file")
    selected = lines[spec["start"] - 1 : spec["end"]]
    if not any(line.strip() for line in selected):
        raise ValueError(f"{spec['source']}: selected range is empty")
    return source.read_text(encoding="utf-8"), selected


def build_html(spec: dict, selected: list[str]) -> str:
    language = language_for(spec["source"])
    longest = max((len(line) for line in selected), default=1)
    font_size = max(10.5, min(15.5, 1080 / max(longest * 0.602, 1)))
    height = max(360, 188 + len(selected) * round(font_size * 1.5 + 7.5))
    wrap_style = "white-space:pre-wrap;overflow-wrap:anywhere;" if longest > 132 else "white-space:pre;"
    rows = []
    for offset, line in enumerate(selected):
        number = spec["start"] + offset
        rows.append(
            "<div class='row'><span class='ln'>"
            + str(number)
            + "</span><code>"
            + (highlight_line(line, language) or " ")
            + "</code></div>"
        )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><style>
*{{box-sizing:border-box}}
html,body{{margin:0;width:1200px;height:{height}px;overflow:hidden}}
body{{background:#0b1420;font-family:'DejaVu Sans',system-ui,sans-serif;color:#dce8f2}}
.window{{width:1200px;height:{height}px;padding:28px 32px 30px;background:
radial-gradient(900px 320px at 88% 0%,rgba(32,117,132,.22),transparent 70%),#0b1420;display:flex;flex-direction:column}}
.frame{{flex:1;min-height:0;display:flex;flex-direction:column;border:1px solid #2a3d50;border-radius:16px;background:#0e1925;box-shadow:0 28px 70px rgba(0,0,0,.42);overflow:hidden}}
.bar{{display:flex;align-items:center;justify-content:space-between;gap:18px;padding:15px 20px;background:#12202f;border-bottom:1px solid #273a4c}}
.dots{{display:flex;gap:7px}}.dots i{{display:block;width:10px;height:10px;border-radius:50%;background:#385066}}
.dots i:first-child{{background:#d16a4d}}.dots i:nth-child(2){{background:#d2a24c}}.dots i:nth-child(3){{background:#48926b}}
.meta{{min-width:0;text-align:right}}
.meta strong{{display:block;font-size:15px;color:#f1f6fb;letter-spacing:.01em}}
.meta span{{display:block;margin-top:2px;font:12px/1.3 'DejaVu Sans Mono',monospace;color:#8fa6ba}}
.wrap{{flex:1;min-height:0;padding:15px 0 12px;overflow:hidden}}
.code{{font:{font_size:.2f}px/1.5 'DejaVu Sans Mono','Liberation Mono',monospace;letter-spacing:0}}
.row{{display:flex;align-items:flex-start;min-height:23px;padding:0 18px 0 0}}
.row:nth-child(even){{background:rgba(255,255,255,.018)}}
.ln{{flex:none;width:60px;padding-right:16px;color:#50677a;text-align:right;user-select:none}}
code{{{wrap_style}color:#cad8e5}}
.kw{{color:#7fc5f2;font-weight:600}}.str{{color:#c7dd9a}}.com{{color:#6f889c;font-style:italic}}
.num{{color:#e8b483}}.tag{{color:#7fc5f2}}.attr{{color:#d3b5ed}}
.foot{{display:flex;align-items:center;justify-content:space-between;padding:10px 20px;border-top:1px solid #273a4c;background:#101d2b;font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:#7890a5}}
.foot b{{color:#8fc8d1;font-weight:700}}
</style></head><body><div class="window"><div class="frame">
<div class="bar"><div class="dots"><i></i><i></i><i></i></div><div class="meta"><strong>{spec['title']}</strong><span>{spec['source']} · lines {spec['start']}–{spec['end']}</span></div></div>
<div class="wrap"><div class="code">{''.join(rows)}</div></div>
<div class="foot"><span>Real code captured from this Goks repository</span><b>{spec['id']}</b></div>
</div></div></body></html>"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path="/usr/bin/chromium", args=["--no-sandbox"]
        )
        page = browser.new_page(viewport={"width": 1200, "height": 760}, device_scale_factor=1)
        for spec in SHOTS:
            _full_source, selected = source_excerpt(spec)
            markup = build_html(spec, selected)
            height = int(re.search(r"height:(\d+)px", markup).group(1))
            page.set_viewport_size({"width": 1200, "height": height})
            page.set_content(markup, wait_until="load")
            png = page.screenshot(type="png")
            data_url = page.evaluate(
                """async (pngBase64) => {
                  const img = new Image();
                  img.src = 'data:image/png;base64,' + pngBase64;
                  await img.decode();
                  const canvas = document.createElement('canvas');
                  canvas.width = img.naturalWidth; canvas.height = img.naturalHeight;
                  canvas.getContext('2d').drawImage(img, 0, 0);
                  return canvas.toDataURL('image/webp', 0.82);
                }""",
                base64.b64encode(png).decode("ascii"),
            )
            payload = base64.b64decode(data_url.split(",", 1)[1])
            target = OUT / spec["out"]
            target.write_bytes(payload)
            manifest.append(
                {
                    "width": 1200,
                    "height": height,
                    "id": spec["id"],
                    "file": spec["out"],
                    "source": spec["source"],
                    "start_line": spec["start"],
                    "end_line": spec["end"],
                    "title": spec["title"],
                    "alt": spec["alt"],
                    "bytes": len(payload),
                    "captured_by": ".github/scripts/capture_code_screenshots.py",
                }
            )
            print(f"{target.relative_to(ROOT)}: {len(payload)} bytes")
        browser.close()
    (OUT / "provenance.json").write_text(
        json.dumps({"screenshots": manifest}, indent=2) + "\n", encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
