"""Built-in local image and PDF document creation for Goks.

These helpers create real files without any external AI service:
- ``render_image_bytes`` draws a deterministic designed graphic (gradient,
  shapes and typography) from the prompt using Pillow, with a pure-Python PNG
  fallback when Pillow is unavailable.
- ``pdf_bytes`` turns a title and markdown-style text into a formatted PDF
  using fpdf2.
"""
from __future__ import annotations

import hashlib
import io
import re
import struct
import zlib
from pathlib import Path

PALETTES = (
    ("#0f2a3f", "#1d5c78", "#5fd0b4", "#f4c95d", "#ffffff"),
    ("#1b1035", "#54207a", "#ff8a5c", "#ffd166", "#ffffff"),
    ("#10261d", "#1f6b4a", "#a8edce", "#f7e8a4", "#ffffff"),
    ("#2a1616", "#7a2e2e", "#ffb38a", "#ffe3a3", "#ffffff"),
    ("#edf2f4", "#d8e8ec", "#1d5c78", "#f2a65a", "#16232a"),
    ("#f7efe5", "#ecd9c4", "#8a3b12", "#1d5c78", "#241a12"),
)

_FONT_PAIRS = (
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
     "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    ("/usr/share/fonts/truetype/freefont/FreeSans.ttf",
     "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"),
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
    ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/segoeuib.ttf"),
    ("/System/Library/Fonts/Supplemental/Arial.ttf",
     "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
)


def _hex_to_rgb(value: str) -> tuple[int, int, int]:
    text = value.lstrip("#")
    return int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16)


def _clean_prompt(prompt: str) -> str:
    text = " ".join(str(prompt or "").split()).strip()
    text = re.sub(
        r"(?i)^(?:please\s+)?(?:generate|create|make|draw|design|render)\s+(?:me\s+)?"
        r"(?:an?\s+)?(?:image|picture|photo|photograph|graphic|illustration|poster|logo|banner|wallpaper|artwork)?"
        r"\s*(?:of|for|about|showing)?\s*:?\s*", "", text,
    ).strip()
    return (text or str(prompt or "Goks design").strip() or "Goks design")[:600]


def _image_size(prompt: str) -> tuple[int, int]:
    lowered = prompt.lower()
    if re.search(r"\b(?:portrait|story|vertical|tall)\b", lowered):
        return 1080, 1350
    if re.search(r"\b(?:square|profile|icon)\b", lowered):
        return 1080, 1080
    if re.search(r"\b(?:banner|wide|thumbnail|cover|landscape)\b", lowered):
        return 1280, 720
    return 1200, 800


def _normalise_format(value: str) -> str:
    fmt = str(value or "png").strip().lower().lstrip(".")
    if fmt in ("", "png"):
        return "png"
    if fmt in ("jpg", "jpeg"):
        return "jpg"
    raise ValueError("Choose PNG or JPG as the generated image format.")


def _fallback_png(prompt: str, width: int, height: int) -> bytes:
    """Minimal pure-Python gradient PNG used only when Pillow is unavailable."""
    digest = hashlib.sha256(prompt.encode("utf-8", "replace")).digest()
    palette = PALETTES[digest[0] % len(PALETTES)]
    top, bottom = _hex_to_rgb(palette[0]), _hex_to_rgb(palette[1])
    rows = []
    for y in range(height):
        ratio = y / max(1, height - 1)
        pixel = bytes(int(top[i] + (bottom[i] - top[i]) * ratio) for i in range(3))
        rows.append(b"\x00" + pixel * width)
    raw = b"".join(rows)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6))
            + chunk(b"IEND", b""))


