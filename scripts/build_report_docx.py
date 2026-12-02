import re
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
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
ARCH_IMG = DOCS_DIR / "fig_arsitektur_medallion.png"
ERD_IMG = DOCS_DIR / "fig_erd_star_schema.png"


def draw_box(ax, x, y, w, h, title, body, fc, ec, title_color="#0F172A"):
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.04",
        facecolor=fc,
        edgecolor=ec,
        linewidth=1.6,
    )
    ax.add_patch(patch)
    ax.text(
        x + w / 2,
        y + h - 0.16,
        title,
        ha="center",
        va="top",
        fontsize=9.5,
        fontweight="bold",
        color=title_color,
    )
    ax.text(
        x + w / 2,
        y + (h - 0.22) / 2,
        body,
        ha="center",
        va="center",
        fontsize=8.0,
        color="#334155",
        linespacing=1.35,
    )


def draw_arrow(ax, x1, y1, x2, y2, label=""):
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>", color="#475569", lw=1.6),
    )
    if label:
        ax.text(
            (x1 + x2) / 2,
            (y1 + y2) / 2 + 0.08,
            label,
            ha="center",
            va="bottom",
            fontsize=7.5,
            fontweight="bold",
            color="#1E40AF",
        )


def generate_architecture_diagram() -> None:
    fig, ax = plt.subplots(figsize=(11.5, 4.8), dpi=220)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 5.2)
    ax.axis("off")

    ax.text(
        6.0,
        4.95,
        "Arsitektur Data Platform Olist — Medallion ELT (PostgreSQL 18 + dbt + Streamlit)",
        ha="center",
        va="top",
        fontsize=12,
        fontweight="bold",
        color="#0F172A",
    )

    # Warehouse outer container
    dwh_frame = FancyBboxPatch(
        (3.85, 1.55),
        5.55,
        2.95,
        boxstyle="round,pad=0.02,rounding_size=0.06",
        facecolor="#F8FAFC",
        edgecolor="#2563EB",
        linewidth=1.5,
        linestyle="--",
    )
    ax.add_patch(dwh_frame)
    ax.text(
        6.625,
        4.38,
        "PostgreSQL 18 Data Warehouse (Database: olist_dw)",
        ha="center",
        va="top",
        fontsize=9.5,
        fontweight="bold",
        color="#1D4ED8",
    )

    draw_box(ax, 0.2, 2.0, 1.55, 1.9, "Raw Data Zone", "9 File CSV Olist\n(120,2 MB)\n1.550.922 baris", "#F1F5F9", "#64748B")
    draw_box(ax, 2.05, 2.0, 1.5, 1.9, "Ingestion", "Python + psycopg\nPostgreSQL COPY\n(4,58 detik)", "#EFF6FF", "#2563EB", "#1E3A8A")

    draw_box(ax, 4.02, 1.85, 1.5, 2.15, "Bronze Layer", "9 Tabel Mentah\nTipe TEXT 1:1\n+ _ingested_at", "#FEF3C7", "#D97706", "#92400E")
    draw_box(ax, 5.88, 1.85, 1.5, 2.15, "Silver Layer", "8 Tabel Bersih\nFix BOM & typo\nDedup Geo 19k", "#E2E8F0", "#475569", "#1E293B")
    draw_box(ax, 7.74, 1.85, 1.5, 2.15, "Gold Layer", "5 Dimension\n4 Fact (Star)\n3 Data Mart", "#DCFCE7", "#16A34A", "#166534")

    draw_box(ax, 9.75, 2.95, 2.05, 1.25, "Streamlit Dashboard", "4 Halaman Web Interaktif\nKPI, SLA, Seller & Monitor", "#EDE9FE", "#7C3AED", "#5B21B6")
    draw_box(ax, 9.75, 1.45, 2.05, 1.2, "pgAdmin 4 & SQL", "Eksplorasi Tabel GUI\n& Ad-hoc Query", "#F1F5F9", "#475569")

    draw_box(
        ax,
        1.5,
        0.15,
        8.6,
        1.1,
        "Pemrosesan, Pengujian & Tata Kelola (Orchestration & Quality)",
        "Pipeline Runner (src/run_pipeline.py)  |  dbt test: 50/50 PASS (PK, FK, Not Null, Domain)\ndbt docs: Katalog Tabel & Interactive Data Lineage Graph",
        "#FFF7ED",
        "#EA580C",
        "#9A3412",
    )

    draw_arrow(ax, 1.77, 2.95, 2.03, 2.95)
    draw_arrow(ax, 3.57, 2.95, 4.00, 2.95, "COPY")
    draw_arrow(ax, 5.54, 2.95, 5.86, 2.95, "dbt")
    draw_arrow(ax, 7.40, 2.95, 7.72, 2.95, "dbt")
    draw_arrow(ax, 9.26, 3.3, 9.73, 3.55)
    draw_arrow(ax, 9.26, 2.55, 9.73, 2.15)

    plt.tight_layout(pad=0.3)
    fig.savefig(ARCH_IMG, dpi=220, facecolor="white")
    plt.close(fig)


