"""Goks design library: tokens, components, accessibility checks, proposals and developer exports.

Everything lives as plain files in libraries/design-system so people and other AI tools can read and edit them.
"""
import html as _html
import io
import json
import re
import sys
import time
import zipfile
from html.parser import HTMLParser

from paths import DATA

LIB = DATA / "libraries" / "design-system"
COMPONENTS = LIB / "components"
VERSIONS = LIB / "versions"
PROPOSALS = LIB / "proposals"
for _d in (COMPONENTS, VERSIONS, PROPOSALS):
    _d.mkdir(parents=True, exist_ok=True)

CATEGORY_ORDER = ["Foundations", "Controls", "Feedback", "Navigation", "Layout and data", "Goks", "Pages and flows"]
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9\-]{0,40}$")


# ---------- tokens ----------
def load_tokens() -> dict:
    return json.loads((LIB / "tokens.json").read_text("utf-8"))


def _luminance(hexcolor: str) -> float:
    h = hexcolor.lstrip("#")
    ch = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in ch]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return round((hi + 0.05) / (lo + 0.05), 2)


# (foreground token, background token, minimum ratio, plain description)
CONTRAST_CHECKS = [
    ("ink", "bg", 4.5, "Body text on the page"),
    ("ink", "surface", 4.5, "Body text on cards"),
    ("inkMuted", "bg", 4.5, "Secondary text on the page"),
    ("inkMuted", "surface", 4.5, "Secondary text on cards"),
    ("inkMuted", "surfaceAlt", 4.5, "Secondary text on tinted areas"),
    ("accent", "bg", 4.5, "Links and accent text on the page"),
    ("accent", "surface", 4.5, "Links and accent text on cards"),
    ("onAccent", "accent", 4.5, "Text on primary buttons"),
    ("onDanger", "danger", 4.5, "Text on danger buttons"),
    ("success", "surface", 4.5, "Success text"),
    ("warning", "surface", 4.5, "Warning text"),
    ("danger", "surface", 4.5, "Error text"),
    ("focus", "bg", 3.0, "Keyboard focus ring"),
    ("border", "surface", 3.0, "Input and button borders on cards"),
    ("border", "bg", 3.0, "Input and button borders on the page"),
]


def contrast_report(tokens: dict = None) -> list:
    t = tokens or load_tokens()
    rows = []
    for theme in ("light", "dark"):
        c = t["color"][theme]
        for fg, bg, minimum, label in CONTRAST_CHECKS:
            ratio = contrast(c[fg], c[bg])
            rows.append({"theme": theme, "fg": fg, "bg": bg, "ratio": ratio, "minimum": minimum,
                         "label": label, "passes": ratio >= minimum})
    return rows


def _color_vars(colors: dict) -> str:
    return "".join(f"  --gk-color-{k}: {v};\n" for k, v in colors.items())


def tokens_css(tokens: dict = None) -> str:
    t = tokens or load_tokens()
    shared = "".join(f"  --gk-text-{k}: {v}rem;\n" for k, v in t["type"]["scale"].items())
    shared += "".join(f"  --gk-space-{k}: {v / 16:g}rem;\n" for k, v in t["space"].items())
    shared += "".join(f"  --gk-radius-{k}: {v}px;\n" for k, v in t["radius"].items())
    shared += "".join(f"  --gk-motion-{k}: {v};\n" for k, v in t["motion"].items())
    shared += f"  --gk-font-sans: {t['type']['fontSans']};\n  --gk-font-mono: {t['type']['fontMono']};\n"
    return (f"/* Goks design tokens {t['version']} */\n:root {{\n{shared}{_color_vars(t['color']['light'])}}}\n"
            f"[data-theme=\"dark\"] {{\n{_color_vars(t['color']['dark'])}}}\n"
            f"@media (prefers-color-scheme: dark) {{\n  :root:not([data-theme=\"light\"]) {{\n"
            f"{_color_vars(t['color']['dark'])}  }}\n}}\n")


def tokens_json_text(tokens: dict = None) -> str:
    return json.dumps(tokens or load_tokens(), indent=2) + "\n"


def _dart(hexcolor: str) -> str:
    return "Color(0xFF" + hexcolor.lstrip("#").upper() + ")"


