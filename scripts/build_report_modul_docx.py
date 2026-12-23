from pathlib import Path
import re
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

BASE_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = BASE_DIR / "docs"
ACAD_DOCX = DOCS_DIR / "laporan_versi_akademik" / "LAPORAN_DATA_PLATFORM_OLIST.docx"
COLAB_SHOT_DIR = DOCS_DIR / "laporan_versi_modul" / "colab_screenshots"
OUT_PATH = DOCS_DIR / "laporan_versi_modul" / "LAPORAN_DATA_PLATFORM_OLIST_MODUL.docx"

ARCH_IMG = DOCS_DIR / "fig_arsitektur_medallion.png"
ERD_IMG = DOCS_DIR / "fig_erd_star_schema.png"
FIG1_IMG = DOCS_DIR / "fig_colab_1_tren_gmv.png"
FIG2_IMG = DOCS_DIR / "fig_colab_2_keterlambatan_state.png"
FIG3_IMG = DOCS_DIR / "fig_colab_3_dampak_review.png"

BLACK = RGBColor(0x00, 0x00, 0x00)
FONT_TNR = "Times New Roman"
FONT_MONO = "Consolas"


def set_rfonts(rPr, font_name: str) -> None:
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), font_name)


def apply_font(
    run,
    size_pt: float = 12,
    bold: bool | None = None,
    italic: bool | None = None,
    font_name: str = FONT_TNR,
) -> None:
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.font.color.rgb = BLACK
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    set_rfonts(run._r.get_or_add_rPr(), font_name)


def configure_styles(doc: Document) -> None:
    for style_name in ["Normal", "List Number", "List Bullet", "Heading 1", "Heading 2", "Heading 3"]:
        if style_name not in doc.styles:
            continue
        st = doc.styles[style_name]
        st.font.name = FONT_TNR
        st.font.color.rgb = BLACK
        set_rfonts(st._element.get_or_add_rPr(), FONT_TNR)

    normal = doc.styles["Normal"]
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = 1.5

    for list_style in ["List Number", "List Bullet"]:
        st = doc.styles[list_style]
        st.font.size = Pt(12)
        st.paragraph_format.line_spacing = 1.5

    h1 = doc.styles["Heading 1"]
    h1.font.size = Pt(13)
    h1.font.bold = True
    h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h1.paragraph_format.space_before = Pt(10)
    h1.paragraph_format.space_after = Pt(4)
    h1.paragraph_format.line_spacing = 1.5
    h1.paragraph_format.keep_with_next = True

    h2 = doc.styles["Heading 2"]
    h2.font.size = Pt(12)
    h2.font.bold = True
    h2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h2.paragraph_format.space_before = Pt(8)
    h2.paragraph_format.space_after = Pt(4)
    h2.paragraph_format.line_spacing = 1.5
    h2.paragraph_format.keep_with_next = True

    h3 = doc.styles["Heading 3"]
    h3.font.size = Pt(12)
    h3.font.bold = True
    h3.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h3.paragraph_format.space_before = Pt(6)
    h3.paragraph_format.space_after = Pt(3)
    h3.paragraph_format.line_spacing = 1.5
    h3.paragraph_format.keep_with_next = True


def restart_numbering(doc: Document, style_name: str = "List Number") -> int | None:
    numbering_part = doc.part.numbering_part
    numbering_elm = numbering_part.numbering_definitions._numbering
    list_style = doc.styles[style_name]
    base_num_id = list_style._element.pPr.numPr.numId.val

    abstract_num_id = None
    for num in numbering_elm.findall(qn("w:num")):
        if num.get(qn("w:numId")) == str(base_num_id):
            abstract_num_id = num.find(qn("w:abstractNumId")).get(qn("w:val"))
            break
    if abstract_num_id is None:
        return None

    existing_ids = [int(n.get(qn("w:numId"))) for n in numbering_elm.findall(qn("w:num"))]
    new_num_id = max(existing_ids) + 1 if existing_ids else 10

    new_num = parse_xml(
        f'<w:num {nsdecls("w")} w:numId="{new_num_id}">'
        f'<w:abstractNumId w:val="{abstract_num_id}"/>'
        f'<w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride>'
        f"</w:num>"
    )
    numbering_elm.append(new_num)
    return new_num_id


def apply_num_id(paragraph, num_id: int) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    numPr = pPr.find(qn("w:numPr"))
    if numPr is None:
        numPr = OxmlElement("w:numPr")
        pPr.append(numPr)
    ilvl = numPr.find(qn("w:ilvl"))
    if ilvl is None:
        ilvl = OxmlElement("w:ilvl")
        ilvl.set(qn("w:val"), "0")
        numPr.append(ilvl)
    numId_elm = numPr.find(qn("w:numId"))
    if numId_elm is None:
        numId_elm = OxmlElement("w:numId")
        numPr.append(numId_elm)
    numId_elm.set(qn("w:val"), str(num_id))


def add_inline_runs(
    paragraph,
    text: str,
    size_pt: float = 12,
    default_bold: bool = False,
    default_italic: bool = False,
) -> None:
    """Parse **bold**, *italic*, and `code` spans cleanly."""
    token_re = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")
    pos = 0
    for m in token_re.finditer(text):
        if m.start() > pos:
            r = paragraph.add_run(text[pos : m.start()])
            apply_font(r, size_pt, bold=default_bold, italic=default_italic, font_name=FONT_TNR)
        tok = m.group(0)
        if tok.startswith("**"):
            r = paragraph.add_run(tok[2:-2])
            apply_font(r, size_pt, bold=True, italic=default_italic, font_name=FONT_TNR)
        elif tok.startswith("*"):
            r = paragraph.add_run(tok[1:-1])
            apply_font(r, size_pt, bold=default_bold, italic=True, font_name=FONT_TNR)
        else:
            r = paragraph.add_run(tok[1:-1])
            apply_font(r, max(size_pt - 1, 9.5), bold=default_bold, italic=False, font_name=FONT_MONO)
        pos = m.end()
    if pos < len(text):
        r = paragraph.add_run(text[pos:])
        apply_font(r, size_pt, bold=default_bold, italic=default_italic, font_name=FONT_TNR)


