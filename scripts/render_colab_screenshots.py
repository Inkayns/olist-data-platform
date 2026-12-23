from pathlib import Path
import re
import textwrap
from docx import Document
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = BASE_DIR / "docs"
ACAD_DOCX = DOCS_DIR / "laporan_versi_akademik" / "LAPORAN_DATA_PLATFORM_OLIST.docx"
OUT_DIR = DOCS_DIR / "laporan_versi_modul" / "colab_screenshots"

FONT_CODE = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 21)
FONT_OUT = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 19)
FONT_UI = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 17)

KEYWORDS = {
    "import", "from", "as", "def", "return", "for", "in", "if", "else", "elif", "with", "True", "False", "None",
    "SELECT", "FROM", "WHERE", "JOIN", "LEFT", "INNER", "ON", "GROUP", "BY", "ORDER", "DESC", "ASC",
    "CREATE", "OR", "REPLACE", "TABLE", "VIEW", "SCHEMA", "IF", "NOT", "EXISTS", "DROP",
    "CASE", "WHEN", "THEN", "ELSE", "END", "AS", "AND", "OR", "IS", "NULL", "COUNT", "SUM", "AVG",
    "ROUND", "COALESCE", "CAST", "OVER", "PARTITION", "ROW_NUMBER", "PERCENTILE_CONT", "WITHIN",
    "DISTINCT", "UNION", "ALL", "LIMIT", "HAVING", "BETWEEN", "LIKE", "DATE_TRUNC", "DATEDIFF",
    "select", "from", "where", "join", "left", "on", "group", "by", "order", "create", "table", "as",
}

TOKEN_RE = re.compile(
    r"(#.*$|--.*$|\"\"\"[\s\S]*?\"\"\"|'''[\s\S]*?'''|'[^']*'|\"[^\"]*\"|\b\d+(?:\.\d+)?\b|\b[A-Za-z_][A-Za-z0-9_]*\b)"
)


def tokenize_line(line: str) -> list[tuple[str, tuple[int, int, int]]]:
    c_default = (32, 33, 36)
    c_kw = (175, 0, 219)
    c_str = (163, 21, 21)
    c_com = (0, 128, 0)
    c_num = (9, 134, 88)

    tokens: list[tuple[str, tuple[int, int, int]]] = []
    pos = 0
    for m in TOKEN_RE.finditer(line):
        if m.start() > pos:
            tokens.append((line[pos : m.start()], c_default))
        tok = m.group(0)
        if tok.startswith("#") or tok.startswith("--"):
            tokens.append((tok, c_com))
        elif tok.startswith("'") or tok.startswith('"'):
            tokens.append((tok, c_str))
        elif tok[0].isdigit():
            tokens.append((tok, c_num))
        elif tok in KEYWORDS:
            tokens.append((tok, c_kw))
        else:
            tokens.append((tok, c_default))
        pos = m.end()
    if pos < len(line):
        tokens.append((line[pos:], c_default))
    return tokens


def wrap_lines(text: str, width: int) -> list[str]:
    out: list[str] = []
    for raw in text.splitlines():
        if not raw.strip():
            out.append("")
        elif len(raw) <= width:
            out.append(raw)
        else:
            wrapped = textwrap.wrap(raw, width=width, break_long_words=True, replace_whitespace=False)
            out.extend(wrapped if wrapped else [""])
    return out


def render_colab_cell(sel_num: int, code: str, output: str | None, out_path: Path) -> None:
    width = 1400
    gutter_w = 78
    pad_x = 24
    pad_y = 20
    line_h_code = 30
    line_h_out = 27

    code_lines = wrap_lines(code.strip(), 98)
    out_lines = wrap_lines(output.strip(), 106) if output else []

    code_box_h = max(72, len(code_lines) * line_h_code + pad_y * 2)
    out_box_h = (len(out_lines) * line_h_out + pad_y * 2) if out_lines else 0
    total_h = code_box_h + out_box_h + 4

    img = Image.new("RGB", (width, total_h), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    # Code background (#F7F7F7)
    draw.rectangle([1, 1, width - 2, code_box_h], fill=(247, 247, 247))

    # Left gutter play button (circle + triangle)
    cx, cy, r = 39, 36, 17
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(60, 64, 67))
    draw.polygon([(cx - 5, cy - 8), (cx - 5, cy + 8), (cx + 9, cy)], fill=(255, 255, 255))

    # Execution counter [N]
    draw.text((22, 62), f"[{sel_num}]", font=FONT_UI, fill=(95, 99, 104))

    # Render syntax-highlighted code
    y = pad_y
    for line in code_lines:
        x = gutter_w + pad_x
        for tok, color in tokenize_line(line):
            draw.text((x, y), tok, font=FONT_CODE, fill=color)
            x += FONT_CODE.getlength(tok)
        y += line_h_code

    # Output section
    if out_lines:
        draw.line([(1, code_box_h), (width - 2, code_box_h)], fill=(218, 220, 224), width=2)
        draw.text((31, code_box_h + 18), "x", font=FONT_UI, fill=(128, 134, 139))
        oy = code_box_h + pad_y
        for line in out_lines:
            draw.text((gutter_w + pad_x, oy), line, font=FONT_OUT, fill=(32, 33, 36))
            oy += line_h_out

    # Outer cell border
    draw.rectangle([0, 0, width - 1, total_h - 1], outline=(218, 220, 224), width=2)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG")


def main() -> None:
    src = Document(ACAD_DOCX)
    blocks: dict[str, str] = {}
    for t in src.tables:
        hdr = t.rows[0].cells[0].text.strip()
        if hdr.startswith("Kode Eksekusi Google Colab") or hdr.startswith("Output Eksekusi Google Colab"):
            blocks[hdr] = t.rows[1].cells[0].text.strip() if len(t.rows) > 1 else ""

    for sel in range(1, 12):
        code = blocks.get(f"Kode Eksekusi Google Colab (Sel {sel})", "")
        out = blocks.get(f"Output Eksekusi Google Colab (Sel {sel})")
        out_path = OUT_DIR / f"colab_sel_{sel:02d}.png"
        render_colab_cell(sel, code, out, out_path)
        print(f"Rendered: {out_path}")


if __name__ == "__main__":
    main()