def theme_dart(tokens: dict = None) -> str:
    t = tokens or load_tokens()

    def scheme(theme: str, brightness: str) -> str:
        c = t["color"][theme]
        return (f"ColorScheme(\n    brightness: Brightness.{brightness},\n"
                f"    primary: {_dart(c['accent'])},\n    onPrimary: {_dart(c['onAccent'])},\n"
                f"    secondary: {_dart(c['accent'])},\n    onSecondary: {_dart(c['onAccent'])},\n"
                f"    error: {_dart(c['danger'])},\n    onError: {_dart(c['onDanger'])},\n"
                f"    surface: {_dart(c['surface'])},\n    onSurface: {_dart(c['ink'])},\n"
                f"    outline: {_dart(c['border'])},\n    outlineVariant: {_dart(c['line'])},\n  )")

    spacing = "".join(f"  static const double space{k} = {v};\n" for k, v in t["space"].items())
    radius = "".join(f"  static const double {k} = {v};\n" for k, v in t["radius"].items())
    sizes = "".join(f"  static const double {k} = {round(v * 16, 2):g};\n" for k, v in t["type"]["scale"].items())
    return f"""// Generated from the Goks design tokens, version {t['version']}.
// Do not edit by hand. Change tokens.json and export again.
import 'package:flutter/material.dart';

class GoksSpacing {{
{spacing}}}

class GoksRadius {{
{radius}}}

class GoksTextSize {{
{sizes}}}

class GoksStatusColors {{
  const GoksStatusColors({{required this.success, required this.warning}});
  final Color success;
  final Color warning;
  static const light = GoksStatusColors(success: {_dart(t['color']['light']['success'])}, warning: {_dart(t['color']['light']['warning'])});
  static const dark = GoksStatusColors(success: {_dart(t['color']['dark']['success'])}, warning: {_dart(t['color']['dark']['warning'])});
}}

ThemeData _buildTheme(ColorScheme scheme, Color background, Color line) {{
  return ThemeData(
    useMaterial3: true,
    colorScheme: scheme,
    scaffoldBackgroundColor: background,
    dividerColor: line,
    visualDensity: VisualDensity.standard,
    materialTapTargetSize: MaterialTapTargetSize.padded,
  );
}}

final ThemeData goksLightTheme = _buildTheme(
  {scheme('light', 'light')},
  {_dart(t['color']['light']['bg'])},
  {_dart(t['color']['light']['line'])},
);

final ThemeData goksDarkTheme = _buildTheme(
  {scheme('dark', 'dark')},
  {_dart(t['color']['dark']['bg'])},
  {_dart(t['color']['dark']['line'])},
);
"""


# ---------- components ----------
def _slug_ok(name: str) -> bool:
    return bool(NAME_RE.match(name or ""))


def get_component(name: str):
    if not _slug_ok(name):
        return None
    f = COMPONENTS / f"{name}.json"
    return json.loads(f.read_text("utf-8")) if f.exists() else None


def all_components() -> list:
    out = []
    for f in COMPONENTS.glob("*.json"):
        try:
            out.append(json.loads(f.read_text("utf-8")))
        except ValueError:
            pass
    order = {c: i for i, c in enumerate(CATEGORY_ORDER)}
    return sorted(out, key=lambda c: (order.get(c.get("category"), 99), c.get("title", "")))


def list_components() -> list:
    keys = ("name", "title", "category", "kind", "status", "version", "purpose")
    return [{k: c.get(k, "") for k in keys} for c in all_components()]


def search(query: str, limit: int = 6) -> list:
    words = {w for w in re.findall(r"[a-z0-9]{2,}", (query or "").lower())}
    scored = []
    for c in all_components():
        hay = {"name": c["name"] + " " + c.get("title", ""), "purpose": c.get("purpose", ""),
               "rest": c.get("category", "") + " " + c.get("usage", "") + " " + " ".join(c.get("related", []))}
        score = 0
        for w in words:
            score += 4 * (w in hay["name"].lower()) + 2 * (w in hay["purpose"].lower()) + (w in hay["rest"].lower())
        if score or not words:
            scored.append((score, c))
    return [c for _, c in sorted(scored, key=lambda x: -x[0])[:limit]]


BASE_CSS = """*{box-sizing:border-box}
body{margin:0;padding:var(--gk-space-4);background:var(--gk-color-bg);color:var(--gk-color-ink);
font:var(--gk-text-md)/1.55 var(--gk-font-sans)}
h1,h2,h3{line-height:1.25;margin:0 0 var(--gk-space-2)}
.gk-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
"""


def stylesheet() -> str:
    parts = [c.get("css", "") for c in all_components() if c.get("status") == "approved"]
    return "\n".join(p for p in parts if p.strip())


