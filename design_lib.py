"""Goks design library: tokens, components, accessibility checks, proposals and developer exports.

Everything lives as plain files in libraries/design-system so people and other AI tools can read and edit them.
"""
import base64
import html as _html
import io
import json
import re
import sys
import time
import zipfile
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path

from paths import BUNDLE, DATA

LIB = DATA / "libraries" / "design-system"
STATIC_ASSETS = (BUNDLE / "static" / "assets").resolve()
COMPONENTS = LIB / "components"
TEMPLATES = LIB / "templates"
PROJECTS = LIB / "projects"
PRESETS = LIB / "presets"
PATTERNS = LIB / "patterns"
VERSIONS = LIB / "versions"
PROPOSALS = LIB / "proposals"
REFERENCES_FILE = LIB / "references.json"
for _d in (COMPONENTS, TEMPLATES, PROJECTS, PRESETS, PATTERNS, VERSIONS, PROPOSALS):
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
    shared += "".join(f"  --gk-weight-{k}: {v};\n" for k, v in t["type"].get("weight", {}).items())
    shared += "".join(f"  --gk-leading-{k}: {v};\n" for k, v in t["type"].get("leading", {}).items())
    shared += "".join(f"  --gk-tracking-{k}: {v}em;\n" for k, v in t["type"].get("tracking", {}).items())
    shared += "".join(f"  --gk-shadow-{k}: {v};\n" for k, v in t.get("shadow", {}).items())
    shared += "".join(f"  --gk-breakpoint-{k}: {v};\n" for k, v in t.get("layout", {}).get("breakpoints", {}).items())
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


def _score_record(record: dict, words: set[str]) -> int:
    hay = {
        "name": record.get("name", "") + " " + record.get("title", ""),
        "purpose": record.get("purpose", "") + " " + record.get("description", ""),
        "rest": record.get("category", "") + " " + record.get("industry", "") + " " +
                " ".join(record.get("tags", [])) + " " + record.get("usage", "") + " " +
                " ".join(record.get("related", [])),
    }
    return sum(4 * (w in hay["name"].lower()) + 2 * (w in hay["purpose"].lower()) +
               (w in hay["rest"].lower()) for w in words)


ASSET_TOKEN_RE = re.compile(r"\{\{asset:([A-Za-z0-9_./-]+)\}\}")
ASSET_MIME_TYPES = {
    ".webp": "image/webp",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
}
MAX_ASSET_BYTES = 2_500_000


def resolve_asset_tokens(text: str) -> str:
    """Replace {{asset:...}} tokens with deterministic embedded data URLs.

    Assets are read from the bundled static/assets directory. Unsafe or missing
    names are left untouched so templates fail visibly instead of loading an
    unintended file. Embedding keeps previews, exports and standalone template
    ZIPs self-contained and compatible with the Studio CSP.
    """
    if not isinstance(text, str) or "{{asset:" not in text:
        return text or ""

    def replace(match):
        relative = match.group(1)
        data_url = _cached_asset_data_url(relative)
        return data_url if data_url else match.group(0)

    return ASSET_TOKEN_RE.sub(replace, text)


def _cached_asset_data_url(relative: str) -> str | None:
    if not relative or relative.startswith("/") or ".." in relative.split("/") or "\\" in relative:
        return None
    suffix = Path(relative).suffix.lower()
    if suffix not in ASSET_MIME_TYPES:
        return None
    try:
        base = STATIC_ASSETS.resolve()
        target = (base / relative).resolve()
        target.relative_to(base)
        stat = target.stat()
        if not target.is_file() or stat.st_size <= 0 or stat.st_size > MAX_ASSET_BYTES:
            return None
        return _read_asset_data_url(relative, MIME_TYPES=suffix, stat_key=(stat.st_mtime_ns, stat.st_size))
    except (OSError, ValueError):
        return None