def generate_erd_diagram() -> None:
    fig, ax = plt.subplots(figsize=(11.5, 6.0), dpi=220)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6.4)
    ax.axis("off")

    ax.text(
        6.0,
        6.2,
        "Skema Dimensional Star Schema & Data Mart (Layer Gold — olist_dw)",
        ha="center",
        va="top",
        fontsize=12,
        fontweight="bold",
        color="#0F172A",
    )

    # Dimensions (left & top/bottom)
    draw_box(ax, 0.3, 4.2, 2.4, 1.55, "dim_customers (99.441)", "PK: customer_id\ncustomer_unique_id\ncustomer_city, state\nis_repeat_customer", "#DBEAFE", "#2563EB", "#1E3A8A")
    draw_box(ax, 0.3, 2.25, 2.4, 1.55, "dim_date (1.096)", "PK: date_key (YYYYMMDD)\nfull_date, year, quarter\nmonth, year_month\nis_weekend", "#DBEAFE", "#2563EB", "#1E3A8A")
    draw_box(ax, 0.3, 0.3, 2.4, 1.55, "dim_geolocation (19.015)", "PK: zip_code_prefix\ncity, state\nlatitude, longitude\n(deduplicated)", "#DBEAFE", "#2563EB", "#1E3A8A")

    draw_box(ax, 9.3, 4.2, 2.4, 1.55, "dim_products (32.951)", "PK: product_id\ncategory_name_en\ncategory_name_pt\nweight_g, volume_cm3", "#DBEAFE", "#2563EB", "#1E3A8A")
    draw_box(ax, 9.3, 2.25, 2.4, 1.55, "dim_sellers (3.095)", "PK: seller_id\nzip_code_prefix\nseller_city, state\nlatitude, longitude", "#DBEAFE", "#2563EB", "#1E3A8A")

    # Facts (center)
    draw_box(ax, 3.55, 3.85, 2.45, 1.9, "fct_orders (99.441)", "PK: order_id\nFK: customer_id, date_key\norder_gmv, total_payment\ndelivery_days, is_late\navg_review_score", "#FEF3C7", "#D97706", "#92400E")
    draw_box(ax, 6.25, 3.85, 2.45, 1.9, "fct_order_items (112.650)", "PK: order_item_key\nFK: order_id, product_id\nFK: seller_id, customer_id\nprice, freight_value\ntotal_item_value", "#FEF3C7", "#D97706", "#92400E")
    draw_box(ax, 3.55, 1.95, 2.45, 1.5, "fct_payments (103.886)", "PK: payment_key\nFK: order_id, date_key\npayment_type\npayment_installments, value", "#FEF3C7", "#D97706", "#92400E")
    draw_box(ax, 6.25, 1.95, 2.45, 1.5, "fct_reviews (99.224)", "PK: review_order_key\nFK: order_id, date_key\nreview_score (1-5)\nhas_comment", "#FEF3C7", "#D97706", "#92400E")

    # Marts (bottom right/center)
    draw_box(
        ax,
        3.55,
        0.3,
        8.15,
        1.25,
        "Business Data Marts (Siap Konsumsi Dashboard & Pelaporan)",
        "mart_sales_monthly (24 baris: GMV, order, AOV, review, % telat)   |   mart_delivery_sla (27 baris: SLA per state)\nmart_seller_performance (3.053 baris: ranking revenue, rating, & SLA seller)",
        "#DCFCE7",
        "#16A34A",
        "#166534",
    )

    # Relationships
    draw_arrow(ax, 2.72, 4.95, 3.53, 4.95)
    draw_arrow(ax, 2.72, 3.15, 3.53, 4.25)
    draw_arrow(ax, 2.72, 2.8, 3.53, 2.7)
    draw_arrow(ax, 9.28, 4.95, 8.72, 4.95)
    draw_arrow(ax, 9.28, 3.05, 8.72, 4.35)
    draw_arrow(ax, 6.02, 4.8, 6.23, 4.8)
    draw_arrow(ax, 4.78, 3.83, 4.78, 3.47)
    draw_arrow(ax, 5.75, 3.83, 6.65, 3.47)
    draw_arrow(ax, 5.1, 1.93, 5.1, 1.57)
    draw_arrow(ax, 7.45, 1.93, 7.45, 1.57)

    plt.tight_layout(pad=0.3)
    fig.savefig(ERD_IMG, dpi=220, facecolor="white")
    plt.close(fig)