def preview_html(name: str, theme: str = "light"):
    c = get_component(name)
    if not c:
        return None
    theme = theme if theme in ("light", "dark") else "light"
    return (f'<!doctype html><html lang="en" data-theme="{theme}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{_html.escape(c["title"])}</title>'
            f"<style>{tokens_css()}{BASE_CSS}{stylesheet()}</style></head><body>{c['html']}</body></html>")


def _bump(version: str) -> str:
    try:
        major, minor, _ = (int(x) for x in version.split("."))
    except ValueError:
        return "1.0.0"
    return f"{major}.{minor + 1}.0"


def save_component(data: dict) -> dict:
    """Saves an approved component. The caller is the approval: the user pressing Save, or approving a proposal."""
    name = (data.get("name") or "").strip().lower()
    if not _slug_ok(name):
        raise ValueError("Use a short name with lowercase letters, numbers and dashes, for example date-picker.")
    if not (data.get("title") or "").strip() or not (data.get("html") or "").strip():
        raise ValueError("A component needs a title and HTML.")
    old = get_component(name)
    comp = {
        "name": name, "title": data["title"].strip(), "category": data.get("category") or (old or {}).get("category", "Controls"),
        "kind": data.get("kind") or (old or {}).get("kind", "component"), "status": "approved",
        "version": _bump(old["version"]) if old else "1.0.0",
        "purpose": data.get("purpose", "").strip(), "html": data["html"], "css": data.get("css", ""),
        "usage": data.get("usage", ""), "accessibility": [x for x in data.get("accessibility", []) if str(x).strip()],
        "responsive": data.get("responsive", (old or {}).get("responsive", "")),
        "avoid": [x for x in data.get("avoid", (old or {}).get("avoid", [])) if str(x).strip()],
        "related": data.get("related", (old or {}).get("related", [])),
        "license": data.get("license") or (old or {}).get("license", "Project-owned"),
        "source": data.get("source") or (old or {}).get("source", "Goks design system"),
        "previewHeight": data.get("previewHeight", (old or {}).get("previewHeight", 260)),
        "defaultSize": data.get("defaultSize", (old or {}).get("defaultSize", "desktop")),
        "updated": time.strftime("%Y-%m-%d"),
    }
    if old:
        (VERSIONS / name).mkdir(exist_ok=True)
        (VERSIONS / name / f"{old['version']}.json").write_text(json.dumps(old, indent=2), "utf-8")
    (COMPONENTS / f"{name}.json").write_text(json.dumps(comp, indent=2), "utf-8")
    return {"name": name, "version": comp["version"]}


def version_history(name: str) -> list:
    d = VERSIONS / name
    return sorted(p.stem for p in d.glob("*.json")) if d.is_dir() and _slug_ok(name) else []


# ---------- accessibility and token checks ----------
VOID = {"img", "input", "br", "hr", "meta", "link", "source", "col", "area", "wbr"}
NON_TEXT_INPUTS = {"hidden", "submit", "button", "reset", "image"}


class _Scan(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.els = [], []

    def handle_starttag(self, tag, attrs):
        el = {"tag": tag, "a": dict(attrs), "text": "", "in_label": any(s["tag"] == "label" for s in self.stack),
              "hidden": any(s["a"].get("aria-hidden") == "true" for s in self.stack) or dict(attrs).get("aria-hidden") == "true"}
        self.els.append(el)
        if tag not in VOID:
            self.stack.append(el)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID and self.stack and self.stack[-1]["tag"] == tag:
            self.stack.pop()

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i]["tag"] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if self.stack and not self.stack[-1]["hidden"]:
            for el in self.stack:
                el["text"] += data