@lru_cache(maxsize=96)
def _read_asset_data_url(relative: str, MIME_TYPES: str, stat_key: tuple[int, int]) -> str | None:
    try:
        target = (STATIC_ASSETS.resolve() / relative).resolve()
        target.relative_to(STATIC_ASSETS.resolve())
        payload = target.read_bytes()
        if not payload:
            return None
        encoded = base64.b64encode(payload).decode("ascii")
        return f"data:{ASSET_MIME_TYPES[MIME_TYPES]};base64,{encoded}"
    except (OSError, ValueError, KeyError):
        return None


def _resolve_template_assets(item: dict) -> dict:
    for field in ("html", "css"):
        if isinstance(item.get(field), str):
            item[field] = resolve_asset_tokens(item[field])
    return item


def all_templates() -> list:
    out = []
    for f in TEMPLATES.glob("*.json"):
        try:
            item = json.loads(f.read_text("utf-8"))
            item["kind"] = "page-template"
            out.append(_resolve_template_assets(item))
        except (OSError, ValueError):
            continue
    return sorted(out, key=lambda x: (x.get("industry", ""), x.get("title", "")))


def get_template(name: str):
    if not _slug_ok(name):
        return None
    f = TEMPLATES / f"{name}.json"
    try:
        return _resolve_template_assets(json.loads(f.read_text("utf-8"))) if f.is_file() else None
    except (OSError, ValueError):
        return None


def list_templates() -> list:
    keys = ("name", "title", "industry", "category", "purpose", "themePreset", "version", "status", "previewHeight", "tags")
    return [{k: item.get(k, "") for k in keys} for item in all_templates()]


def get_preset(name: str):
    if not _slug_ok(name):
        return None
    f = PRESETS / f"{name}.json"
    try:
        return json.loads(f.read_text("utf-8")) if f.is_file() else None
    except (OSError, ValueError):
        return None


def list_presets() -> list:
    out = []
    for f in sorted(PRESETS.glob("*.json")):
        try:
            item = json.loads(f.read_text("utf-8"))
            out.append({k: item.get(k, "") for k in ("name", "title", "description", "font", "version", "industries")} |
                       {"kind": "theme-preset", "category": "Theme presets"})
        except (OSError, ValueError):
            continue
    return out


def list_patterns() -> list:
    out = []
    for f in sorted(PATTERNS.glob("*.md")):
        try:
            content = f.read_text("utf-8")
        except OSError:
            continue
        lines = [line.strip() for line in content.splitlines() if line.strip()]
        title = (lines[0].lstrip("# ").strip() if lines else f.stem.replace("-", " ").title())
        purpose = next((line for line in lines[1:] if not line.startswith("#") and not line.startswith("```")), "")
        purpose = purpose.lstrip("- *• ").strip()
        out.append({"name": f.stem, "title": title, "purpose": purpose[:240],
                    "category": "UX patterns", "kind": "ux-pattern", "tags": f.stem.split("-")})
    return out


def get_pattern(name: str):
    if not _slug_ok(name):
        return None
    f = PATTERNS / f"{name}.md"
    try:
        content = f.read_text("utf-8") if f.is_file() else None
    except OSError:
        return None
    if content is None:
        return None
    item = next((x for x in list_patterns() if x["name"] == name), {"name": name, "title": name.replace("-", " ").title()})
    return {**item, "content": content}


def preset_tokens(name: str, base: dict | None = None) -> dict:
    tokens = json.loads(json.dumps(base or load_tokens()))
    preset = get_preset(name)
    if preset:
        for theme in ("light", "dark"):
            if theme in (preset.get("color") or {}):
                tokens["color"][theme].update(preset["color"][theme])
        if preset.get("fontSans"):
            tokens["type"]["fontSans"] = preset["fontSans"]
    return tokens


