import json
import re
from pathlib import Path
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

BASE_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = BASE_DIR / "docs"
MD_PATH = DOCS_DIR / "LAPORAN_DATA_PLATFORM_OLIST.md"
DOCX_PATH = DOCS_DIR / "LAPORAN_DATA_PLATFORM_OLIST.docx"
CAPTURED_PATH = DOCS_DIR / "colab_captured.json"
ARCH_IMG = DOCS_DIR / "fig_arsitektur_medallion.png"
ERD_IMG = DOCS_DIR / "fig_erd_star_schema.png"
COLAB_IMG = DOCS_DIR / "fig_colab_visualisasi.png"

BLACK = RGBColor(0x00, 0x00, 0x00)
FONT_NAME = "Times New Roman"


def apply_times_new_roman(run, size_pt: float, bold: bool | None = None, italic: bool | None = None) -> None:
    run.font.name = FONT_NAME
    run.font.size = Pt(size_pt)
    run.font.color.rgb = BLACK
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), FONT_NAME)
    rFonts.set(qn("w:hAnsi"), FONT_NAME)
    rFonts.set(qn("w:cs"), FONT_NAME)
    rFonts.set(qn("w:eastAsia"), FONT_NAME)


def set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_table_black_borders(table) -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        '<w:left w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        '<w:right w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        "</w:tblBorders>"
    )
    tblPr.append(borders)


def add_formatted_runs(paragraph, text: str, size_pt: float = 12.0, force_bold: bool = False) -> None:
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", text)
    tokens = re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)", text)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            run = paragraph.add_run(tok[2:-2])
            apply_times_new_roman(run, size_pt, bold=True)
        elif tok.startswith("*") and tok.endswith("*"):
            run = paragraph.add_run(tok[1:-1])
            apply_times_new_roman(run, size_pt, bold=force_bold or None, italic=True)
        elif tok.startswith("`") and tok.endswith("`"):
            run = paragraph.add_run(tok[1:-1])
            apply_times_new_roman(run, size_pt, bold=force_bold or None, italic=True)
        else:
            run = paragraph.add_run(tok)
            apply_times_new_roman(run, size_pt, bold=True if force_bold else None)


def add_page_number_footer(section) -> None:
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r1 = p.add_run("Olist E-Commerce Data Platform | Halaman ")
    apply_times_new_roman(r1, 10.0)

    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    p._p.append(fld)


def add_table_from_md(doc: Document, table_lines: list[str]) -> None:
    rows = []
    for idx, line in enumerate(table_lines):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if idx == 1 and all(set(c) <= set("-: ") for c in cells):
            continue
        rows.append(cells)

    if not rows:
        return

    col_count = max(len(r) for r in rows)
    table = doc.add_table(rows=len(rows), cols=col_count)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_black_borders(table)

    for r_idx, row_data in enumerate(rows):
        row = table.rows[r_idx]
        for c_idx in range(col_count):
            cell = row.cells[c_idx]
            val = row_data[c_idx] if c_idx < len(row_data) else ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.first_line_indent = Pt(0)
            add_formatted_runs(p, val, size_pt=11.0, force_bold=(r_idx == 0))
            if r_idx == 0:
                set_cell_shading(cell, "E5E7EB")

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)
    spacer.paragraph_format.first_line_indent = Pt(0)


def add_code_or_output_box(doc: Document, label: str, content: str, is_output: bool = False) -> None:
    table = doc.add_table(rows=2, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_black_borders(table)

    # Header cell
    hdr_cell = table.rows[0].cells[0]
    set_cell_shading(hdr_cell, "E5E7EB" if not is_output else "F3F4F6")
    p_hdr = hdr_cell.paragraphs[0]
    p_hdr.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_hdr.paragraph_format.space_before = Pt(2)
    p_hdr.paragraph_format.space_after = Pt(2)
    p_hdr.paragraph_format.first_line_indent = Pt(0)
    r_hdr = p_hdr.add_run(label)
    apply_times_new_roman(r_hdr, 10.5, bold=True)

    # Body cell
    body_cell = table.rows[1].cells[0]
    if is_output:
        set_cell_shading(body_cell, "FAFAFA")
    p_body = body_cell.paragraphs[0]
    p_body.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_body.paragraph_format.space_before = Pt(3)
    p_body.paragraph_format.space_after = Pt(3)
    p_body.paragraph_format.line_spacing = 1.05
    p_body.paragraph_format.first_line_indent = Pt(0)
    r_body = p_body.add_run(content.rstrip() if content.strip() else "(Grafik ditampilkan pada gambar di bawah)")
    apply_times_new_roman(r_body, 9.5)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)
    spacer.paragraph_format.first_line_indent = Pt(0)