def add_h1(doc: Document, title: str, page_break: bool = False) -> None:
    if page_break:
        doc.add_page_break()
    p = doc.add_heading(level=1)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(title)
    apply_font(r, 13, bold=True)


def add_h2(doc: Document, title: str) -> None:
    p = doc.add_heading(level=2)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(title)
    apply_font(r, 12, bold=True)


def add_h3(doc: Document, title: str) -> None:
    p = doc.add_heading(level=3)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(title)
    apply_font(r, 12, bold=True)


def add_p(doc: Document, text: str, justify: bool = True) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if justify else WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    add_inline_runs(p, text, size_pt=12)


def add_numbered_list(doc: Document, items: list[str]) -> None:
    num_id = restart_numbering(doc, "List Number")
    for item in items:
        p = doc.add_paragraph(style="List Number")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        if num_id is not None:
            apply_num_id(p, num_id)
        add_inline_runs(p, item, size_pt=12)


def add_bullet_list(doc: Document, items: list[str]) -> None:
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        add_inline_runs(p, item, size_pt=12)


def set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def set_table_black_borders(table) -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        '<w:left w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        '<w:right w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        "</w:tblBorders>"
    )
    tblPr.append(borders)


def add_table(doc: Document, headers: list[str], rows: list[list[str]], has_header: bool = True) -> None:
    total_rows = len(rows) + (1 if has_header else 0)
    table = doc.add_table(rows=total_rows, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_black_borders(table)

    start_idx = 0
    if has_header:
        for j, h in enumerate(headers):
            cell = table.rows[0].cells[j]
            set_cell_shading(cell, "E5E7EB")
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            add_inline_runs(p, h, size_pt=11, default_bold=True)
        start_idx = 1

    for i, row in enumerate(rows, start=start_idx):
        for j, val in enumerate(row):
            cell = table.rows[i].cells[j]
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            is_key_col = (not has_header) and (j == 0)
            add_inline_runs(p, val, size_pt=11, default_bold=is_key_col)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_intinya_box(doc: Document, text: str) -> None:
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_black_borders(table)
    cell = table.rows[0].cells[0]
    set_cell_shading(cell, "FEF9E7")
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.35
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    add_inline_runs(p, f"**Intinya.** {text}", size_pt=11.5)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_code_box(doc: Document, code_text: str) -> None:
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:left w:val="single" w:sz="18" w:space="0" w:color="000000"/>'
        '<w:bottom w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '<w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        "</w:tblBorders>"
    )
    tblPr.append(borders)
    cell = table.rows[0].cells[0]
    set_cell_shading(cell, "F3F4F6")
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.1
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(code_text.strip())
    apply_font(r, 9.5, bold=False, italic=False, font_name=FONT_MONO)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_figure(doc: Document, img_path: Path, caption_num: str, caption_text: str, width_in: float = 5.8) -> None:
    if img_path.exists():
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(4)
        p_img.paragraph_format.space_after = Pt(2)
        p_img.paragraph_format.keep_with_next = True
        p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.line_spacing = 1.15
    p_cap.paragraph_format.space_before = Pt(2)
    p_cap.paragraph_format.space_after = Pt(8)
    r1 = p_cap.add_run(f"{caption_num}. ")
    apply_font(r1, 11, bold=True, italic=False)
    r2 = p_cap.add_run(caption_text)
    apply_font(r2, 11, bold=False, italic=True)


def add_page_number_footer(doc: Document) -> None:
    for section in doc.sections:
        section.different_first_page_header_footer = True
        footer = section.footer
        p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r1 = p.add_run()
        apply_font(r1, 11)
        fldChar1 = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>')
        instrText = parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> PAGE </w:instrText>')
        fldChar2 = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="separate"/>')
        fldChar3 = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>')
        r1._r.append(fldChar1)
        r1._r.append(instrText)
        r1._r.append(fldChar2)
        r1._r.append(fldChar3)


def load_colab_tables() -> dict[str, str]:
    """Extract all Colab code and output boxes from the academic docx."""
    src = Document(ACAD_DOCX)
    blocks: dict[str, str] = {}
    for t in src.tables:
        hdr = t.rows[0].cells[0].text.strip()
        if hdr.startswith("Kode Eksekusi Google Colab") or hdr.startswith("Output Eksekusi Google Colab"):
            body = t.rows[1].cells[0].text.strip() if len(t.rows) > 1 else ""
            blocks[hdr] = body
    return blocks


