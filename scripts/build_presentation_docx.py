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
OUT_PATH = DOCS_DIR / "PANDUAN_PRESENTASI_OLIST.docx"

BLACK = RGBColor(0x00, 0x00, 0x00)
FONT_NAME = "Times New Roman"


def set_rfonts(rPr) -> None:
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), FONT_NAME)
    rFonts.set(qn("w:hAnsi"), FONT_NAME)
    rFonts.set(qn("w:cs"), FONT_NAME)
    rFonts.set(qn("w:eastAsia"), FONT_NAME)


def apply_tnr(run, size_pt: float, bold: bool | None = None, italic: bool | None = None) -> None:
    run.font.name = FONT_NAME
    run.font.size = Pt(size_pt)
    run.font.color.rgb = BLACK
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    set_rfonts(run._r.get_or_add_rPr())


def configure_styles(doc: Document) -> None:
    for style_name in ["Normal", "List Number", "Heading 1", "Heading 2"]:
        if style_name not in doc.styles:
            continue
        st = doc.styles[style_name]
        st.font.name = FONT_NAME
        st.font.color.rgb = BLACK
        set_rfonts(st._element.get_or_add_rPr())

    normal = doc.styles["Normal"]
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = 1.5

    list_num = doc.styles["List Number"]
    list_num.font.size = Pt(12)
    list_num.paragraph_format.line_spacing = 1.5

    h1 = doc.styles["Heading 1"]
    h1.font.size = Pt(14)
    h1.font.bold = True
    h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h1.paragraph_format.space_before = Pt(6)
    h1.paragraph_format.space_after = Pt(6)
    h1.paragraph_format.line_spacing = 1.5
    h1.paragraph_format.keep_with_next = True

    h2 = doc.styles["Heading 2"]
    h2.font.size = Pt(12)
    h2.font.bold = True
    h2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h2.paragraph_format.space_before = Pt(6)
    h2.paragraph_format.space_after = Pt(6)
    h2.paragraph_format.line_spacing = 1.5
    h2.paragraph_format.keep_with_next = True


def restart_numbering(doc: Document) -> int | None:
    numbering_part = doc.part.numbering_part
    numbering_elm = numbering_part.numbering_definitions._numbering
    list_num_style = doc.styles["List Number"]
    base_num_id = list_num_style._element.pPr.numPr.numId.val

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


def add_inline_runs(paragraph, text: str, size_pt: float = 12, default_bold: bool = False) -> None:
    """Parse **bold** and *italic* markers into Times New Roman black runs."""
    token_re = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*)")
    pos = 0
    for m in token_re.finditer(text):
        if m.start() > pos:
            r = paragraph.add_run(text[pos : m.start()])
            apply_tnr(r, size_pt, bold=default_bold, italic=False)
        tok = m.group(0)
        if tok.startswith("**"):
            r = paragraph.add_run(tok[2:-2])
            apply_tnr(r, size_pt, bold=True, italic=False)
        else:
            r = paragraph.add_run(tok[1:-1])
            apply_tnr(r, size_pt, bold=default_bold, italic=True)
        pos = m.end()
    if pos < len(text):
        r = paragraph.add_run(text[pos:])
        apply_tnr(r, size_pt, bold=default_bold, italic=False)


def add_body_p(doc: Document, text: str, indent: bool = True) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    if indent:
        p.paragraph_format.first_line_indent = Inches(0.5)
    add_inline_runs(p, text, size_pt=12)