def add_figure(doc: Document, img_path: Path, caption: str, width_in: float = 6.3) -> None:
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.first_line_indent = Pt(0)
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(8)
    p_cap.paragraph_format.first_line_indent = Pt(0)
    r_cap = p_cap.add_run(caption)
    apply_times_new_roman(r_cap, 11.0, italic=True)


def build_docx() -> None:
    captured = {item["step"]: item for item in json.loads(CAPTURED_PATH.read_text(encoding="utf-8"))}

    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.85)
        section.bottom_margin = Inches(0.85)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(0.85)
        add_page_number_footer(section)

    for style_name in ["Normal", "List Bullet", "List Number", "Heading 1", "Heading 2", "Heading 3"]:
        if style_name in doc.styles:
            st = doc.styles[style_name]
            st.font.name = FONT_NAME
            st.font.color.rgb = BLACK
            if style_name == "Normal":
                st.font.size = Pt(12)
                st.paragraph_format.line_spacing = 1.5

    lines = MD_PATH.read_text(encoding="utf-8").splitlines()
    i = 0

    while i < len(lines):
        stripped = lines[i].strip()
        if not stripped or stripped == "---":
            i += 1
            continue

        # Embedded diagram placeholders
        if stripped == "```diagram:arch```":
            add_figure(doc, ARCH_IMG, "Gambar 3.1 Arsitektur Data Platform Olist Medallion ELT", width_in=6.4)
            i += 1
            continue
        if stripped == "```diagram:erd```":
            add_figure(doc, ERD_IMG, "Gambar 3.2 Skema Dimensional Star Schema dan Business Data Mart", width_in=6.4)
            i += 1
            continue
        if stripped == "```diagram:colab```":
            add_figure(doc, COLAB_IMG, "Gambar 4.1 Visualisasi Hasil Analisa Bisnis pada Google Colab", width_in=6.4)
            i += 1
            continue

        # Embedded Colab code & output placeholders
        m_code = re.match(r"^```colab_code:(\d+)```$", stripped)
        if m_code:
            step_num = int(m_code.group(1))
            add_code_or_output_box(
                doc,
                f"Kode Eksekusi Google Colab (Sel {step_num})",
                captured[step_num]["code"],
                is_output=False,
            )
            i += 1
            continue

        m_out = re.match(r"^```colab_output:(\d+)```$", stripped)
        if m_out:
            step_num = int(m_out.group(1))
            add_code_or_output_box(
                doc,
                f"Output Eksekusi Google Colab (Sel {step_num})",
                captured[step_num]["output"],
                is_output=True,
            )
            i += 1
            continue

        # Markdown table
        if stripped.startswith("|") and stripped.endswith("|"):
            tbl_lines = []
            while i < len(lines) and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                tbl_lines.append(lines[i])
                i += 1
            add_table_from_md(doc, tbl_lines)
            continue

        # Main Title (# ) -> 14pt bold center, before/after 6pt
        if stripped.startswith("# "):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.first_line_indent = Pt(0)
            r = p.add_run(stripped[2:].strip())
            apply_times_new_roman(r, 14.0, bold=True)

        # BAB Heading or Subtitle (## ) -> 14pt bold center, before/after 6pt
        elif stripped.startswith("## "):
            text = stripped[3:].strip()
            if text.startswith("BAB "):
                doc.add_page_break()
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(text)
            apply_times_new_roman(r, 14.0, bold=True)

        # Sub-bab (### ) -> 12pt bold left, before/after 6pt
        elif stripped.startswith("### "):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(stripped[4:].strip())
            apply_times_new_roman(r, 12.0, bold=True)

        # Sub-sub-bab (#### ) -> 12pt bold left, before/after 6pt
        elif stripped.startswith("#### "):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(stripped[5:].strip())
            apply_times_new_roman(r, 12.0, bold=True)

        # Numbered list -> justify, 12pt Times New Roman
        elif re.match(r"^\d+\.\s+", stripped):
            p = doc.add_paragraph(style="List Number")
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.5
            add_formatted_runs(p, re.sub(r"^\d+\.\s+", "", stripped), size_pt=12.0)

        # Bullet list -> justify, 12pt Times New Roman
        elif stripped.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.5
            add_formatted_runs(p, stripped[2:].strip(), size_pt=12.0)

        # Body paragraph -> justify, first-line indent 0.5 inch (1 tab), 12pt Times New Roman
        else:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.first_line_indent = Inches(0.5)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.5
            add_formatted_runs(p, stripped, size_pt=12.0)

        i += 1

    doc.save(DOCX_PATH)
    print(f"Word report berhasil diperbarui: {DOCX_PATH}")


if __name__ == "__main__":
    build_docx()