def set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_table_borders(table) -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>'
        '<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        "</w:tblBorders>"
    )
    tblPr.append(borders)


def add_formatted_runs(paragraph, text: str) -> None:
    # Strip markdown links [label](url) -> label (url)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", text)
    tokens = re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)", text)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            run = paragraph.add_run(tok[2:-2])
            run.bold = True
        elif tok.startswith("*") and tok.endswith("*"):
            run = paragraph.add_run(tok[1:-1])
            run.italic = True
        elif tok.startswith("`") and tok.endswith("`"):
            run = paragraph.add_run(tok[1:-1])
            run.font.name = "Consolas"
            run.font.size = Pt(9.5)
            run.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
        else:
            paragraph.add_run(tok)


def add_page_number_footer(section) -> None:
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r1 = p.add_run("Olist E-Commerce Data Platform — Halaman ")
    r1.font.size = Pt(8.5)
    r1.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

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
    set_table_borders(table)

    for r_idx, row_data in enumerate(rows):
        row = table.rows[r_idx]
        for c_idx in range(col_count):
            cell = row.cells[c_idx]
            val = row_data[c_idx] if c_idx < len(row_data) else ""
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            add_formatted_runs(p, val)
            for run in p.runs:
                run.font.size = Pt(9.0)
                if r_idx == 0:
                    run.bold = True
                    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            if r_idx == 0:
                set_cell_shading(cell, "1E3A8A")
            elif r_idx % 2 == 0:
                set_cell_shading(cell, "F8FAFC")

    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def build_docx() -> None:
    generate_architecture_diagram()
    generate_erd_diagram()

    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.85)
        section.bottom_margin = Inches(0.85)
        section.left_margin = Inches(0.9)
        section.right_margin = Inches(0.9)
        add_page_number_footer(section)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(10.5)
    normal_style.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    lines = MD_PATH.read_text(encoding="utf-8").splitlines()
    i = 0
    mermaid_idx = 0
    mermaid_images = [
        (ARCH_IMG, "Gambar 3.1 Arsitektur Data Platform Olist (Medallion ELT)"),
        (ERD_IMG, "Gambar 3.2 Entity-Relationship Diagram (Star Schema & Business Data Mart)"),
    ]

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped or stripped == "---":
            i += 1
            continue

        # Mermaid code block -> embed generated PNG diagram
        if stripped.startswith("```mermaid"):
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                i += 1
            i += 1
            if mermaid_idx < len(mermaid_images):
                img_path, caption = mermaid_images[mermaid_idx]
                p_img = doc.add_paragraph()
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_img.add_run().add_picture(str(img_path), width=Inches(6.5))
                p_cap = doc.add_paragraph()
                p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                r_cap = p_cap.add_run(caption)
                r_cap.italic = True
                r_cap.font.size = Pt(9.0)
                r_cap.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
                mermaid_idx += 1
            continue

        # Markdown table
        if stripped.startswith("|") and stripped.endswith("|"):
            tbl_lines = []
            while i < len(lines) and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                tbl_lines.append(lines[i])
                i += 1
            add_table_from_md(doc, tbl_lines)
            continue

        # Headings
        if stripped.startswith("# "):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(4)
            r = p.add_run(stripped[2:].strip())
            r.bold = True
            r.font.size = Pt(16)
            r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
        elif stripped.startswith("## "):
            text = stripped[3:].strip()
            if text.startswith("BAB "):
                doc.add_page_break()
                h = doc.add_heading(text, level=1)
                for run in h.runs:
                    run.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
            else:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_after = Pt(12)
                r = p.add_run(text)
                r.bold = True
                r.font.size = Pt(12.5)
                r.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
        elif stripped.startswith("### "):
            h = doc.add_heading(stripped[4:].strip(), level=2)
            for run in h.runs:
                run.font.color.rgb = RGBColor(0x1D, 0x4E, 0xD8)
        elif stripped.startswith("#### "):
            h = doc.add_heading(stripped[5:].strip(), level=3)
            for run in h.runs:
                run.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
        elif re.match(r"^\d+\.\s+", stripped):
            p = doc.add_paragraph(style="List Number")
            p.paragraph_format.space_after = Pt(3)
            add_formatted_runs(p, re.sub(r"^\d+\.\s+", "", stripped))
        elif stripped.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.space_after = Pt(2)
            add_formatted_runs(p, stripped[2:].strip())
        else:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(5)
            add_formatted_runs(p, stripped)

        i += 1

    doc.save(DOCX_PATH)
    print(f"Word report berhasil dibuat: {DOCX_PATH}")


if __name__ == "__main__":
    build_docx()