def preset_css(name: str, theme: str = "light") -> str:
    if theme not in ("light", "dark"):
        theme = "light"
    tokens = preset_tokens(name)
    if not get_preset(name):
        return ""
    return f":root,[data-theme=\"light\"] {{\n{_color_vars(tokens['color']['light'])}}}\n[data-theme=\"dark\"] {{\n{_color_vars(tokens['color']['dark'])}}}\n"


def preview_template_html(name: str, theme: str = "light"):
    item = get_template(name)
    if not item:
        return None
    theme = theme if theme in ("light", "dark") else "light"
    preset = item.get("themePreset", "")
    title = _html.escape(item.get("title", "Goks template"))
    return (f'<!doctype html><html lang="en" data-theme="{theme}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>'
            f"<style>{tokens_css()}{preset_css(preset, theme)}{BASE_CSS}{item.get('css', '')}</style>"
            f"</head><body>{item.get('html', '')}</body></html>")


def template_export(name: str):
    item = get_template(name)
    if not item:
        raise ValueError("Template not found.")
    preset = item.get("themePreset", "")
    css = tokens_css() + preset_css(preset) + BASE_CSS + item.get("css", "")
    page = ("<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            f"<title>{_html.escape(item.get('title', name))}</title><link rel=\"stylesheet\" href=\"styles.css\"></head>"
            f"<body>{item.get('html', '')}</body></html>")
    credits = item.get("credits") or []
    credit_lines = ""
    if credits:
        rows = []
        for credit in credits:
            if not isinstance(credit, dict):
                continue
            title = credit.get("title") or credit.get("asset") or "Untitled"
            details = [credit.get("creator", ""), credit.get("license", ""), credit.get("source", "")]
            details = [detail for detail in details if detail]
            modified = credit.get("modified", "")
            line = f"- **{title}**"
            if details:
                line += " — " + " · ".join(details)
            if credit.get("asset"):
                line += f" (`static/assets/{credit['asset']}`)"
            if modified:
                line += f". {modified}"
            rows.append(line)
        if rows:
            credit_lines = (
                "\n## Image credits\n\n"
                "Images are embedded as data URLs so the exported page is self-contained. "
                "Keep these attribution notes when you reuse or replace them.\n\n"
                + "\n".join(rows) + "\n"
            )
    readme = (f"# {item.get('title', name)}\n\n{item.get('purpose', '')}\n\n"
              f"Industry: {item.get('industry', '')}\nTheme preset: {preset or 'base'}\nVersion: {item.get('version', '1.0.0')}\n\n"
              "This is a front-end starter design, not a connected payment, wallet, trading, or backend implementation. "
              "Connect validated APIs, authorization, server-side validation, security controls and tests before production use.\n"
              + credit_lines)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{name}/index.html", page)
        z.writestr(f"{name}/styles.css", css)
        z.writestr(f"{name}/README.md", readme)
        z.writestr(f"{name}/template.json", json.dumps({k: v for k, v in item.items() if k not in ("html", "css")}, indent=2))
    return buf.getvalue(), f"goks-template-{name}.zip"



def list_projects() -> list:
    """List editable multi-file starter projects in the design library."""
    results = []
    if not PROJECTS.is_dir():
        return results
    for folder in sorted(PROJECTS.iterdir()):
        if not folder.is_dir() or folder.is_symlink() or not NAME_RE.fullmatch(folder.name):
            continue
        try:
            metadata = json.loads((folder / "project.json").read_text("utf-8"))
        except (OSError, ValueError):
            continue
        files = sorted(
            path.relative_to(folder).as_posix()
            for path in folder.rglob("*")
            if path.is_file() and not path.is_symlink()
            and not any(part.startswith(".") for part in path.relative_to(folder).parts)
        )
        results.append({
            "name": folder.name,
            "title": str(metadata.get("title") or folder.name.replace("-", " ").title())[:120],
            "category": str(metadata.get("category") or "Starter project")[:80],
            "purpose": str(metadata.get("purpose") or "")[:500],
            "files": files,
        })
    return results