def add_colab_box(doc: Document, header: str, body: str, is_output: bool = False) -> None:
    table = doc.add_table(rows=2, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_black_borders(table)

    c0 = table.rows[0].cells[0]
    set_cell_shading(c0, "E5E7EB")
    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p0.paragraph_format.line_spacing = 1.15
    p0.paragraph_format.space_before = Pt(3)
    p0.paragraph_format.space_after = Pt(3)
    r0 = p0.add_run(header)
    apply_font(r0, 10.5, bold=True, font_name=FONT_TNR)

    c1 = table.rows[1].cells[0]
    set_cell_shading(c1, "F9FAFB" if is_output else "F3F4F6")
    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p1.paragraph_format.line_spacing = 1.08
    p1.paragraph_format.space_before = Pt(3)
    p1.paragraph_format.space_after = Pt(3)
    r1 = p1.add_run(body)
    apply_font(r1, 8.5, bold=False, font_name=FONT_MONO)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def build_doc() -> None:
    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    configure_styles(doc)
    add_page_number_footer(doc)

    # Seed list styles so numbering_part is initialized before restart_numbering
    for st_name in ("List Number", "List Bullet"):
        seed = doc.add_paragraph(style=st_name)
        seed._element.getparent().remove(seed._element)

    # =========================================================
    # HALAMAN 1: SAMPUL MODUL / LAPORAN
    # =========================================================
    for _ in range(2):
        sp = doc.add_paragraph()
        sp.paragraph_format.line_spacing = 1.5

    cover_lines = [
        "LAPORAN DATA PLATFORM ENGINEER",
        "STUDI KASUS: BRAZILIAN E-COMMERCE PUBLIC DATASET BY OLIST",
        "MATERI: PERANCANGAN DAN IMPLEMENTASI DATA PLATFORM\nBERBASIS ARSITEKTUR MEDALLION",
    ]
    for idx, line in enumerate(cover_lines):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(14 if idx < 2 else 36)
        r = p.add_run(line)
        apply_font(r, 12.5 if idx == 0 else 12, bold=True)

    identity_lines = [
        "NAMA ANGGOTA 1 : ____________________________________",
        "NPM            : ____________________________________",
        "NAMA ANGGOTA 2 : ____________________________________",
        "NPM            : ____________________________________",
        "KELAS          : ____________________________________",
    ]
    for line in identity_lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Inches(1.1)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(10)
        r = p.add_run(line)
        apply_font(r, 12, bold=True)

    for _ in range(4):
        sp = doc.add_paragraph()
        sp.paragraph_format.line_spacing = 1.5

    p_inst = doc.add_paragraph()
    p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_inst.paragraph_format.line_spacing = 1.5
    p_inst.paragraph_format.space_after = Pt(10)
    r_inst = p_inst.add_run("INSTITUT INFORMATIKA DAN BISNIS DARMAJAYA")
    apply_font(r_inst, 12, bold=True)

    p_yr = doc.add_paragraph()
    p_yr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_yr.paragraph_format.line_spacing = 1.5
    r_yr = p_yr.add_run("2026")
    apply_font(r_yr, 12, bold=True)

    # =========================================================
    # A. TUJUAN PEMBELAJARAN
    # =========================================================
    add_h1(doc, "A. Tujuan Pembelajaran", page_break=True)
    add_p(
        doc,
        "Laporan ini disusun sebagai dokumentasi perancangan dan implementasi *data platform* skala produksi "
        "menggunakan dataset *Brazilian E-Commerce Public Dataset by Olist*. Seluruh alur *data engineering* "
        "menerapkan pola *Extract, Load, and Transform* (ELT) berbasis arsitektur *Medallion* (`bronze`, `silver`, `gold`) "
        "di atas PostgreSQL 18, orkestrasi transformasi `dbt Core`, validasi portabel di Google Colab (*DuckDB*), serta "
        "penyajian interaktif melalui *dashboard* Streamlit.",
    )
    add_table(
        doc,
        ["Kunci", "Nilai"],
        [
            [
                "CPMK-2",
                "Mahasiswa mampu merancang dan mengimplementasikan *data pipeline* yang mencakup proses akuisisi, "
                "integrasi, transformasi, penyimpanan, dan orkestrasi data menggunakan teknologi *Data Engineering* modern.",
            ],
            ["Sub-CPMK", "Membangun *data platform* berbasis arsitektur *Medallion* dan *Star Schema*."],
            [
                "Penilaian",
                "Laporan implementasi: Praktikum *Ingestion Bronze* (PostgreSQL), Praktikum *Transformasi Silver & Gold* (`dbt`), "
                "dan Eksekusi Portabel *Pipeline* di Google Colab serta *Dashboard* Streamlit.",
            ],
        ],
        has_header=False,
    )

    add_p(doc, "Setelah menyelesaikan perancangan dan implementasi proyek ini, tim pengembang mampu:")
    add_numbered_list(
        doc,
        [
            "Mengidentifikasi permasalahan bisnis dan anomali teknis pada 9 berkas CSV mentah Olist serta merumuskan kebutuhan fungsional *platform*.",
            "Menjalankan pemuatan cepat (*ingestion*) data mentah ke lapisan `bronze` PostgreSQL 18 dan menjelaskan alasan pemilihan pendekatan **ELT** dibandingkan **ETL** tradisional.",
            "Membangun transformasi pembersihan di lapisan `silver` serta model *Star Schema* di lapisan `gold` dengan membedakan entitas **produk** dan **item** (*jumlah item*).",
            "Membuktikan kualitas data melalui 50 pengujian otomatis `dbt test` dan menyajikan temuan empiris lewat Google Colab serta *dashboard* Streamlit Cloud.",
        ],
    )
    add_p(doc, "**Prasyarat Lingkungan:** PostgreSQL 18 (atau Docker Compose), Python 3.11 (`uv`), `dbt-postgres`, dan akses Google Colab.")

    # =========================================================
    # B. MATERI
    # =========================================================
    add_h1(doc, "B. Materi")

    add_h2(doc, "1. Arsitektur Data Platform Medallion ELT dan Alasan Tidak Memakai ETL")
    add_p(
        doc,
        "*Platform* dibangun menggunakan pola **ELT** (*Extract, Load, and Transform*) dengan arsitektur *Medallion* "
        "tiga lapis (`bronze`, `silver`, `gold`) di atas PostgreSQL 18 sebagai *data warehouse* utama dan direplikasi "
        "secara portabel ke Google Colab menggunakan *in-memory* DuckDB SQL.",
    )
    add_p(
        doc,
        "Pemilihan pendekatan **ELT** (dan bukan **ETL** tradisional) didasarkan pada kebutuhan auditabilitas dan "
        "fleksibilitas *pipeline*. Pada pola ETL klasik, data harus dibersihkan terlebih dahulu di luar *database* "
        "sebelum dimuat ke *data warehouse*, sehingga apabila muncul anomali format baru atau perubahan aturan bisnis, "
        "proses ekstraksi dari sumber asli harus diulang dari awal. Sebaliknya, pada pola ELT, seluruh 9 *file* CSV "
        "mentah langsung dimuat apa adanya ke lapisan `bronze` menggunakan `COPY` dalam waktu kurang dari 4,58 detik, "
        "lalu seluruh transformasi dijalankan di dalam *database* oleh `dbt Core`. Dengan cara ini, salinan data mentah "
        "tetap terjaga sebagai sumber kebenaran (*single source of truth*), proses *load* terhindar dari kegagalan "
        "tipe data, dan aturan pembersihan pada lapisan `silver` maupun `gold` dapat diperbarui sewaktu-waktu tanpa "
        "perlu mengulang ekstraksi data mentah.",
    )
    add_figure(
        doc,
        ARCH_IMG,
        "Gambar 1",
        "Arsitektur Data Platform Medallion ELT pada Studi Kasus Olist",
        width_in=6.0,
    )
    add_table(
        doc,
        ["Lapisan (*Schema*)", "Jumlah Tabel", "Total Baris", "Fungsi dan Tanggung Jawab"],
        [
            [
                "`bronze`",
                "9 tabel",
                "1.550.922",
                "Menyimpan salinan mentah 1:1 dari CSV bertipe `TEXT` ditambah kolom audit `_ingested_at`. Menjamin proses *load* tidak pernah gagal akibat anomali tipe data.",
            ],
            [
                "`silver`",
                "8 tabel",
                "569.898",
                "Menyimpan data bersih hasil konversi tipe data, perbaikan *UTF-8 BOM* dan *typo* kolom, penerjemahan kategori, serta deduplikasi geolokasi dan ulasan.",
            ],
            [
                "`gold`",
                "12 tabel",
                "571.097",
                "Menyimpan model *Star Schema* (5 *dimension* dan 4 *fact*) serta 3 *business data mart* siap baca untuk *dashboard* dan kueri analitik.",
            ],
        ],
    )
    add_intinya_box(
        doc,
        "Pendekatan ELT menjaga seluruh data mentah tetap utuh di lapisan *bronze* sehingga perubahan aturan transformasi "
        "di *silver* maupun *gold* dapat dijalankan ulang dengan cepat di dalam *database* tanpa mengulang ekstraksi berkas CSV.",
    )

    add_h2(doc, "2. Stack Teknologi Data Engineering")
    add_p(
        doc,
        "Setiap lapisan *platform* menggunakan komponen teknologi *data engineering* modern yang ringan, modular, dan mudah direplikasi di komputer lokal maupun *cloud*.",
    )
    add_table(
        doc,
        ["Komponen Platform", "Teknologi yang Dipilih", "Alasan Teknis"],
        [
            [
                "*Data warehouse* dan penyimpanan",
                "**PostgreSQL 18.6** (*schema* `bronze`, `silver`, `gold`)",
                "RDBMS *open-source* dengan dukungan kuat terhadap *window functions*, CTE, `COPY` berkecepatan tinggi, serta integrasi penuh dengan `dbt` dan pgAdmin 4.",
            ],
            [
                "*Ingestion* dan *pipeline runner*",
                "**Python 3.11 (`uv`, `psycopg 3`)**",
                "Memungkinkan *streaming* `COPY FROM STDIN` langsung dari CSV berkarakter BOM ke PostgreSQL secara cepat (< 4,58 detik) dan *idempotent*.",
            ],
            [
                "*Transformation and testing*",
                "**dbt Core 1.12 (`dbt-postgres`)**",
                "Transformasi SQL modular, manajemen dependensi DAG, pengujian kualitas data otomatis (`dbt test`), dan dokumentasi *lineage* (`dbt docs`).",
            ],
            [
                "*Serving* dan visualisasi",
                "**Streamlit 1.67 dan Altair**",
                "Menghubungkan langsung lapisan `gold` ke antarmuka web interaktif 4 halaman (*Executive Overview*, *SLA*, *Seller*, *Monitor*).",
            ],
            [
                "*Interactive notebook*",
                "**Google Colab dan DuckDB**",
                "Memungkinkan penguji menjalankan seluruh alur *Bronze-Silver-Gold*, uji kualitas, dan visualisasi grafik langsung di *browser* tanpa instalasi lokal.",
            ],
        ],
    )

    add_h2(doc, "3. Pemodelan Star Schema serta Perbedaan Produk dan Item")
    add_p(
        doc,
        "Pada lapisan `gold`, data bersih dari `silver` dimodelkan menjadi *Star Schema* yang terdiri atas 5 tabel *dimension* "
        "(`dim_customers`, `dim_products`, `dim_sellers`, `dim_geolocation`, `dim_date`), 4 tabel *fact* "
        "(`fct_orders`, `fct_order_items`, `fct_payments`, `fct_reviews`), dan 3 *business data mart* "
        "(`mart_sales_monthly`, `mart_delivery_sla`, `mart_seller_performance`).",
    )
    add_p(
        doc,
        "Dalam pemodelan *star schema* tersebut, terdapat perbedaan konseptual yang tegas antara **produk** dan **item**. "
        "**Produk** (`dim_products`) merepresentasikan entitas master katalog barang unik berdasarkan `product_id` beserta "
        "atribut fisiknya seperti kategori, berat, dan dimensi. Sebaliknya, **item** (`fct_order_items`) merepresentasikan "
        "**jumlah item** atau baris unit barang yang dibeli pada setiap transaksi pesanan (`order_item_id`). Sebagai contoh, "
        "satu produk yang sama dapat tercatat sebagai beberapa *item* apabila dibeli berulang kali, atau satu pesanan dapat "
        "terdiri atas beberapa *jumlah item* sekaligus. Pemisahan kedua konsep ini menjaga agar perhitungan volume *jumlah item* "
        "terjual, harga barang, dan ongkos kirim tetap presisi tanpa mencampuradukkan rincian transaksi dengan data master katalog produk.",
    )
    add_figure(
        doc,
        ERD_IMG,
        "Gambar 2",
        "Entity Relationship Diagram (ERD) Star Schema pada Lapisan Gold",
        width_in=6.0,
    )
    add_intinya_box(
        doc,
        "*Produk* adalah katalog master barang unik (`product_id`), sedangkan *item* adalah rincian *jumlah item* unit "
        "yang dibeli dalam transaksi (`order_item_id`). Pemisahan *granularity* ini mencegah kesalahan agregasi *double counting*.",
    )

    add_h2(doc, "4. Sifat Keandalan Pipeline Data Platform")
    add_p(doc, "Agar *platform* aman dijalankan berulang kali dan mudah diaudit, terdapat empat sifat keandalan yang dibangun pada *pipeline*:")
    add_table(
        doc,
        ["Sifat", "Pertanyaan Kunci", "Wujud pada Platform"],
        [
            ["Berurutan (DAG)", "Apakah tahap berjalan sesuai urutan?", "`dbt` menyusun graf ketergantungan otomatis dari `bronze` → `silver` → `gold`."],
            ["Idempoten", "Bagaimana jika *pipeline* dijalankan ulang?", "`ingest_bronze.py` melakukan `TRUNCATE` + `COPY`, sedangkan model `silver`/`gold` memakai tabel/view terbarui tanpa duplikasi."],
            ["Tervalidasi", "Bagaimana menjamin data tidak cacat?", "50 pengujian otomatis `dbt test` (`unique`, `not_null`, `relationships`, `accepted_values`) dengan hasil 100% PASS."],
            ["Portabel", "Bagaimana jika diuji tanpa server lokal?", "Replikasi penuh pada Google Colab menggunakan DuckDB SQL langsung dari repositori GitHub."],
        ],
    )

    # =========================================================
    # C. STUDI KASUS
    # =========================================================
    add_h1(doc, "C. Studi Kasus: Brazilian E-Commerce Public Dataset by Olist")
    add_p(
        doc,
        "Olist adalah *marketplace* asal Brasil yang menghubungkan ribuan pedagang kecil (*sellers*) dengan pelanggan di "
        "berbagai negara bagian. Dataset publik Olist mencakup 9 berkas CSV (120,2 MB; 1.550.922 baris) dari periode "
        "September 2016 hingga Oktober 2018. Seluruh berkas tersebut masih terisolasi (*data silo*) sehingga memerlukan "
        "analisa masalah bisnis dan teknis sebelum diolah.",
    )
    add_table(
        doc,
        ["Masalah Bisnis", "Temuan Kuantitatif Awal", "Dampak Terhadap Keputusan Bisnis"],
        [
            [
                "Keterlambatan pengiriman",
                "8,11% pesanan terlambat dari estimasi; rata-rata skor ulasan anjlok dari 4,29 (tepat waktu) menjadi 2,57 (terlambat).",
                "Menurunkan kepuasan pelanggan dan reputasi *marketplace* di wilayah dengan SLA logistik buruk.",
            ],
            [
                "Retensi pelanggan rendah",
                "Hanya 3,15% pelanggan yang melakukan pembelian ulang (*repeat customer*).",
                "Tingginya ketergantungan pada akuisisi pelanggan baru yang berbiaya tinggi.",
            ],
            [
                "Risiko *double counting* GMV",
                "Satu `order_id` dapat memiliki banyak `order_item_id` dan banyak baris `payment_sequential`.",
                "Penggabungan langsung antar tabel mentah akan menggandakan angka GMV dan metrik ongkos kirim.",
            ],
        ],
    )

    add_p(doc, "Dari sisi teknis, hasil *profiling* data mentah menunjukkan anomali skema yang dirumuskan ke dalam kebutuhan fungsional berikut:")
    add_table(
        doc,
        ["Kode", "Kebutuhan Fungsional", "Masalah Teknis Sumber yang Diselesaikan"],
        [
            ["**KF-01**", "*Automated Bronze Ingestion*", "Memuat 9 CSV berkarakter *UTF-8 BOM* ke tabel `TEXT` PostgreSQL secara cepat tanpa gagal tipe data."],
            ["**KF-02**", "*Silver Cleansing & Deduplication*", "Meringkas 1.000.163 baris geolokasi menjadi 19.015 kode pos unik; deduplikasi `review_id`; perbaikan *typo* `*lenght` menjadi `length`; isi 612 kategori produk kosong dengan `unknown`."],
            ["**KF-03**", "*Dimensional Modeling (Gold)*", "Membangun *Star Schema* yang memisahkan `dim_products` dan `fct_order_items` serta tabel fakta lain agar agregasi bebas *double counting*."],
            ["**KF-04**", "*Automated Quality Testing*", "Menjalankan 50 skenario pengujian integritas (`unique`, `not_null`, `relationships`, `accepted_values`) otomatis."],
            ["**KF-05**", "*Interactive BI & Colab Portability*", "Menyajikan 4 halaman *dashboard* Streamlit Cloud dan *notebook* Google Colab DuckDB untuk reproduksi langsung."],
        ],
    )

    # =========================================================
    # D. IMPLEMENTASI DAN PRAKTIKUM PLATFORM
    # =========================================================
    add_h1(doc, "D. Implementasi dan Praktikum Platform")
    add_p(
        doc,
        "Implementasi *data platform* dibagi menjadi tiga tahap praktikum yang dapat dijalankan secara lokal maupun daring. "
        "Tautan akses daring yang telah aktif adalah sebagai berikut:",
    )
    add_bullet_list(
        doc,
        [
            "**Dashboard Streamlit Cloud:** https://olist-data-platform.streamlit.app/",
            "**Google Colab (Pipeline & SQL DuckDB):** https://colab.research.google.com/github/Inkayns/olist-data-platform/blob/main/notebooks/olist_data_platform_demo.ipynb",
            "**Repositori Kode Sumber GitHub:** https://github.com/Inkayns/olist-data-platform",
        ],
    )

    # PRAKTIK 1
    add_h2(doc, "Praktik 1. Inisialisasi Database dan Ingestion Lapisan Bronze")
    add_table(
        doc,
        ["Atribut", "Keterangan"],
        [
            ["Tujuan", "Menyalakan server PostgreSQL 18 proyek dan memuat 9 berkas CSV mentah ke skema `bronze`."],
            ["Perkiraan Waktu", "15 menit (eksekusi pemuatan < 5 detik)."],
            ["Yang Terjadi", "Skema `bronze`, `silver`, dan `gold` dibuat pada database `olist_dw`, lalu 1.550.922 baris CSV masuk ke 9 tabel `bronze` lewat `COPY FROM STDIN`."],
        ],
        has_header=False,
    )

    add_h3(doc, "Langkah 1. Menyalakan PostgreSQL 18 dan Inisialisasi Skema")
    add_code_box(
        doc,
        ".\\scripts\\start_postgres.ps1\n"
        "uv run python -m src.init_db",
    )
    add_p(
        doc,
        "Perintah pertama menyalakan layanan PostgreSQL 18 pada *port* `5433` menggunakan direktori `pgdata`. "
        "Skrip `src/init_db.py` kemudian membuat database `olist_dw` beserta tiga skema terpisah: `bronze`, `silver`, dan `gold`.",
    )

    add_h3(doc, "Langkah 2. Memuat 9 Berkas CSV ke Lapisan Bronze")
    add_code_box(
        doc,
        "uv run python -m src.ingest_bronze",
    )
    add_p(
        doc,
        "Skrip `src/ingest_bronze.py` membaca 9 *file* CSV di `data/raw/`, membersihkan karakter *UTF-8 BOM* pada *header* "
        "secara *streaming*, dan memuat 1.550.922 baris ke 9 tabel `bronze` bertipe `TEXT` dalam waktu kurang dari 4,58 detik.",
    )

    # PRAKTIK 2
    add_h2(doc, "Praktik 2. Transformasi Silver, Star Schema Gold, dan Validasi dbt")
    add_table(
        doc,
        ["Atribut", "Keterangan"],
        [
            ["Tujuan", "Membersihkan anomali data di lapisan `silver`, memodelkan `gold`, dan memvalidasi 50 aturan kualitas."],
            ["Perkiraan Waktu", "15 menit."],
            ["Yang Terjadi", "Seluruh model SQL `dbt` dieksekusi berurutan hingga 50 pengujian otomatis (`dbt test`) berstatus PASS."],
        ],
        has_header=False,
    )

    add_h3(doc, "Langkah 1. Pembersihan Data pada Lapisan Silver")
    add_p(doc, "Model `dbt` pada folder `dbt_olist/models/silver/` menyelesaikan seluruh anomali teknis dengan ringkasan hasil berikut:")
    add_table(
        doc,
        ["Tabel / Masalah", "Sebelum (*Bronze*)", "Sesudah (*Silver*)", "Logika Transformasi SQL"],
        [
            ["Geolokasi (`stg_geolocation`)", "1.000.163 baris", "19.015 *zip code* unik", "Agregasi `PERCENTILE_CONT(0.5)` untuk koordinat `lat`/`lng` per kode pos."],
            ["Kategori Produk (`stg_products`)", "612 produk tanpa kategori Inggris", "0 baris kosong", "`COALESCE` ke `'unknown'` serta perbaikan *typo* `*lenght` → `length`."],
            ["Ulasan (`stg_order_reviews`)", "Ada `review_id` ganda", "98.410 ulasan unik", "Deduplikasi memakai `ROW_NUMBER() OVER (PARTITION BY review_id ORDER BY ...)`."],
        ],
    )

    add_h3(doc, "Langkah 2. Menjalankan Transformasi dan 50 Pengujian Otomatis")
    add_code_box(
        doc,
        "uv run python -m src.run_pipeline\n"
        "uv run python -m src.verify_platform",
    )
    add_p(
        doc,
        "Perintah `run_pipeline` menjalankan seluruh siklus `bronze` → `dbt run` (`silver` dan `gold`) → `dbt test`. "
        "Hasil keluaran menunjukkan seluruh 50 skenario pengujian (`unique`, `not_null`, `relationships`, `accepted_values`) "
        "lulus sempurna dengan catatan `PASS=50 WARN=0 ERROR=0`.",
    )

    # PRAKTIK 3
    add_h2(doc, "Praktik 3. Eksekusi Pipeline dan Visualisasi Lengkap pada Google Colab")
    add_table(
        doc,
        ["Atribut", "Keterangan"],
        [
            ["Tujuan", "Menjalankan seluruh *pipeline* *Bronze-Silver-Gold*, validasi kualitas, dan 3 visualisasi grafik di Google Colab."],
            ["Perkiraan Waktu", "15 menit (dapat dijalankan ulang langsung di *browser* melalui DuckDB tanpa instalasi PostgreSQL lokal)."],
            ["Yang Terjadi", "Seluruh 11 sel Google Colab dieksekusi berurutan dari pengunduhan data Kaggle, *profiling*, *Bronze*, *Silver*, *Gold*, validasi, hingga 3 grafik temuan bisnis."],
        ],
        has_header=False,
    )

    colab_blocks = load_colab_tables()

    def emit_colab_pair(sel_num: int, include_output: bool = True) -> None:
        shot_path = COLAB_SHOT_DIR / f"colab_sel_{sel_num:02d}.png"
        if shot_path.exists():
            p_shot = doc.add_paragraph()
            p_shot.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_shot.paragraph_format.space_before = Pt(4)
            p_shot.paragraph_format.space_after = Pt(6)
            p_shot.add_run().add_picture(str(shot_path), width=Inches(6.1))
            return
        k_hdr = f"Kode Eksekusi Google Colab (Sel {sel_num})"
        o_hdr = f"Output Eksekusi Google Colab (Sel {sel_num})"
        if k_hdr in colab_blocks:
            add_colab_box(doc, k_hdr, colab_blocks[k_hdr], is_output=False)
        if include_output and o_hdr in colab_blocks:
            add_colab_box(doc, o_hdr, colab_blocks[o_hdr], is_output=True)

    add_h3(doc, "Langkah 1. Setup dan Pengunduhan Dataset Kaggle (Sel 1)")
    add_p(doc, "Menyiapkan pustaka `duckdb`, `pandas`, dan `matplotlib`, lalu mengunduh 9 berkas CSV Olist dari Kaggle secara otomatis.")
    emit_colab_pair(1)

    add_h3(doc, "Langkah 2. Profiling Data Mentah Sebelum Pengolahan (Sel 2)")
    add_p(doc, "Membaca sampel berkas mentah untuk membuktikan keberadaan 5 permasalahan teknis awal pada dataset Olist.")
    emit_colab_pair(2)

    add_h3(doc, "Langkah 3. Penyimpanan Awal Layer Bronze di DuckDB (Sel 3)")
    add_p(doc, "Memuat seluruh 9 berkas CSV mentah ke skema `bronze.*` pada DuckDB (`olist_dw.duckdb`) dengan tipe teks dan stempel waktu `_ingested_at`.")
    emit_colab_pair(3)

    add_h3(doc, "Langkah 4. Transformasi Data Layer Silver (Sel 4 sampai Sel 6)")
    add_p(
        doc,
        "Transformasi pembersihan dipecah menjadi tiga sel SQL agar mudah ditelusuri: (Sel 4) konversi waktu dan kalkulasi "
        "keterlambatan pesanan serta item, (Sel 5) perbaikan *typo* nama kolom produk, terjemahan kategori Bahasa Inggris, dan pembayaran, "
        "serta (Sel 6) deduplikasi ulasan menggunakan `ROW_NUMBER()` dan deduplikasi 1.000.163 baris geolokasi menjadi 19.015 kode pos unik.",
    )
    emit_colab_pair(4)
    emit_colab_pair(5)
    emit_colab_pair(6)

    add_h3(doc, "Langkah 5. Pembangunan Data Layer Gold Star Schema dan Data Mart (Sel 7 sampai Sel 9)")
    add_p(
        doc,
        "Membentuk lengkap 12 tabel `gold` yang terdiri atas 5 tabel *dimension*, 4 tabel *fact*, dan 3 *business data mart* "
        "(`mart_sales_monthly`, `mart_delivery_sla`, dan `mart_seller_performance`).",
    )
    emit_colab_pair(7)
    emit_colab_pair(8)
    emit_colab_pair(9)

    add_h3(doc, "Langkah 6. Pemrosesan dan Validasi Kualitas Data (Sel 10)")
    add_p(doc, "Menguji seluruh tabel `silver` dan `gold` secara otomatis untuk memastikan nol pelanggaran kunci utama, relasi, dan kategori.")
    emit_colab_pair(10)

    add_h3(doc, "Langkah 7. Visualisasi Hasil Analisa pada Google Colab (Sel 11)")
    add_p(doc, "Berikut kode visualisasi pada Google Colab beserta tiga grafik terpisah yang dihasilkan langsung oleh *notebook*:")
    emit_colab_pair(11, include_output=False)
    add_figure(doc, FIG1_IMG, "Gambar 3", "Tren GMV Bulanan dan Metode Pembayaran E-Commerce Olist", width_in=5.8)
    add_figure(doc, FIG2_IMG, "Gambar 4", "Tingkat Keterlambatan Pengiriman per Negara Bagian (SLA Logistik)", width_in=5.8)
    add_figure(doc, FIG3_IMG, "Gambar 5", "Dampak Keterlambatan Pengiriman terhadap Skor Ulasan Pelanggan", width_in=5.8)

    # =========================================================
    # E. EVALUASI DAN HASIL PENGUJIAN
    # =========================================================
    add_h1(doc, "E. Evaluasi dan Hasil Pengujian")
    add_p(
        doc,
        "Evaluasi dilakukan dengan memeriksa konsistensi metrik antara PostgreSQL 18 (`dbt`), Google Colab (*DuckDB*), "
        "dan *Dashboard* Streamlit Cloud. Seluruh bukti pengujian dan temuan utama dirangkum pada tabel berikut:",
    )
    add_table(
        doc,
        ["Aspek Evaluasi", "Hasil Pengukuran Empiris", "Interpretasi dan Rekomendasi"],
        [
            ["Integritas Kualitas Data (`dbt test`)", "**50 / 50 PASS** (`WARN=0`, `ERROR=0`)", "Seluruh kunci utama, relasi antartabel, dan nilai kategori valid tanpa *orphan record*."],
            ["Kinerja Penjualan & GMV", "**BRL 15,74 juta** dari **98.207** pesanan; puncak Nov 2017 **BRL 1,17 juta**", "Kesiapan infrastruktur perlu diprioritaskan menjelang kampanye *Black Friday*."],
            ["SLA Logistik Wilayah", "Maranhao (**MA**) 19,67%; Rio de Janeiro (**RJ**) **13,47%** dari **12.350** pesanan; Sao Paulo (**SP**) 5,89%; lonjakan Maret 2018 **21,36%**", "Prioritas perbaikan SLA logistik difokuskan pada **RJ** karena kombinasi volume besar dan keterlambatan tinggi."],
            ["Dampak ke Skor Ulasan", "Tepat waktu **4,29** vs Terlambat **2,57** (selisih **1,72 poin**)", "Ketepatan waktu kirim menjadi faktor krusial untuk menjaga kepuasan dan menaikkan *repeat customer* (3,15%)."],
        ],
    )

    add_h2(doc, "Pembagian Tugas Kelompok")
    add_table(
        doc,
        ["Peran Anggota", "Tanggung Jawab Utama", "Artefak Kode yang Dikerjakan"],
        [
            [
                "**Anggota 1 (*Data Engineer*)**",
                "*Profiling* data mentah, inisialisasi PostgreSQL 18, *ingestion* `bronze`, transformasi `silver`, pemodelan *Star Schema* `gold`, dan 50 *dbt tests*.",
                "`src/init_db.py`, `src/ingest_bronze.py`, `dbt_olist/models/silver/*`, `dbt_olist/models/gold/dim_* & fct_*`",
            ],
            [
                "**Anggota 2 (*Analytics & BI Engineer*)**",
                "Pembuatan *business data mart* `gold`, *dashboard* interaktif Streamlit 4 halaman, *notebook* portabel Google Colab, serta dokumentasi laporan.",
                "`dbt_olist/models/gold/mart_*`, `app.py`, `notebooks/olist_data_platform_demo.ipynb`, `docs/`",
            ],
        ],
    )

    # =========================================================
    # F. KESIMPULAN
    # =========================================================
    add_h1(doc, "F. Kesimpulan")
    add_bullet_list(
        doc,
        [
            "*Data platform* berhasil dibangun menggunakan arsitektur **Medallion (`bronze`, `silver`, `gold`)** dengan paradigma **ELT** (bukan ETL tradisional) sehingga seluruh data mentah tetap terjaga di *bronze* untuk audit dan transformasi SQL di `dbt` dapat diulang kapan saja.",
            "Pemodelan **Star Schema** di lapisan `gold` secara tegas memisahkan entitas **produk** (`dim_products`) dan **item** atau **jumlah item** unit transaksi (`fct_order_items`) sehingga metrik GMV, ongkos kirim, dan volume unit terjual bebas dari *double counting*.",
            "Seluruh 50 pengujian kualitas data otomatis pada `dbt test` lulus 100% (`PASS=50 WARN=0 ERROR=0`) dan terverifikasi konsisten baik di PostgreSQL 18 lokal maupun di Google Colab (*DuckDB*).",
            "Analisa bisnis membuktikan keterlambatan pengiriman (8,11%) menurunkan rata-rata skor ulasan dari **4,29** menjadi **2,57**, dengan prioritas perbaikan SLA logistik paling mendesak pada wilayah Rio de Janeiro (**RJ**: keterlambatan 13,47% dari 12.350 pesanan).",
        ],
    )

    # =========================================================
    # REFERENSI
    # =========================================================
    add_h1(doc, "Referensi")
    add_bullet_list(
        doc,
        [
            "Olist & Andre Sionek. *Brazilian E-Commerce Public Dataset by Olist*: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce",
            "dbt Labs. *dbt Core Documentation*: https://docs.getdbt.com/docs/introduction",
            "PostgreSQL Global Development Group. *PostgreSQL 18 Documentation (COPY & Window Functions)*: https://www.postgresql.org/docs/18/",
            "DuckDB Foundation. *DuckDB SQL & Python API Documentation*: https://duckdb.org/docs/",
            "Streamlit Inc. *Streamlit Documentation*: https://docs.streamlit.io/",
        ],
    )

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT_PATH)
    print(f"Saved: {OUT_PATH}")


if __name__ == "__main__":
    build_doc()