def render_image_bytes(prompt: str, fmt: str = "png") -> tuple[bytes, str]:
    """Render a deterministic designed image and return ``(bytes, extension)``."""
    prompt = _clean_prompt(prompt)
    output_format = _normalise_format(fmt)
    width, height = _image_size(prompt)
    try:
        from PIL import Image, ImageDraw, ImageFilter, ImageFont
    except ImportError:
        if output_format != "png":
            raise RuntimeError("JPG image creation needs Pillow. Save as PNG or install pillow from requirements.txt.")
        return _fallback_png(prompt, width, height), "png"

    digest = hashlib.sha256(prompt.encode("utf-8", "replace")).digest()
    palette = PALETTES[digest[0] % len(PALETTES)]
    start, end, accent, accent2, text_colour = (_hex_to_rgb(color) for color in palette)

    image = Image.new("RGB", (width, height), start)
    draw = ImageDraw.Draw(image)
    for y in range(height):
        ratio = y / max(1, height - 1)
        colour = tuple(int(start[index] + (end[index] - start[index]) * ratio) for index in range(3))
        draw.line([(0, y), (width, y)], fill=colour)

    seed = int.from_bytes(digest[:8], "big")

    def next_number() -> int:
        nonlocal seed
        seed = (seed * 6364136223846793005 + 1442695040888963407) & 0xFFFFFFFFFFFFFFFF
        return (seed >> 16) & 0xFFFF

    blobs = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    blob_draw = ImageDraw.Draw(blobs)
    for index in range(7):
        radius = int(width * (0.10 + (next_number() % 22) / 100))
        cx = next_number() % width
        cy = next_number() % height
        colour = accent if index % 2 == 0 else accent2
        alpha = 45 + (next_number() % 55)
        blob_draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius],
                          fill=(*colour, alpha))
    blobs = blobs.filter(ImageFilter.GaussianBlur(radius=max(8, width // 90)))
    image = Image.alpha_composite(image.convert("RGBA"), blobs)

    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    line_draw = ImageDraw.Draw(overlay)
    margin = max(36, width // 18)
    line_draw.rounded_rectangle(
        [margin - 12, margin - 12, width - margin + 12, height - margin + 12],
        radius=26, outline=(*accent, 150), width=max(2, width // 420),
    )
    for index in range(4):
        y = int(height * (0.16 + index * 0.055))
        x2 = margin + int(width * (0.12 + (next_number() % 18) / 100))
        line_draw.line([(margin, y), (x2, y)], fill=(*accent, 170), width=max(2, width // 520))
    image = Image.alpha_composite(image, overlay)

    regular_path = bold_path = ""
    for regular_path, bold_path in _FONT_PAIRS:
        if Path(regular_path).is_file() and Path(bold_path).is_file():
            break
    else:
        regular_path = bold_path = ""

    def load_font(size: int, bold: bool = False):
        if bold_path if bold else regular_path:
            try:
                return ImageFont.truetype(bold_path if bold else regular_path, size=size)
            except OSError:
                pass
        try:
            return ImageFont.load_default(size=size)
        except TypeError:
            return ImageFont.load_default()

    draw = ImageDraw.Draw(image)
    label_font = load_font(max(16, width // 58), bold=True)
    label = "GOKS · LOCAL GRAPHIC"
    draw.text((margin + 6, margin + 6), label, font=label_font, fill=(*text_colour, 210))

    if len(prompt) <= 28:
        title_size = width // 11
    elif len(prompt) <= 60:
        title_size = width // 14
    elif len(prompt) <= 120:
        title_size = width // 19
    else:
        title_size = width // 25
    title_font = load_font(title_size, bold=True)
    max_text_width = width - margin * 2 - 24
    words = prompt.split()
    lines, current = [], ""
    for word in words:
        candidate = (current + " " + word).strip()
        try:
            width_px = draw.textlength(candidate, font=title_font)
        except AttributeError:
            width_px = draw.textbbox((0, 0), candidate, font=title_font)[2]
        if width_px <= max_text_width or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    lines = lines[:4]
    line_height = int(title_size * 1.18)
    block_height = line_height * len(lines)
    bottom_padding = margin + int(height * 0.06)

    scrim = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    scrim_draw = ImageDraw.Draw(scrim)
    scrim_height = block_height + bottom_padding + 40
    scrim_draw.rectangle([0, height - scrim_height, width, height], fill=(8, 16, 22, 120))
    image = Image.alpha_composite(image, scrim)
    draw = ImageDraw.Draw(image)

    y = height - bottom_padding - block_height
    for line in lines:
        draw.text((margin + 8, y + 3), line, font=title_font, fill=(0, 0, 0, 120))
        draw.text((margin + 6, y), line, font=title_font, fill=(*text_colour, 255))
        y += line_height

    output = io.BytesIO()
    if output_format == "jpg":
        image.convert("RGB").save(output, format="JPEG", quality=90, optimize=True)
        return output.getvalue(), "jpg"
    image.save(output, format="PNG", optimize=True)
    return output.getvalue(), "png"


def _pdf_fonts(pdf) -> tuple[str, bool]:
    for regular, bold in _FONT_PAIRS:
        if not (Path(regular).is_file() and Path(bold).is_file()):
            continue
        try:
            pdf.add_font("GoksDoc", "", regular)
            pdf.add_font("GoksDoc", "B", bold)
            return "GoksDoc", True
        except Exception:
            continue
    return "helvetica", False


def _pdf_text(value: str, unicode_ok: bool) -> str:
    text = str(value or "").replace("\t", "    ")
    if not unicode_ok:
        text = text.encode("latin-1", "replace").decode("latin-1")
    return text


def _inline_markdown(text: str, unicode_ok: bool) -> tuple[str, bool]:
    """Return cleaned text and whether fpdf markdown formatting can be used."""
    cleaned = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", text)
    cleaned = cleaned.replace("`", "")
    if unicode_ok and "**" in cleaned:
        return cleaned, True
    return cleaned.replace("**", "").replace("__", ""), False


def pdf_bytes(title: str, content: str) -> bytes:
    """Build a formatted PDF document from a title and markdown-style text."""
    heading = " ".join(str(title or "").split()).strip()[:160]
    body = str(content or "")
    if not body.strip():
        raise ValueError("Enter the text you want in the PDF.")
    if len(body) > 150000:
        body = body[:150000] + "\n\n[Content truncated at 150,000 characters]"
    try:
        from fpdf import FPDF
    except ImportError as exc:
        raise RuntimeError("PDF creation needs fpdf2. Install requirements.txt and restart Goks.") from exc

    pdf = FPDF(format="A4", unit="mm")
    font, unicode_ok = _pdf_fonts(pdf)
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.set_margins(18, 18, 18)
    pdf.add_page()

    pdf.set_fill_color(29, 92, 120)
    pdf.rect(18, 16, 34, 2.4, style="F")
    pdf.set_y(21)
    pdf.set_font(font, "B", 20)
    pdf.set_text_color(23, 35, 43)
    pdf.multi_cell(0, 9, _pdf_text(heading or "Document", unicode_ok))
    pdf.set_draw_color(203, 213, 217)
    pdf.line(18, pdf.get_y() + 2, 192, pdf.get_y() + 2)
    pdf.ln(5)

    in_code = False
    for raw_line in body.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = raw_line.rstrip()
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            pdf.ln(1.5)
            continue
        if not stripped:
            pdf.ln(2.6)
            continue
        if in_code:
            pdf.set_font("courier" if not unicode_ok else font, "", 8.6)
            pdf.set_text_color(55, 72, 82)
            pdf.set_fill_color(238, 243, 244)
            pdf.multi_cell(0, 4.6, _pdf_text(line[:160], True), fill=True)
            pdf.set_text_color(23, 35, 43)
            continue
        heading_match = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if heading_match:
            level = len(heading_match.group(1))
            size = {1: 15, 2: 13, 3: 11.5, 4: 10.5}[level]
            pdf.ln(2.4)
            pdf.set_font(font, "B", size)
            pdf.set_text_color(23, 35, 43)
            pdf.multi_cell(0, size * 0.62, _pdf_text(heading_match.group(2), unicode_ok))
            pdf.ln(1.4)
            continue
        bullet = re.match(r"^(\s*)(?:[-*•])\s+(.*)$", line)
        numbered = re.match(r"^(\s*)(\d+[.)])\s+(.*)$", line)
        if bullet or numbered:
            indent = 6 if bullet else 0
            text = bullet.group(2) if bullet else numbered.group(2) + " " + numbered.group(3)
            prefix = "• " if bullet else ""
            cleaned, markdown_ok = _inline_markdown(text, unicode_ok)
            pdf.set_font(font, "", 10.5)
            pdf.set_text_color(32, 48, 57)
            pdf.set_x(18 + indent)
            pdf.multi_cell(0, 6, _pdf_text(prefix + cleaned, unicode_ok), markdown=markdown_ok)
            pdf.ln(1)
            continue
        if stripped.startswith(">"):
            cleaned, markdown_ok = _inline_markdown(stripped.lstrip("> ").strip(), unicode_ok)
            pdf.set_font(font, "", 10.5)
            pdf.set_text_color(70, 88, 98)
            pdf.set_x(24)
            pdf.multi_cell(0, 6, _pdf_text(cleaned, unicode_ok), markdown=markdown_ok)
            pdf.set_x(18)
            pdf.ln(1.2)
            continue
        cleaned, markdown_ok = _inline_markdown(stripped, unicode_ok)
        pdf.set_font(font, "", 10.5)
        pdf.set_text_color(32, 48, 57)
        pdf.multi_cell(0, 6, _pdf_text(cleaned, unicode_ok), markdown=markdown_ok)
        pdf.ln(1.4)

    total_pages = pdf.page_no()
    pdf.set_auto_page_break(False)
    for page_number in range(1, total_pages + 1):
        pdf.page = page_number
        pdf.set_y(-14)
        pdf.set_font(font, "", 8)
        pdf.set_text_color(110, 124, 132)
        pdf.cell(0, 5, f"Page {page_number} of {total_pages}", align="C")
    return bytes(pdf.output())