def get_project(name: str) -> dict | None:
    """Read the source files for one approved starter project."""
    if not NAME_RE.fullmatch(str(name or "")):
        return None
    folder = (PROJECTS / name).resolve()
    if folder.parent != PROJECTS.resolve() or not folder.is_dir():
        return None
    try:
        metadata = json.loads((folder / "project.json").read_text("utf-8"))
    except (OSError, ValueError):
        return None
    project_files = {}
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        relative = path.relative_to(folder)
        if any(part.startswith(".") for part in relative.parts):
            continue
        if path.suffix.lower() not in {".html", ".css", ".js", ".json", ".md", ".dart", ".yaml", ".yml", ".arb", ".xml", ".properties", ".gradle", ".kts", ".sh"}:
            continue
        try:
            project_files[relative.as_posix()] = path.read_text("utf-8")
        except OSError:
            continue
    return {**metadata, "files": project_files}


def project_export(name: str):
    """Package one starter project without following links or accepting paths."""
    if not NAME_RE.fullmatch(str(name or "")):
        raise ValueError("Choose a valid starter project.")
    folder = (PROJECTS / name).resolve()
    if folder.parent != PROJECTS.resolve() or not folder.is_dir():
        raise ValueError("Starter project not found.")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        count = 0
        for path in sorted(folder.rglob("*")):
            if not path.is_file() or path.is_symlink():
                continue
            relative = path.relative_to(folder)
            if any(part.startswith(".") for part in relative.parts):
                continue
            if path.suffix.lower() not in {".html", ".css", ".js", ".json", ".md", ".svg", ".png", ".jpg", ".jpeg", ".webp", ".dart", ".yaml", ".yml", ".arb", ".xml", ".properties", ".gradle", ".kts", ".sh"}:
                continue
            archive.write(path, f"{name}/{relative.as_posix()}")
            count += 1
        if not count:
            raise ValueError("This starter project does not contain exportable files.")
    return buffer.getvalue(), f"goks-{name}-starter.zip"



def list_references() -> list:
    try:
        records = json.loads(REFERENCES_FILE.read_text("utf-8"))
    except (OSError, ValueError):
        return []
    return [{**x, "kind": "open-source-reference"} for x in records if isinstance(x, dict)]


def get_reference(name: str):
    if not _slug_ok(name):
        return None
    return next((x for x in list_references() if x.get("name") == name), None)

def search(query: str, limit: int = 6) -> list:
    words = {w for w in re.findall(r"[a-z0-9]{2,}", (query or "").lower())}
    candidates = all_components() + all_templates() + list_presets() + list_patterns() + list_references()
    scored = []
    for record in candidates:
        score = _score_record(record, words)
        if score or not words:
            scored.append((score, record))
    return [record for _, record in sorted(scored, key=lambda x: (-x[0], x[1].get("title", "")))[:max(1, min(limit, 30))]]