def check_html(markup: str) -> list:
    """Static accessibility checks. They catch common mistakes but do not replace testing with a screen reader."""
    p = _Scan()
    p.feed(markup or "")
    issues = []

    def add(level, message, tag):
        issues.append({"level": level, "message": message, "where": f"<{tag}>"})

    labelled = {e["a"].get("for") for e in p.els if e["tag"] == "label" and e["a"].get("for")}
    seen_ids, last_heading = set(), 0
    for e in p.els:
        t, a = e["tag"], e["a"]
        name = (e["text"].strip() or a.get("aria-label") or a.get("aria-labelledby") or a.get("title") or "").strip()
        if a.get("id"):
            if a["id"] in seen_ids:
                add("error", f'The id "{a["id"]}" is used twice, which breaks label and description links.', t)
            seen_ids.add(a["id"])
        if t == "img" and "alt" not in a:
            add("error", 'This image has no alt text. Describe it, or use alt="" if it is only decoration.', t)
        if t == "svg" and not e["hidden"] and not (a.get("aria-label") or a.get("aria-labelledby") or a.get("role")):
            add("warning", 'This graphic has no name. Hide it with aria-hidden="true" or give it an aria-label.', t)
        if (t == "button" or (t == "a" and "href" in a) or a.get("role") == "button") and not name:
            add("error", "This control has no visible text or accessible name, so a screen reader cannot announce it.", t)
        if t in ("input", "select", "textarea") and a.get("type", "text") not in NON_TEXT_INPUTS:
            if not (a.get("aria-label") or a.get("aria-labelledby") or a.get("id") in labelled or e["in_label"]):
                add("error", "This form field has no label. Connect a <label for> to it, or add aria-label.", t)
        if (t == "dialog" or a.get("role") in ("dialog", "alertdialog")) and not (a.get("aria-label") or a.get("aria-labelledby")):
            add("error", "This dialog has no name. Add aria-labelledby that points to its heading.", t)
        if t == "table" and not (a.get("aria-label") or a.get("aria-labelledby")) and not any(
                x["tag"] == "caption" for x in p.els):
            add("warning", "This table has no caption or label that says what it shows.", t)
        if re.fullmatch(r"h[1-6]", t):
            level = int(t[1])
            if last_heading and level > last_heading + 1:
                add("warning", f"The heading jumps from level {last_heading} to level {level}. Keep headings in order.", t)
            last_heading = level
        if a.get("tabindex", "0").lstrip("-").isdigit() and int(a.get("tabindex", "0")) > 0:
            add("warning", "A positive tabindex changes the natural keyboard order. Use 0 or -1.", t)
        if "onclick" in a and t in ("div", "span") and not (a.get("role") and "tabindex" in a):
            add("warning", "A click handler on a non-interactive element is not reachable by keyboard. Use a <button>.", t)
        if "style" in a and re.search(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", a["style"]):
            add("warning", "Fixed colours in a style attribute skip the design tokens. Use var(--gk-color-...).", t)
    return issues


def check_css(css: str) -> list:
    issues = []
    if re.search(r"#[0-9a-fA-F]{3,8}\b|(?<![\w-])rgba?\(", css or ""):
        issues.append({"level": "warning", "where": "css",
                       "message": "Fixed colours skip the design tokens and break dark mode. Use var(--gk-color-...)."})
    if re.search(r"outline\s*:\s*(none|0)\b", css or "") and "focus-visible" not in (css or ""):
        issues.append({"level": "error", "where": "css",
                       "message": "Removing the focus outline hides where the keyboard is. Add a :focus-visible style."})
    if re.search(r"font-size\s*:\s*\d+(\.\d+)?px", css or ""):
        issues.append({"level": "warning", "where": "css",
                       "message": "Pixel font sizes ignore the user's text size setting. Use rem and the --gk-text-* tokens."})
    return issues


def check_all(markup: str, css: str = "") -> list:
    return check_html(markup) + check_css(css)


# ---------- proposals (the assistant suggests, the user approves) ----------
def propose(data: dict, reason: str = "") -> dict:
    name = (data.get("name") or "").strip().lower()
    if not _slug_ok(name):
        raise ValueError("Use a short name with lowercase letters, numbers and dashes.")
    issues = check_all(data.get("html", ""), data.get("css", ""))
    errors = [i for i in issues if i["level"] == "error"]
    if errors:
        return {"saved": False, "issues": issues}
    pid = f"{int(time.time())}-{name}"
    rec = {"id": pid, "status": "pending", "created": time.strftime("%Y-%m-%d %H:%M"), "reason": reason,
           "issues": issues, "component": {**data, "name": name}, "isUpdate": get_component(name) is not None}
    (PROPOSALS / f"{pid}.json").write_text(json.dumps(rec, indent=2), "utf-8")
    return {"saved": True, "id": pid, "issues": issues}


def _proposal_file(pid: str):
    return PROPOSALS / (re.sub(r"[^\w\-]", "", pid) + ".json")


def list_proposals() -> list:
    out = []
    for f in sorted(PROPOSALS.glob("*.json")):
        try:
            rec = json.loads(f.read_text("utf-8"))
        except ValueError:
            continue
        if rec.get("status") == "pending":
            out.append(rec)
    return out


def decide(pid: str, approve: bool) -> dict:
    f = _proposal_file(pid)
    if not f.exists():
        raise ValueError("That proposal no longer exists.")
    rec = json.loads(f.read_text("utf-8"))
    result = {}
    if approve:
        result = save_component(rec["component"])
    rec["status"] = "approved" if approve else "rejected"
    rec["decided"] = time.strftime("%Y-%m-%d %H:%M")
    f.write_text(json.dumps(rec, indent=2), "utf-8")
    return result


# ---------- developer export ----------
def build_export():
    t = load_tokens()
    comps = [c for c in all_components() if c.get("status") == "approved"]
    css_all = tokens_css(t) + BASE_CSS + stylesheet()
    files = {
        "tokens.json": tokens_json_text(t), "tokens.css": tokens_css(t), "goks_theme.dart": theme_dart(t),
        "components.css": BASE_CSS + stylesheet(),
    }
    docs = [f"# Goks design system {t['version']}\n", "Reusable interface parts. Use the tokens, not fixed colours.\n"]
    catalog = ""
    for c in comps:
        files[f"components/{c['name']}.html"] = c["html"] + "\n"
        docs.append(f"\n## {c['title']} (v{c['version']})\n\n{c.get('purpose', '')}\n")
        if c.get("usage"):
            docs.append(f"\n**Usage.** {c['usage']}\n")
        if c.get("accessibility"):
            docs.append("\n**Accessibility**\n\n" + "\n".join(f"- {x}" for x in c["accessibility"]) + "\n")
        if c.get("avoid"):
            docs.append("\n**Avoid**\n\n" + "\n".join(f"- {x}" for x in c["avoid"]) + "\n")
        catalog += f'<section><h2>{_html.escape(c["title"])}</h2>{c["html"]}</section><hr>'
    files["README.md"] = "".join(docs)
    secret_patterns = [r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----", r"(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{24,}|AKIA[0-9A-Z]{16})", r"(?i)(?:api[_-]?key|access[_-]?token|refresh[_-]?token|password|secret)\s*[:=]\s*[\"'](?!\$\{)(?!your-|example|placeholder|changeme)[A-Za-z0-9_./+=-]{12,}[\"']"]
    for output_name, output_text in files.items():
        if any(re.search(pattern, output_text) for pattern in secret_patterns):
            raise ValueError(f"Export blocked: {output_name} appears to contain a private key or recognized credential. Remove it before exporting.")
    files["catalog.html"] = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Goks components</title>'
                             f"<style>{css_all}</style></head><body>{catalog}</body></html>")
    import subprocess
    try:
        source_commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=LIB.parent.parent,
            capture_output=True, text=True, timeout=3).stdout.strip() or "not available"
    except Exception:
        source_commit = "not available"
    dependency_versions = {}
    req = LIB.parent.parent / "requirements.txt"
    if req.is_file():
        dependency_versions = {line.strip(): "version not resolved" for line in req.read_text("utf-8", errors="replace").splitlines()
            if line.strip() and not line.lstrip().startswith("#")}
    manifest = {
        "project_name": "Goks design system", "version": t["version"], "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "source_commit": source_commit, "tool_versions": {"python": sys.version.split()[0]},
        "model_versions": [], "dependency_versions": dependency_versions,
        "licenses": sorted({c.get("license", "Project-owned") for c in comps}),
        "supported_outputs": {
            "implemented_in_this_export": ["HTML", "CSS", "Design tokens JSON", "CSS variables", "Flutter and Dart theme", "Markdown documentation", "Versioned ZIP package"],
            "not_yet_implemented": ["React and TypeScript", "Tailwind components", "Godot project bundles", "Blender assets", "Generated test suites", "Screenshot and preview capture", "Git-ready project export", "APK packages and build reports"]
        },
        "build_command": "Open Workbench > Design library > Export for developers",
        "components": [{"name": c["name"], "version": c["version"], "license": c.get("license", "Project-owned"), "source": c.get("source", "")} for c in comps],
        "output_files": sorted(files) + ["manifest.json"],
        "known_limitations": ["Flutter theme file has not been compiled by Workbench.",
                              "Dependency versions are listed from requirements.txt and are not resolved runtime versions.",
                              "Components are HTML and CSS only. Behaviour such as tab switching must be added in code."],
    }
    files["manifest.json"] = json.dumps(manifest, indent=2) + "\n"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for path, text in files.items():
            z.writestr(f"goks-design-system/{path}", text)
    return buf.getvalue(), f"goks-design-system-{t['version']}.zip"