def add_quote_p(doc: Document, text: str) -> None:
    """Spoken script paragraph with standard 0.5-inch first-line indent and 1.5 spacing."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.first_line_indent = Inches(0.5)
    add_inline_runs(p, text, size_pt=12)


def add_label_p(doc: Document, label: str, content: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.first_line_indent = Inches(0.5)
    r_lbl = p.add_run(label + " ")
    apply_tnr(r_lbl, 12, bold=True, italic=False)
    add_inline_runs(p, content, size_pt=12)


def add_numbered_list(doc: Document, items: list[str]) -> None:
    # Ensure List Number style is initialized in numbering part before restarting
    num_id = restart_numbering(doc)
    for item in items:
        p = doc.add_paragraph(style="List Number")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        if num_id is not None:
            apply_num_id(p, num_id)
        add_inline_runs(p, item, size_pt=12)


def add_h1(doc: Document, title: str, page_break: bool = True) -> None:
    if page_break:
        doc.add_page_break()
    p = doc.add_heading(level=1)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(title)
    apply_tnr(r, 14, bold=True, italic=False)


def add_h2(doc: Document, title: str) -> None:
    p = doc.add_heading(level=2)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(title)
    apply_tnr(r, 12, bold=True, italic=False)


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


def add_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_black_borders(table)

    for j, h in enumerate(headers):
        cell = table.rows[0].cells[j]
        set_cell_shading(cell, "E5E7EB")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        add_inline_runs(p, h, size_pt=11, default_bold=True)

    for i, row in enumerate(rows, start=1):
        for j, val in enumerate(row):
            cell = table.rows[i].cells[j]
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            add_inline_runs(p, val, size_pt=11, default_bold=False)


def add_page_number_footer(doc: Document) -> None:
    for section in doc.sections:
        section.different_first_page_header_footer = True
        footer = section.footer
        p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r1 = p.add_run()
        apply_tnr(r1, 10)
        fldChar1 = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>')
        instrText = parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> PAGE </w:instrText>')
        fldChar2 = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="separate"/>')
        fldChar3 = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>')
        r1._r.append(fldChar1)
        r1._r.append(instrText)
        r1._r.append(fldChar2)
        r1._r.append(fldChar3)


def build_doc() -> None:
    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    configure_styles(doc)
    add_page_number_footer(doc)

    # Seed List Number once so numbering_part exists before restart_numbering
    seed = doc.add_paragraph(style="List Number")
    seed._element.getparent().remove(seed._element)

    # Cover / Title Page
    for _ in range(3):
        sp = doc.add_paragraph()
        sp.paragraph_format.line_spacing = 1.5

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.line_spacing = 1.5
    p_title.paragraph_format.space_after = Pt(12)
    r_t = p_title.add_run(
        "PANDUAN PRESENTASI DAN NASKAH LISAN\n"
        "PERANCANGAN DAN IMPLEMENTASI DATA PLATFORM\n"
        "E-COMMERCE BERBASIS ARSITEKTUR MEDALLION"
    )
    apply_tnr(r_t, 14, bold=True)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.line_spacing = 1.5
    p_sub.paragraph_format.space_after = Pt(24)
    add_inline_runs(
        p_sub,
        "Disusun sebagai Pedoman Penyampaian *Slide* Presentasi (11 *Slide*), "
        "Demonstrasi Langsung (*Live Demo*), dan Antisipasi Tanya Jawab",
        size_pt=12,
    )

    p_meta = doc.add_paragraph()
    p_meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_meta.paragraph_format.line_spacing = 1.5
    add_inline_runs(
        p_meta,
        "**Studi Kasus:** *Brazilian E-Commerce Public Dataset by Olist*\n"
        "**Tim Penyaji:** Kelompok 2 Orang (Presenter 1 dan Presenter 2)\n"
        "**Total Durasi:** 10 Menit Presentasi + 2 Menit *Live Demo*",
        size_pt=12,
    )

    # Persiapan Sebelum Maju
    add_h1(doc, "PERSIAPAN SEBELUM PRESENTASI", page_break=True)
    add_body_p(
        doc,
        "Agar presentasi berjalan lancar dan terlihat meyakinkan di hadapan dosen serta audiens, "
        "kedua anggota kelompok perlu menyiapkan empat tab utama sebelum maju ke depan kelas. "
        "Persiapan ini memastikan transisi dari paparan *slide* menuju demonstrasi langsung tidak terhambat kendala teknis.",
    )
    add_numbered_list(
        doc,
        [
            "Buka file presentasi PowerPoint (*Data_Platform_E-Commerce_Berbasis_Arsitektur_Medallion.pptx*) dalam mode *Slide Show* layar penuh sebagai tampilan utama.",
            "Buka tab *browser* pertama ke alamat *Dashboard Streamlit Cloud* di https://olist-data-platform.streamlit.app/ dan pastikan halaman sudah termuat penuh (tidak sedang *sleeping*).",
            "Buka tab *browser* kedua ke *Google Colab Notebook* di https://colab.research.google.com/github/Inkayns/olist-data-platform/blob/main/notebooks/olist_data_platform_demo.ipynb untuk menunjukkan eksekusi *DuckDB* dan grafik analitik apabila diminta.",
            "Buka tab *browser* ketiga ke repositori *GitHub* di https://github.com/Inkayns/olist-data-platform sebagai bukti keterbukaan kode sumber, model *dbt*, dan hasil pengujian.",
        ],
    )

    add_body_p(
        doc,
        "Pembagian peran antara Presenter 1 dan Presenter 2 disusun berdasarkan dua bagian besar tugas: "
        "Presenter 1 membawakan identifikasi masalah hingga arsitektur pembersihan data (*Slide* 1 sampai *Slide* 6), "
        "sedangkan Presenter 2 membawakan pemodelan *Star Schema*, validasi kualitas data, temuan bisnis, serta demonstrasi sistem (*Slide* 7 sampai *Slide* 11).",
    )

    add_table(
        doc,
        ["Bagian", "Presenter", "Cakupan Slide", "Estimasi Waktu"],
        [
            ["Pembukaan, Masalah, dan *Ingestion/Silver*", "Presenter 1", "*Slide* 1 sampai *Slide* 6", "5 Menit 30 Detik"],
            ["*Star Schema*, Validasi, Temuan, dan Penutup", "Presenter 2", "*Slide* 7 sampai *Slide* 11", "4 Menit 45 Detik"],
            ["Demonstrasi Langsung (*Live Demo*)", "Presenter 2 (dibantu Presenter 1)", "*Streamlit Cloud*, *Colab*, dan *GitHub*", "2 Menit 00 Detik"],
        ],
    )

    # BAB 1: PRESENTER 1
    add_h1(doc, "BAB 1 NASKAH PRESENTASI PRESENTER 1 SLIDE 1 SAMPAI SLIDE 6", page_break=True)

    add_h2(doc, "1.1 Slide 1 Halaman Judul dan Pengenalan Sistem")
    add_label_p(doc, "Estimasi Waktu:", "30 detik.")
    add_label_p(doc, "Arahan Visual:", "Berdiri tegak, sapu pandangan ke dosen dan audiens, lalu buka presentasi saat *Slide* 1 tampil di layar.")
    add_quote_p(
        doc,
        "Selamat pagi/siang Bapak/Ibu Dosen dan rekan-rekan sekalian. Pada kesempatan ini, kami akan mempresentasikan proyek kami yang berjudul Perancangan dan Implementasi *Data Platform E-Commerce* Berbasis Arsitektur *Medallion* menggunakan studi kasus *Brazilian E-Commerce Public Dataset by Olist*. Saya bertindak sebagai Presenter 1 yang akan membahas latar belakang masalah, kebutuhan sistem, hingga arsitektur pembersihan data, yang nantinya akan dilanjutkan oleh rekan saya sebagai Presenter 2 untuk membahas pemodelan *Star Schema*, validasi data, serta temuan bisnis dan demonstrasi langsung.",
    )

    add_h2(doc, "1.2 Slide 2 Profil Sumber Data Mentah Olist")
    add_label_p(doc, "Estimasi Waktu:", "45 detik.")
    add_label_p(doc, "Arahan Visual:", "Arahkan perhatian audiens ke empat kartu metrik utama di *Slide* 2 (9 *file* CSV, 120,2 MB, 1,55 juta baris, dan sekitar 100 ribu transaksi).")
    add_quote_p(
        doc,
        "Kita mulai dari profil sumber data yang kami gunakan. Dataset publik Olist merekam transaksi *marketplace* di Brasil pada periode September 2016 hingga Oktober 2018. Secara mentah, data ini terdiri atas 9 *file* CSV terpisah dengan total ukuran 120,2 megabita dan total 1.550.922 baris data yang mencakup sekitar 100 ribu transaksi pesanan. Kondisi awal inilah yang menjadi tantangan utama: seluruh *file* masih terisolasi satu sama lain atau bersifat *data silo*, sehingga belum siap langsung dipakai untuk analitik bisnis sebelum dibangun sebuah *data platform* yang terstruktur.",
    )

    add_h2(doc, "1.3 Slide 3 Analisa Masalah Bisnis")
    add_label_p(doc, "Estimasi Waktu:", "60 detik.")
    add_label_p(doc, "Arahan Visual:", "Tunjuk grafik batang di bagian tengah *Slide* 3 yang membandingkan rata-rata skor ulasan tepat waktu dan terlambat.")
    add_quote_p(
        doc,
        "Sebelum merancang sistem, kami melakukan analisa permasalahan bisnis terlebih dahulu. Ada tiga masalah krusial yang kami temukan. Pertama, keterlambatan pengiriman. Tercatat 8,11 persen pesanan mengalami keterlambatan dari estimasi awal, dan seperti terlihat pada grafik di layar, keterlambatan ini menjatuhkan rata-rata skor ulasan pelanggan secara drastis dari 4,29 pada pesanan tepat waktu menjadi hanya 2,57 pada pesanan terlambat. Kedua, retensi pelanggan tergolong sangat rendah karena hanya 3,15 persen pelanggan yang melakukan pembelian ulang atau *repeat customer*. Ketiga, adanya risiko perhitungan ganda atau *double counting* pada angka *Gross Merchandise Value* apabila tabel transaksi langsung digabungkan tanpa menjaga *granularity* pembayaran dan *item* pesanan.",
    )

    add_h2(doc, "1.4 Slide 4 Analisa Masalah Teknis dan Kebutuhan Fungsional")
    add_label_p(doc, "Estimasi Waktu:", "60 detik.")
    add_label_p(doc, "Arahan Visual:", "Tunjuk daftar masalah teknis di sisi kiri *Slide* 4, lalu arahkan ke tabel kebutuhan fungsional KF-01 sampai KF-05 di sisi kanan.")
    add_quote_p(
        doc,
        "Dari sisi teknis, kami menemukan beberapa kecacatan pada data mentah. Tabel geolokasi memiliki lebih dari satu juta baris dengan koordinat duplikat untuk satu kode pos yang sama. Terdapat 612 baris produk tanpa padanan kategori berbahasa Inggris, anomali *header* berupa *UTF-8 BOM* serta salah ketik nama kolom seperti *product_name_lenght*, dan adanya duplikasi *review_id*. Untuk menjawab masalah bisnis dan teknis tersebut, kami merumuskan lima kebutuhan fungsional utama dari KF-01 sampai KF-05: *ingestion* otomatis ke lapisan *Bronze*, standarisasi dan deduplikasi di lapisan *Silver*, pemodelan *Star Schema* di lapisan *Gold*, pengujian kualitas data otomatis, serta penyajian *dashboard* analitik interaktif.",
    )

    add_h2(doc, "1.5 Slide 5 Arsitektur Data Platform Medallion ELT")
    add_label_p(doc, "Estimasi Waktu:", "75 detik.")
    add_label_p(doc, "Arahan Visual:", "Ikuti alur panah pada diagram arsitektur dari kiri ke kanan: *Raw CSV* menuju *Bronze*, *Silver*, *Gold*, hingga *Streamlit* dan *Google Colab*.")
    add_quote_p(
        doc,
        "Menjawab kebutuhan tersebut, kami mengimplementasikan *data platform* dengan paradigma *ELT* berbasis arsitektur *Medallion* di atas *PostgreSQL* versi 18. Pada tahap *Extract and Load*, skrip Python menggunakan protokol *psycopg COPY* memuat seluruh 9 *file* CSV ke 9 tabel lapisan *Bronze* secara mentah tanpa diubah dalam waktu kurang dari 4,58 detik. Selanjutnya, seluruh proses *Transform* dikelola menggunakan *dbt Core*. Lapisan *Bronze* dibersihkan menjadi 8 tabel *Silver*, lalu dimodelkan menjadi 12 tabel *Gold* yang siap dikonsumsi oleh *dashboard* *Streamlit* maupun eksperimen *Google Colab*.",
    )

    add_h2(doc, "1.6 Slide 6 Transformasi dan Pembersihan Data Silver Layer")
    add_label_p(doc, "Estimasi Waktu:", "60 detik.")
    add_label_p(doc, "Arahan Visual:", "Tunjuk tabel perbandingan *Before* dan *After* pada *Slide* 6, lalu berikan isyarat serah terima kepada Presenter 2 di kalimat terakhir.")
    add_quote_p(
        doc,
        "Pada lapisan *Silver*, seluruh anomali teknis diselesaikan secara terprogram melalui model *SQL* di *dbt*. Pertama, 1.000.163 baris geolokasi diagregasi menjadi 19.015 titik kode pos unik menggunakan nilai median koordinat agar relasi ke pelanggan dan penjual tidak meledak. Kedua, 612 produk tanpa terjemahan kategori dipetakan aman menjadi nilai *unknown*. Ketiga, duplikasi ulasan disaring dengan fungsi jendela *ROW_NUMBER()* sehingga hanya menyisakan satu catatan paling mutakhir. Keempat, salah ketik kolom serta karakter *UTF-8 BOM* dinormalisasi sejak awal. Selanjutnya, bagaimana data bersih ini dimodelkan, divalidasi, dan menghasilkan temuan bisnis akan dijelaskan oleh Presenter 2.",
    )

    # BAB 2: PRESENTER 2
    add_h1(doc, "BAB 2 NASKAH PRESENTASI PRESENTER 2 SLIDE 7 SAMPAI SLIDE 11", page_break=True)

    add_h2(doc, "2.1 Slide 7 Pemodelan Data Star Schema dan Data Mart Gold Layer")
    add_label_p(doc, "Estimasi Waktu:", "60 detik.")
    add_label_p(doc, "Arahan Visual:", "Tunjuk diagram *ERD Star Schema* di *Slide* 7, tunjukkan posisi tabel *Fact* di tengah yang dikelilingi tabel *Dimension*.")
    add_quote_p(
        doc,
        "Terima kasih. Saya akan melanjutkan ke lapisan *Gold* pada *Slide* 7. Agar proses kueri analitik cepat dan bebas dari risiko perhitungan ganda, data dari lapisan *Silver* kami modelkan ke dalam arsitektur *Star Schema* yang terdiri atas 5 tabel dimensi, 4 tabel fakta, dan 3 *business data mart*. Di sini kami memisahkan tingkat rincian atau *granularity* secara tegas: *fct_orders* menyimpan satu baris per pesanan untuk menjaga akurasi metrik SLA pengiriman, sedangkan *fct_order_items* menyimpan rincian tiap barang yang dibeli sehingga angka pendapatan produk tetap presisi.",
    )

    add_h2(doc, "2.2 Slide 8 Pemrosesan dan Validasi Kualitas Data")
    add_label_p(doc, "Estimasi Waktu:", "60 detik.")
    add_label_p(doc, "Arahan Visual:", "Tekankan angka 50 dari 50 *dbt test* yang lulus tanpa peringatan maupun galat, serta dukungan portabilitas *DuckDB* di *Google Colab*.")
    add_quote_p(
        doc,
        "Keandalan sebuah *data platform* tidak cukup hanya dari skema yang rapi, tetapi juga harus teruji secara otomatis. Melalui *dbt test*, kami menerapkan 50 skenario pengujian kualitas data yang mencakup uji keunikan dan kelengkapan kunci utama, integritas relasi antartabel agar tidak ada *orphan record*, serta validasi nilai kategori yang diizinkan. Hasilnya, seluruh 50 pengujian berhasil lulus 100 persen dengan 0 peringatan dan 0 galat. Selain itu, alur transformasi yang sama juga dapat dijalankan secara portabel di *Google Colab* menggunakan mesin analitik *DuckDB* langsung dari repositori *GitHub*.",
    )

    add_h2(doc, "2.3 Slide 9 Temuan Empiris Utama Tren Penjualan dan GMV")
    add_label_p(doc, "Estimasi Waktu:", "60 detik.")
    add_label_p(doc, "Arahan Visual:", "Tunjuk titik puncak pada grafik tren bulanan *GMV* di bulan November 2017, lalu arahkan ke poin metode pembayaran dan *Top 5* kategori.")
    add_quote_p(
        doc,
        "Setelah data tervalidasi di lapisan *Gold*, kami memperoleh temuan empiris bisnis utama seperti terlihat pada *Slide* 9. Dari total 98.207 pesanan valid, platform mencatat total *Gross Merchandise Value* sebesar 15,74 juta Real Brasil. Pada grafik tren bulanan, terlihat lonjakan puncak transaksi pada bulan November 2017 bertepatan dengan momen *Black Friday*, yang menembus 1,17 juta Real Brasil dalam satu bulan. Dari sisi pembayaran, kartu kredit mendominasi sebesar 78,34 persen, disusul metode *boleto* sebesar 17,92 persen, dengan kategori terlaris ditempati oleh perlengkapan rumah tangga dan produk kecantikan.",
    )

    add_h2(doc, "2.4 Slide 10 Fokus Perbaikan SLA Logistik Wilayah")
    add_label_p(doc, "Estimasi Waktu:", "60 detik.")
    add_label_p(doc, "Arahan Visual:", "Tunjuk batang teratas pada grafik tingkat keterlambatan per negara bagian, terutama *MA* dan *RJ*.")
    add_quote_p(
        doc,
        "Temuan kedua yang paling menentukan kebijakan operasional adalah kinerja logistik wilayah pada *Slide* 10. Secara persentase tertinggi, negara bagian Maranhao mencatat keterlambatan 19,67 persen, sementara Sao Paulo sebagai pusat volume terbesar justru sangat stabil dengan keterlambatan hanya 5,89 persen. Namun, fokus prioritas perbaikan kami rekomendasikan pada wilayah Rio de Janeiro karena memiliki kombinasi volume besar sebanyak 12.350 pesanan dengan tingkat keterlambatan tinggi mencapai 13,47 persen. Selain itu, grafik historis juga mendeteksi anomali lonjakan keterlambatan nasional pada Maret 2018 sebesar 21,36 persen yang memerlukan audit kurir pada periode tersebut.",
    )

    add_h2(doc, "2.5 Slide 11 Kesimpulan dan Direktori Akses")
    add_label_p(doc, "Estimasi Waktu:", "45 detik.")
    add_label_p(doc, "Arahan Visual:", "Tunjuk tiga tautan direktori akses di *Slide* 11 (*Streamlit Cloud*, *Google Colab*, dan *GitHub*), lalu tutup paparan *slide* sebelum beralih ke demo.")
    add_quote_p(
        doc,
        "Sebagai penutup, seluruh masalah data mentah mulai dari duplikasi geolokasi, anomali karakter, hingga risiko perhitungan ganda telah berhasil diselesaikan melalui arsitektur *Medallion* tiga lapis dengan 50 pengujian otomatis yang lulus sempurna. Hasil akhirnya tidak hanya tersaji secara statis, melainkan dapat diakses langsung melalui *Dashboard Streamlit Cloud*, diuji ulang secara interaktif melalui *Google Colab*, dan diaudit kode sumbernya di *GitHub*. Izinkan kami sekarang memperlihatkan demonstrasi langsung sistemnya dalam waktu dua menit.",
    )

    # BAB 3: LIVE DEMO & TANYA JAWAB
    add_h1(doc, "BAB 3 PANDUAN DEMO LANGSUNG DAN TANYA JAWAB DOSEN", page_break=True)

    add_h2(doc, "3.1 Urutan Demo Langsung Setelah Slide 11")
    add_body_p(
        doc,
        "Setelah menyelesaikan *Slide* 11, Presenter 2 keluar dari tampilan *Slide Show* dan langsung berpindah ke tab *browser* yang sudah disiapkan sebelumnya. "
        "Durasi demonstrasi cukup 2 menit dengan urutan sebagai berikut agar fokus tetap tajam dan tidak melebar:",
    )
    add_numbered_list(
        doc,
        [
            "Buka tab *Dashboard Streamlit Cloud* (https://olist-data-platform.streamlit.app/). Tunjukkan angka KPI utama di halaman depan, lalu ubah salah satu filter wilayah (misalnya memilih *RJ* atau *SP*) untuk membuktikan bahwa grafik tren *GMV* dan tingkat keterlambatan berubah secara dinamis.",
            "Buka tab *Google Colab* yang sudah menjalankan seluruh sel dari atas ke bawah. Tunjukkan sel pemuatan data mentah menjadi lapisan *Bronze*, *Silver*, dan *Gold* menggunakan *DuckDB*, lalu tunjukkan tiga grafik keluaran yang sama dengan yang ada pada laporan dan *slide*.",
            "Buka tab *GitHub* (https://github.com/Inkayns/olist-data-platform). Tunjukkan struktur folder *dbt* (*models/bronze*, *models/silver*, *models/gold*) serta berkas *schema.yml* sebagai bukti nyata konfigurasi 50 pengujian kualitas data otomatis.",
        ],
    )

    add_h2(doc, "3.2 Antisipasi Pertanyaan Dosen dan Jawaban Siap Ucap")
    add_body_p(
        doc,
        "Bagian berikut merangkum lima pertanyaan konseptual dan teknis yang paling sering diajukan dosen penguji beserta jawaban siap ucap yang ringkas, objektif, dan sesuai dengan implementasi proyek.",
    )

    qa_items = [
        (
            "Pertanyaan 1: Mengapa memilih arsitektur ELT dengan Medallion dan tidak memakai ETL tradisional?",
            "Kami memilih *ELT* dengan pola *Medallion* karena data mentah dari 9 *file* CSV dimuat seutuhnya terlebih dahulu ke lapisan *Bronze* dalam waktu di bawah 5 detik menggunakan *psycopg COPY*. Dengan menyimpan salinan mentah di *database*, apabila di kemudian hari ada aturan pembersihan baru di lapisan *Silver* atau kebutuhan metrik baru di *Gold*, kami cukup mengubah skrip *SQL* di *dbt* tanpa harus mengulang proses ekstraksi dari awal.",
        ),
        (
            "Pertanyaan 2: Mengapa laporan menggunakan PostgreSQL 18, tetapi di Google Colab memakai DuckDB?",
            "*PostgreSQL* 18 berperan sebagai *data warehouse* lokal utama untuk alur produksi *dbt Core*. Namun, agar dosen dan penguji dapat langsung menjalankan ulang seluruh alur *Bronze-Silver-Gold* di *cloud* secara portabel tanpa perlu menginstal *server PostgreSQL* di mesin masing-masing, *notebook Google Colab* mengunduh data dari *GitHub* dan mengeksekusi transformasi *SQL* yang setara menggunakan *DuckDB* di dalam memori.",
        ),
        (
            "Pertanyaan 3: Bagaimana cara teknis mencegah double counting antara tabel pesanan, item, dan pembayaran?",
            "Pencegahan dilakukan pada lapisan *Gold* dengan memisahkan *granularity* tabel fakta dan melakukan agregasi sebelum *join*. Satu pesanan bisa memiliki lebih dari satu barang dan lebih dari satu metode pembayaran. Oleh karena itu, metrik pengiriman diletakkan di *fct_orders* dengan kunci unik *order_id*, sedangkan tabel pembayaran diagregasi terlebih dahulu per *order_id* sebelum digabungkan ke mart eksekutif.",
        ),
        (
            "Pertanyaan 4: Apa bukti bahwa proses pembersihan data di Silver benar-benar berhasil dan tidak merusak relasi?",
            "Pertama, kami memeriksa perubahan jumlah baris secara terukur, misalnya tabel geolokasi turun dari 1.000.163 baris menjadi 19.015 kode pos unik. Kedua, kami menjalankan 50 skenario pengujian otomatis di *dbt test* yang memeriksa *unique*, *not_null*, *relationships* antar *foreign key*, dan *accepted_values*. Seluruh 50 pengujian lulus 100 persen tanpa peringatan atau galat.",
        ),
        (
            "Pertanyaan 5: Dari temuan keterlambatan dan retensi pelanggan 3,15 persen, apa rekomendasi bisnis paling konkret?",
            "Dari sisi operasional, prioritas perbaikan SLA logistik diarahkan ke wilayah Rio de Janeiro (*RJ*) karena menggabungkan volume besar sebanyak 12.350 pesanan dengan keterlambatan tinggi 13,47 persen, sekaligus mengaudit lonjakan keterlambatan Maret 2018 sebesar 21,36 persen. Perbaikan ketepatan waktu ini secara langsung menjaga skor ulasan di angka 4,29 sebagai fondasi untuk menaikkan angka *repeat customer* dari 3,15 persen.",
        ),
    ]

    for q, a in qa_items:
        add_label_p(doc, q, "")
        add_quote_p(doc, a)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT_PATH)
    print(f"Saved: {OUT_PATH}")


if __name__ == "__main__":
    build_doc()