BASE_CSS = """*{box-sizing:border-box}
body{margin:0;padding:var(--gk-space-4);background:var(--gk-color-bg);color:var(--gk-color-ink);
font:var(--gk-text-md)/1.55 var(--gk-font-sans)}
h1,h2,h3{line-height:1.25;margin:0 0 var(--gk-space-2)}
:where(h1,h2,h3){text-wrap:balance;overflow-wrap:anywhere}
:where(p,li){text-wrap:pretty}
:where(a){color:var(--gk-color-accent)}
:where(a[class]){color:inherit;text-decoration:none}
:where(nav a){text-decoration:none}
:where(input,select,textarea){font-family:inherit}
:focus-visible{outline:3px solid var(--gk-color-accent);outline-offset:3px}
@media(pointer:coarse){:where(button,select,input:not([type=checkbox],[type=radio])){min-height:44px}}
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
        "references.json": json.dumps(list_references(), indent=2) + "\n",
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
    template_docs = ["\n# Page templates\n", "These are project-owned HTML/CSS starter layouts. They do not implement backend transactions or business logic.\n"]
    for item in all_templates():
        page_css = tokens_css(t) + preset_css(item.get("themePreset", "")) + BASE_CSS + item.get("css", "")
        page_html = ("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
                     f"<title>{_html.escape(item.get('title', item['name']))}</title><link rel=\"stylesheet\" href=\"styles.css\"></head><body>{item.get('html', '')}</body></html>")
        files[f"templates/{item['name']}/index.html"] = page_html
        files[f"templates/{item['name']}/styles.css"] = page_css
        files[f"templates/{item['name']}/template.json"] = json.dumps({k: v for k, v in item.items() if k not in ("html", "css")}, indent=2)
        template_docs.append(f"\n## {item.get('title', item['name'])}\n\n{item.get('industry', '')} · {item.get('purpose', '')}\n\nTheme preset: {item.get('themePreset', 'base')}\n")
    files["TEMPLATES.md"] = "".join(template_docs)
    project_docs = ["# Editable starter projects\n\nEach folder contains real source files you can open and change in VS Code.\n"]
    for project in list_projects():
        root = PROJECTS / project["name"]
        for path in sorted(root.rglob("*")):
            if not path.is_file() or path.is_symlink():
                continue
            relative = path.relative_to(root)
            if any(part.startswith(".") for part in relative.parts):
                continue
            if path.suffix.lower() not in {".html", ".css", ".js", ".json", ".md"}:
                continue
            files[f"projects/{project['name']}/{relative.as_posix()}"] = path.read_text("utf-8")
        project_docs.append(f"\n## {project['title']}\n\n{project['purpose']}\n\nFiles: " + ", ".join(project["files"]) + "\n")
    files["STARTER_PROJECTS.md"] = "".join(project_docs)
    pattern_docs = ["# UX patterns and playbooks\n", "Reusable interaction guidance for production-facing interfaces.\n"]
    for pattern in list_patterns():
        item = get_pattern(pattern["name"])
        files[f"patterns/{pattern['name']}.md"] = item["content"]
        pattern_docs.append(f"\n- **{pattern['title']}** — {pattern.get('purpose', '')}\n")
    files["UX_PATTERNS.md"] = "".join(pattern_docs)
    for preset_file in PRESETS.glob("*.json"):
        try:
            files[f"presets/{preset_file.name}"] = preset_file.read_text("utf-8")
        except OSError:
            pass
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
        "build_command": "Open Goks > Design library > Export for developers",
        "components": [{"name": c["name"], "version": c["version"], "license": c.get("license", "Project-owned"), "source": c.get("source", "")} for c in comps],
        "design_token_version": t.get("version", "1.0.0"),
        "templates": [{"name": x["name"], "industry": x.get("industry", ""), "version": x.get("version", "1.0.0"), "themePreset": x.get("themePreset", "")} for x in all_templates()],
        "starter_projects": list_projects(),
        "ux_patterns": list_patterns(),
        "theme_presets": list_presets(),
        "open_source_references": [{"name": x.get("name"), "title": x.get("title"), "license": x.get("license"), "source_url": x.get("source_url"), "docs_url": x.get("docs_url"), "license_url": x.get("license_url")} for x in list_references()],
        "output_files": sorted(files) + ["manifest.json"],
        "known_limitations": ["Flutter theme file has not been compiled by Goks.",
                              "Dependency versions are listed from requirements.txt and are not resolved runtime versions.",
                              "Components and page templates are HTML and CSS starters. Backend data, authentication, payments, trading execution and other business behaviour must be implemented and security-tested in the target application.",
                              "Some files and framework-specific integrations are intentionally not included; the export is not a complete React, Next.js, Flutter or mobile application."],
    }
    files["manifest.json"] = json.dumps(manifest, indent=2) + "\n"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for path, text in files.items():
            z.writestr(f"goks-design-system/{path}", text)
    return buf.getvalue(), f"goks-design-system-{t['version']}.zip"
