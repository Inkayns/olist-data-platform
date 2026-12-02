# LAPORAN TUGAS KELOMPOK
## Perancangan dan Implementasi Data Platform E-Commerce Berbasis Arsitektur Medallion (Studi Kasus: Olist Brazilian E-Commerce)

| Informasi | Keterangan |
|---|---|
| **Mata Kuliah** | Data Engineering / Rekayasa Platform Data *(sesuaikan nama mata kuliah)* |
| **Anggota 1** | `[Nama Anggota 1]` — `[NIM Anggota 1]` |
| **Anggota 2** | `[Nama Anggota 2]` — `[NIM Anggota 2]` |
| **Studi Kasus** | Olist Brazilian E-Commerce Public Dataset |
| **Rujukan Dataset** | [Kaggle — Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) |
| **Teknologi Utama** | PostgreSQL 18, Python 3.11 (`psycopg`), dbt Core (`dbt-postgres`), Streamlit, Altair, Docker Compose |

---

## BAB 1 — PENDAHULUAN & STUDI KASUS

### 1.1 Latar Belakang Studi Kasus

Olist merupakan platform *department store* terbesar pada ekosistem *marketplace* di Brasil yang menghubungkan usaha kecil dan menengah (*sellers*) ke berbagai saluran penjualan daring melalui satu kontrak terintegrasi. Ketika pelanggan membeli produk dari toko Olist, penjual menerima notifikasi untuk memenuhi pesanan, kemudian mitra logistik mengirimkan pesanan hingga diterima pelanggan dan pelanggan mengisi survei ulasan kepuasan.

Dataset publik Olist di Kaggle berisi catatan riil sekitar **100.000 transaksi e-commerce** selama periode **4 September 2016 hingga 17 Oktober 2018**, mencakup status pesanan, harga, ongkos kirim, metode pembayaran, ulasan pelanggan, atribut produk, data penjual, hingga koordinat geolokasi Brasil. Seluruh data masih terpecah ke dalam **9 file CSV terpisah** dengan total ukuran **120,2 MB** (~1,55 juta baris), sehingga belum siap digunakan untuk pelaporan manajemen maupun analitik lintas dimensi secara konsisten.

### 1.2 Profil Sumber Data Mentah

| No | Nama File CSV | Ukuran | Jumlah Baris | Kolom | Peran Entitas |
|---:|---|---:|---:|---:|---|
| 1 | `olist_orders_dataset.csv` | 16,84 MB | 99.441 | 8 | Transaksi utama & siklus pengiriman |
| 2 | `olist_order_items_dataset.csv` | 14,72 MB | 112.650 | 7 | Rincian item, harga, ongkir, & penjual |
| 3 | `olist_order_payments_dataset.csv` | 5,51 MB | 103.886 | 5 | Rincian pembayaran & cicilan per order |
| 4 | `olist_order_reviews_dataset.csv` | 13,78 MB | 99.224 | 7 | Skor ulasan (1–5) & komentar pelanggan |
| 5 | `olist_customers_dataset.csv` | 8,62 MB | 99.441 | 5 | Identitas pelanggan & lokasi |
| 6 | `olist_products_dataset.csv` | 2,27 MB | 32.951 | 9 | Katalog, kategori Portugis, berat & dimensi |
| 7 | `olist_sellers_dataset.csv` | 0,17 MB | 3.095 | 4 | Data penjual & lokasi |
| 8 | `olist_geolocation_dataset.csv` | 58,44 MB | 1.000.163 | 5 | Koordinat lintang/bujur berdasarkan kode pos |
| 9 | `product_category_name_translation.csv` | <0,01 MB | 71 | 2 | Pemetaan kategori Portugis ke Bahasa Inggris |
| | **Total** | **120,20 MB** | **1.550.922** | — | **9 tabel sumber mentah** |

---

## BAB 2 — ANALISA PERMASALAHAN & KEBUTUHAN (POIN 1)

### 2.1 Identifikasi Permasalahan

Berdasarkan hasil *data profiling* langsung terhadap 9 file CSV mentah Olist, ditemukan dua kelompok permasalahan utama:

#### A. Permasalahan Bisnis
1. **Tingginya Keterlambatan Pengiriman yang Menurunkan Kepuasan Pelanggan:**
   Dari 96.470 pesanan terkirim yang memiliki tanggal estimasi lengkap, sebanyak **7.826 pesanan (8,11%)** diterima melewati estimasi pengiriman. Keterlambatan ini berdampak signifikan pada reputasi platform: rata-rata skor ulasan pesanan tepat waktu mencapai **4,29/5,00**, sedangkan pesanan terlambat anjlok menjadi **2,57/5,00** (penurunan 1,72 poin).
2. **Retensi Pelanggan Sangat Rendah dan Sulit Dilacak pada Data Mentah:**
   Sistem transaksi Olist menghasilkan `customer_id` baru untuk setiap pesanan (99.441 nilai unik), padahal identitas pelanggan sebenarnya berada pada kolom `customer_unique_id` (96.096 nilai unik). Tanpa pemodelan yang benar, tim bisnis akan keliru menghitung jumlah pelanggan maupun *repeat order* (yang faktanya hanya **3,15%** dari pelanggan aktif).
3. **Risiko Salah Hitung Pendapatan (Double-Counting GMV):**
   Satu pesanan (`order_id`) dapat memiliki banyak item (`order_items`, 112.650 baris) sekaligus banyak metode pembayaran (`order_payments`, 103.886 baris, mis. gabungan voucher + kartu kredit). Menggabungkan ketiga file mentah secara langsung di spreadsheet/BI menyebabkan perkalian baris (*fan-out*) dan penggelembungan nilai GMV.
4. **Ketidakseragaman Performa Logistik Antar Wilayah & Penjual:**
   Sebaran pelanggan mencakup 27 negara bagian Brasil dengan perbedaan waktu kirim ekstrem (mis. SP rata-rata 8,76 hari dengan keterlambatan 5,89%, sedangkan RJ 15,31 hari dengan keterlambatan 13,47% dan MA 21,57 hari dengan keterlambatan 19,67%). Manajemen memerlukan pemantauan SLA per wilayah dan per penjual secara terpusat.

#### B. Permasalahan Data Teknis (Data Silo & Data Quality)
1. **Data Silo Tanpa Skema Relasional:** 9 file CSV terpisah tanpa *primary key*, *foreign key*, maupun validasi tipe data.
2. **Duplikasi Masif pada Data Geolokasi:** `olist_geolocation_dataset.csv` memiliki **1.000.163 baris** untuk hanya **19.015 kode pos unik** (rata-rata >52 koordinat per kode pos). Melakukan *join* langsung terhadap tabel pelanggan atau penjual akan meledakkan volume data puluhan kali lipat.
3. **Anomali Encoding & Penamaan Skema:**
   - File `product_category_name_translation.csv` mengandung karakter UTF-8 BOM (`\ufeff`) pada header kolom pertama.
   - File `olist_products_dataset.csv` memiliki *typo* permanen pada nama kolom (`product_name_lenght` dan `product_description_lenght`).
4. **Data Kosong (Missing Values) & Kategori Tidak Terpetakan:**
   - 610 produk tidak memiliki `product_category_name`, panjang nama/deskripsi, maupun jumlah foto; 2 produk tidak memiliki dimensi/berat.
   - 2 kategori produk (`pc_gamer` dan `portateis_cozinha_e_preparadores_de_alimentos`) tidak tersedia di tabel terjemahan bahasa Inggris.
   - 3 baris transaksi pembayaran memiliki `payment_type = 'not_defined'` dengan nilai 0.
   - Kolom `order_approved_at` (160 null), `order_delivered_carrier_date` (1.783 null), dan `order_delivered_customer_date` (2.965 null) kosong untuk pesanan yang belum/gagal terkirim.
5. **Duplikasi Identifier Ulasan:** `olist_order_reviews_dataset.csv` memiliki 99.224 baris, tetapi `review_id` unik hanya 98.410 karena satu ulasan dapat merujuk pada lebih dari satu `order_id` (checkout lintas penjual), sehingga membutuhkan *composite key* `(review_id, order_id)`.

---

### 2.2 Analisa Kebutuhan

#### A. Kebutuhan Fungsional
| Kode | Kebutuhan Fungsional | Target Solusi di Platform |
|---|---|---|
| **KF-01** | *Automated Batch Ingestion* | Memuat 9 file CSV ke lapisan penyimpanan mentah (`bronze`) secara otomatis, cepat, dan idempoten tanpa duplikasi saat dijalankan ulang. |
| **KF-02** | *Data Cleaning & Standardization* | Membersihkan BOM, memperbaiki *typo* kolom, mengonversi tipe data numerik/timestamp, menangani nilai null, menerjemahkan seluruh kategori produk ke Bahasa Inggris, dan mendeduplikasi 1 juta baris geolokasi menjadi 19.015 kode pos unik di lapisan `silver`. |
| **KF-03** | *Dimensional Data Modeling* | Membangun Data Warehouse berbentuk **Star Schema** (tabel *Fact* dan *Dimension*) di lapisan `gold` agar agregasi GMV, item, pembayaran, dan review bebas dari *double-counting*. |
| **KF-04** | *Automated Data Quality Testing* | Menjalankan pengujian otomatis keunikan *primary key*, integritas *foreign key*, *not null*, dan domain nilai (*accepted values*) pada setiap eksekusi pipeline. |
| **KF-05** | *Business Data Mart & Serving* | Menyediakan tabel agregat siap konsumsi (`mart_sales_monthly`, `mart_delivery_sla`, `mart_seller_performance`), katalog *data lineage*, serta dashboard visualisasi interaktif. |

#### B. Kebutuhan Non-Fungsional
1. **Arsitektur Berlapis (Medallion):** Pemisahan tegas antara data mentah (`bronze`), data bersih (`silver`), dan data analitik siap pakai (`gold`) agar proses audit dan perbaikan mudah ditelusuri.
2. **Idempotensi & Reproducibility:** Pipeline dapat dijalankan berulang kali dengan hasil identik, didukung virtual environment terisolasi (`uv`) dan konfigurasi kontainer opsional (`docker-compose.yml`).
3. **Performa Pemrosesan Tinggi:** Proses ingestion 1,55 juta baris harus selesai dalam hitungan detik (menggunakan mekanisme *bulk load* `PostgreSQL COPY`, bukan *row-by-row insert*).
4. **Keterbacaan & Dokumentasi:** Seluruh model dan relasi terdokumentasi otomatis melalui grafik *data lineage* (`dbt docs`) serta dapat diakses secara visual melalui GUI (pgAdmin 4 & Streamlit) tanpa mengharuskan pengguna akhir menulis SQL kompleks.

---

## BAB 3 — IMPLEMENTASI DATA PLATFORM (POIN 2)

### 3.1 Arsitektur Data Platform (Medallion ELT)

Platform dibangun menggunakan pola **ELT (Extract – Load – Transform)** dengan **Medallion Architecture** di atas PostgreSQL 18:

```mermaid
flowchart LR
    subgraph SRC["Sumber Data (Raw Zone)"]
        CSV["9 File CSV Olist<br/>(120,2 MB | 1,55 Juta Baris)"]
    end

    subgraph ING["Pengolahan / Ingestion"]
        PY["Python + psycopg<br/>(PostgreSQL COPY Bulk Load)"]
    end

    subgraph DWH["Penyimpanan: PostgreSQL 18 (Database: olist_dw)"]
        direction LR
        BR["Schema: bronze<br/>9 Tabel Mentah (TEXT)<br/>+ _ingested_at"]
        SL["Schema: silver<br/>8 Tabel Bersih (dbt)<br/>Cleaning & Deduplikasi"]
        GD["Schema: gold<br/>Star Schema (5 Dim, 4 Fact)<br/>+ 3 Business Data Mart"]
        BR -->|"dbt run"| SL -->|"dbt run"| GD
    end

    subgraph QA["Pemrosesan & Tata Kelola"]
        ORCH["Pipeline Runner<br/>(src/run_pipeline.py)"]
        TEST["dbt test<br/>(50 Automated Quality Tests)"]
        DOCS["dbt docs<br/>(Katalog & Lineage Graph)"]
    end

    subgraph SERV["Penyajian / Serving"]
        ST["Streamlit Dashboard<br/>(4 Halaman Interaktif)"]
        PG["pgAdmin 4 & SQL<br/>(Ad-hoc Query)"]
    end

    CSV --> PY --> BR
    ORCH -.-> PY
    ORCH -.-> SL
    ORCH -.-> TEST
    ORCH -.-> DOCS
    GD --> TEST
    GD --> ST
    GD --> PG
```

### 3.2 Pemilihan Stack Teknologi Data Engineering

| Komponen Platform | Teknologi yang Dipilih | Alasan Teknis |
|---|---|---|
| **Data Warehouse & Storage** | **PostgreSQL 18.6** (schema `bronze`, `silver`, `gold`) | RDBMS *open-source* standar industri dengan dukungan kuat terhadap *window functions*, *CTE*, `COPY` berkecepatan tinggi, dan integrasi penuh dengan `dbt` serta pgAdmin 4. |
| **Ingestion & Pipeline Runner** | **Python 3.11 (`uv`, `psycopg 3`)** | Memungkinkan *streaming* `COPY FROM STDIN` langsung dari CSV ber-BOM ke PostgreSQL secara sangat cepat dan idempoten. |
| **Transformation, Modeling & Testing** | **dbt Core 1.12 (`dbt-postgres`)** | Standar industri *Analytics Engineering* untuk transformasi SQL modular, manajemen dependensi DAG, pengujian kualitas data otomatis (`dbt test`), dan dokumentasi *lineage* (`dbt docs`). |
| **Serving & Visualisasi** | **Streamlit 1.67 + Altair** | Menghubungkan langsung lapisan `gold` dan metadata warehouse ke antarmuka web interaktif tanpa perlu memelihara *server BI* berat. |
| **Portabilitas Lingkungan** | **Docker Compose (`docker-compose.yml`)** | Memudahkan anggota tim atau penguji mereplikasi instance PostgreSQL dengan satu perintah di mesin berbeda. |

---

### 3.3 Implementasi Penyimpanan (`olist_dw`)

Database `olist_dw` diinisialisasi otomatis oleh `src/init_db.py` dengan tiga schema terpisah sesuai tanggung jawab Medallion:

| Layer (Schema) | Jumlah Tabel | Total Baris | Fungsi Penyimpanan |
|---|---:|---:|---|
| `bronze` | 9 tabel | 1.550.922 | Menyimpan salinan mentah 1:1 dari CSV bertipe `TEXT` ditambah kolom audit `_ingested_at`. Menjamin proses load tidak pernah gagal akibat anomali tipe data sumber. |
| `silver` | 8 tabel | 569.898 | Menyimpan data bersih hasil normalisasi tipe data, perbaikan skema, penerjemahan kategori, dan deduplikasi. |
| `gold` | 12 tabel | 571.097 | Menyimpan model **Star Schema** (5 Dimension + 4 Fact) dan **3 Data Mart** teragregasi yang siap langsung dibaca dashboard maupun query bisnis. |

---

### 3.4 Implementasi Pengolahan & Pemrosesan Data

1. **High-Speed Idempotent Ingestion (`src/ingest_bronze.py`):**
   - Membaca header CSV dengan encoding `utf-8-sig` (otomatis menghapus karakter BOM `\ufeff` pada `product_category_name_translation.csv`).
   - Melakukan `CREATE TABLE IF NOT EXISTS` dan `TRUNCATE TABLE` sebelum memuat ulang data agar eksekusi berulang tidak menciptakan duplikasi.
   - Menggunakan perintah `COPY bronze.<tabel> (...) FROM STDIN WITH (FORMAT csv, HEADER true, NULL '')` dalam blok 64 KB. Hasil eksekusi aktual: seluruh **1.550.922 baris** (termasuk 1.000.163 baris geolokasi) termuat dalam **4,58 detik**.
2. **End-to-End Orchestration (`src/run_pipeline.py`):**
   - Menjalankan 5 tahap secara berurutan dalam satu perintah (`uv run python -m src.run_pipeline`):
     1. Inisialisasi database & 3 schema Medallion (`init_db.py`)
     2. Bulk ingestion 9 CSV ke `bronze` (`ingest_bronze.py`)
     3. Eksekusi transformasi 20 model Silver & Gold (`dbt run`)
     4. Validasi 50 aturan kualitas data (`dbt test`)
     5. Generasi katalog & diagram lineage (`dbt docs generate`) serta ringkasan jumlah baris (`inspect_db.py`).

---

### 3.5 Implementasi Transformasi Data (Layer Silver)

Seluruh aturan pembersihan diimplementasikan secara deklaratif menggunakan SQL modular pada `dbt_olist/models/silver/`:

| Model Silver | Transformasi Utama yang Diterapkan |
|---|---|
| `stg_orders` | Konversi 5 kolom waktu menjadi `TIMESTAMP`, normalisasi `order_status`, serta kalkulasi kolom turunan `delivery_days`, `estimated_days`, dan flag boolean `is_late_delivery`. |
| `stg_order_items` | Konversi `price` dan `freight_value` menjadi `NUMERIC(12,2)` serta kalkulasi `total_item_value = price + freight_value`. |
| `stg_order_payments` | Konversi `payment_sequential`, `payment_installments`, `payment_value`, dan standardisasi nilai kosong menjadi `'not_defined'`. |
| `stg_order_reviews` | Deduplikasi dengan `ROW_NUMBER() OVER (PARTITION BY review_id, order_id ORDER BY review_answer_timestamp DESC)` dan pembentukan kunci unik komposit `review_order_key`. |
| `stg_customers` | Standardisasi `zip_code_prefix` 5 digit (`LPAD`), normalisasi huruf kecil nama kota dan huruf besar kode negara bagian (`UPPER`). |
| `stg_products` | Perbaikan *typo* kolom (`product_name_length`, `product_description_length`), *left join* terjemahan Inggris, pemetaan manual 2 kategori yang hilang (`pc_gamer`, `kitchen_portable_appliances`), serta pengisian 610 kategori kosong menjadi `'uncategorized'`. |
| `stg_sellers` | Normalisasi format kode pos 5 digit, kota, dan kode negara bagian. |
| `stg_geolocation` | Agregasi **1.000.163 baris → 19.015 kode pos unik** dengan menghitung rata-rata koordinat (`avg_latitude`, `avg_longitude`) sehingga menghilangkan risiko *fan-out join*. |

**Bukti Terukur Sebelum vs Sesudah Transformasi:**

| Aspek Kualitas Data | Sebelum (`bronze`) | Sesudah (`silver` / `gold`) | Dampak |
|---|---:|---:|---|
| Baris tabel geolokasi | 1.000.163 | 19.015 | Reduksi 98,1% duplikasi; aman di-join |
| Produk tanpa kategori Inggris | 612 (610 null + 2 unmapped) | 0 | 100% produk terklasifikasi rapi |
| Nama kolom *typo* di produk | 2 kolom (`*lenght`) | 0 | Skema baku & konsisten |
| Header berkarakter BOM | 1 file | 0 | Query SQL berjalan tanpa error identifier |

---

### 3.6 Implementasi Pembangunan Data (Star Schema & Data Mart di Layer Gold)

Layer `gold` menerapkan pemodelan **Star Schema** agar pengguna analitik dapat melakukan *slice-and-dice* berdasarkan waktu, pelanggan, produk, dan penjual tanpa risiko *double-counting*:

```mermaid
erDiagram
    dim_date ||--o{ fct_orders : "purchase_date_key"
    dim_customers ||--o{ fct_orders : "customer_id"
    dim_date ||--o{ fct_order_items : "purchase_date_key"
    dim_customers ||--o{ fct_order_items : "customer_id"
    dim_products ||--o{ fct_order_items : "product_id"
    dim_sellers ||--o{ fct_order_items : "seller_id"
    dim_geolocation ||--o{ dim_customers : "zip_code_prefix"
    dim_geolocation ||--o{ dim_sellers : "zip_code_prefix"
    fct_orders ||--o{ fct_order_items : "order_id"
    fct_orders ||--o{ fct_payments : "order_id"
    fct_orders ||--o{ fct_reviews : "order_id"

    dim_customers {
        text customer_id PK
        text customer_unique_id
        text customer_state
        bigint lifetime_order_count
        boolean is_repeat_customer
    }
    dim_products {
        text product_id PK
        text category_name_en
        numeric product_weight_g
        numeric product_volume_cm3
    }
    dim_sellers {
        text seller_id PK
        text seller_city
        text seller_state
    }
    dim_date {
        int date_key PK
        date full_date
        int year
        text year_month
        boolean is_weekend
    }
    fct_orders {
        text order_id PK
        text customer_id FK
        int purchase_date_key FK
        numeric order_gmv
        numeric total_payment_value
        numeric avg_review_score
        boolean is_late_delivery
    }
    fct_order_items {
        text order_item_key PK
        text order_id FK
        text product_id FK
        text seller_id FK
        numeric price
        numeric freight_value
    }
```

Selain tabel *Fact* dan *Dimension*, dibangun **3 Business Data Mart** siap pakai:
1. `gold.mart_sales_monthly` (24 baris): Ringkasan bulanan jumlah order, pelanggan unik, total GMV, *Average Order Value*, rata-rata skor review, dan persentase keterlambatan.
2. `gold.mart_delivery_sla` (27 baris): Evaluasi kinerja pengiriman per negara bagian Brasil (total terkirim, total terlambat, % terlambat, rata-rata hari kirim vs estimasi, dan skor review).
3. `gold.mart_seller_performance` (3.053 baris): Peringkat performa penjual berdasarkan jumlah order, item terjual, pendapatan produk, ongkir, skor review, dan tingkat keterlambatan.

---

### 3.7 Pengujian Kualitas Data & Dokumentasi Lineage

Setiap kali pipeline dijalankan, `dbt test` memverifikasi **50 aturan pengujian otomatis** yang mencakup:
- **`unique` & `not_null`** pada seluruh *primary key* di layer Silver dan Gold (`order_id`, `customer_id`, `product_id`, `seller_id`, `zip_code_prefix`, `date_key`, `order_item_key`, `payment_key`, `review_order_key`, serta kunci utama pada ketiga Data Mart).
- **`relationships` (Referential Integrity)** yang memastikan seluruh `customer_id`, `product_id`, `seller_id`, dan `purchase_date_key` pada tabel Fact benar-benar terdaftar pada tabel Dimension terkait.
- **`accepted_values`** yang memverifikasi nilai `review_score` hanya berada pada rentang `[1, 2, 3, 4, 5]` serta `payment_type` sesuai daftar metode pembayaran yang valid.

**Hasil Eksekusi Aktual:** `Done. PASS=50 WARN=0 ERROR=0 SKIP=0 TOTAL=50` (selesai dalam **2,96 detik**).

---

### 3.8 Lapisan Penyajian (Streamlit Dashboard & Explorer)

Aplikasi web `app.py` terhubung langsung ke PostgreSQL 18 (`olist_dw`) dan menyediakan 4 halaman terpadu:
1. **Ringkasan Bisnis:** Menampilkan KPI utama, tren GMV bulanan, Top 10 kategori produk, dan distribusi metode pembayaran dengan filter dinamis tahun & negara bagian.
2. **SLA Pengiriman:** Menampilkan perbandingan tingkat keterlambatan antar negara bagian serta visualisasi *scatter plot* korelasi keterlambatan terhadap skor ulasan.
3. **Performa Seller:** Menampilkan peringkat Top 15 penjual dengan filter minimal jumlah order.
4. **Monitor Data Platform:** Menampilkan jumlah tabel & baris live untuk 3 layer Medallion, tabel bukti *Before vs After*, status 50/50 `dbt test`, serta **Table Explorer** untuk melihat isi seluruh tabel Bronze/Silver/Gold tanpa perlu menulis SQL.

---

## BAB 4 — HASIL ANALISA EMPIRIS & PEMBAHASAN

Hasil kueri langsung terhadap layer `gold.*` pada PostgreSQL 18 menjawab permasalahan bisnis yang dirumuskan pada Bab 2:

### 4.1 Ringkasan Kinerja Transaksi (Non-Canceled / Non-Unavailable)
- **Total Pesanan Valid:** 98.207 pesanan
- **Total GMV (Harga + Ongkir):** BRL 15.735.527,03 (*Average Order Value*: BRL 160,23)
- **Total Pelanggan Unik:** 94.990 pelanggan, dengan *repeat customer* hanya **2.989 pelanggan (3,15%)** — mengonfirmasi bahwa akuisisi pelanggan baru tinggi, tetapi retensi sangat rendah.
- **Puncak Penjualan Bulanan:** November 2017 (momen *Black Friday*) dengan **7.423 pesanan** dan GMV **BRL 1.172.191,68**.

### 4.2 Dampak Keterlambatan Pengiriman terhadap Skor Ulasan
| Status Pengiriman | Jumlah Order | Rata-Rata Lama Kirim | Rata-Rata Skor Review |
|---|---:|---:|---:|
| Tepat Waktu (`is_late_delivery = False`) | 88.644 (91,89%) | 10,88 hari | **4,29 / 5,00** |
| Terlambat (`is_late_delivery = True`) | 7.826 (8,11%) | 31,52 hari | **2,57 / 5,00** |

Temuan di atas membuktikan korelasi kuat antara performa logistik dan kepuasan pelanggan. Puncak masalah logistik terjadi pada **Maret 2018** ketika tingkat keterlambatan melonjak ke **21,36%** dan menurunkan rata-rata skor review bulanan menjadi **3,76**.

### 4.3 Wilayah dengan Tingkat Keterlambatan Tertinggi (Min. 500 Order)
| Negara Bagian | Order Terkirim | Order Terlambat | Late Rate (%) | Rata-Rata Kirim (Hari) | Avg Review Score |
|---|---:|---:|---:|---:|---:|
| MA (Maranhao) | 717 | 141 | **19,67%** | 21,57 | 3,83 |
| CE (Ceara) | 1.279 | 196 | **15,32%** | 21,27 | 3,94 |
| BA (Bahia) | 3.256 | 457 | **14,04%** | 19,34 | 3,93 |
| RJ (Rio de Janeiro) | 12.350 | 1.664 | **13,47%** | 15,31 | 3,97 |
| PA (Para) | 946 | 117 | **12,37%** | 23,77 | 3,91 |
| *Pembanding: SP (Sao Paulo)* | *40.501* | *2.387* | *5,89%* | *8,76* | *4,25* |

Rio de Janeiro (RJ) menjadi prioritas perbaikan logistik paling mendesak karena merupakan pasar terbesar kedua (12.350 order) namun memiliki 1.664 kasus keterlambatan (13,47%).

### 4.4 Kategori Produk & Metode Pembayaran Dominan
- **Top 5 Kategori Produk (Revenue):**
  1. `health_beauty` — BRL 1.255.695,13 (8.800 order)
  2. `watches_gifts` — BRL 1.198.185,21 (5.604 order)
  3. `bed_bath_table` — BRL 1.035.964,06 (9.399 order)
  4. `sports_leisure` — BRL 979.740,92 (7.673 order)
  5. `computers_accessories` — BRL 904.322,02 (6.654 order)
- **Metode Pembayaran:** Kartu kredit mendominasi **78,34%** total nilai transaksi (BRL 12,54 juta), diikuti `boleto` **17,92%** (BRL 2,87 juta), `voucher` **2,37%**, dan `debit_card` **1,36%**.

---

## BAB 5 — PEMBAGIAN KERJA KELOMPOK & PANDUAN DEMO

### 5.1 Pembagian Peran (Kelompok 2 Orang)
| Anggota | Fokus Tanggung Jawab | Artefak Utama |
|---|---|---|
| **Anggota 1 (Data Engineer)** | Profiling data mentah, perancangan penyimpanan PostgreSQL 18, pembangunan ingestion `bronze`, transformasi `silver`, pemodelan Star Schema `gold` di `dbt`, serta automated quality tests (`50/50 PASS`). | `src/init_db.py`, `src/ingest_bronze.py`, `dbt_olist/models/silver/*`, `dbt_olist/models/gold/dim_* & fct_*`, `docker-compose.yml` |
| **Anggota 2 (Analytics Engineer)** | Analisa permasalahan bisnis & kebutuhan KPI, pembangunan 3 Business Data Mart (`gold.mart_*`), orkestrasi runner, dashboard interaktif Streamlit, kueri eksplorasi SQL, serta kompilasi laporan & presentasi. | `dbt_olist/models/gold/mart_*`, `src/run_pipeline.py`, `src/db_queries.py`, `app.py`, `sql/sample_queries.sql`, Laporan Akhir |

### 5.2 Skenario Demo Langsung ke Dosen (~5 Menit)
1. **Jalankan Pipeline End-to-End:** `uv run python -m src.run_pipeline` → memperlihatkan ingestion 1,55 juta baris (4,5 detik), transformasi 20 model dbt, dan **50/50 automated test PASS**.
2. **Tampilkan Lineage Graph di Browser:** `.\scripts\open_dbt_docs.ps1` → klik ikon *Lineage Graph* di pojok kanan bawah untuk memperlihatkan alur `bronze → silver → gold`.
3. **Verifikasi Penyimpanan di pgAdmin 4:** Buka database `olist_dw` (`localhost:5433`) → tunjukkan perbandingan `bronze.geolocation` (1.000.163 baris) vs `silver.stg_geolocation` (19.015 baris) serta eksekusi kueri dari `sql/sample_queries.sql`.
4. **Demo Dashboard Web Interaktif:** Jalankan `.\scripts\run_dashboard.ps1` → tunjukkan halaman *Ringkasan Bisnis*, *SLA Pengiriman*, *Performa Seller*, dan *Monitor Data Platform* (Table Explorer & hasil 50/50 test).

---

## BAB 6 — KESIMPULAN & DAFTAR RUJUKAN

### 6.1 Kesimpulan
1. Analisa terhadap 9 dataset mentah Olist berhasil mengidentifikasi masalah bisnis utama (keterlambatan pengiriman 8,11% yang menurunkan skor ulasan dari 4,29 menjadi 2,57, rendahnya retensi pelanggan sebesar 3,15%, serta risiko *double-counting* GMV) dan masalah teknis data (duplikasi 1 juta baris geolokasi, *typo* kolom, karakter BOM, serta 612 produk tanpa kategori Inggris).
2. Implementasi Data Platform berbasis **PostgreSQL 18 + Python (`psycopg COPY`) + dbt Core + Streamlit** dengan **Medallion Architecture** berhasil mengubah 1,55 juta baris CSV mentah menjadi Data Warehouse terstruktur (9 tabel Bronze, 8 tabel Silver, 12 tabel Gold) yang tervalidasi otomatis melalui **50/50 uji kualitas data PASS** dan dapat dieksplorasi secara interaktif melalui dashboard web.

### 6.2 Daftar Rujukan
1. Olist & Andre Sionek. (2018). *Brazilian E-Commerce Public Dataset by Olist*. Kaggle. https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
2. Kimball, R., & Ross, M. (2013). *The Data Warehouse Toolkit: The Definitive Guide to Dimensional Modeling* (3rd ed.). Wiley.
3. Reis, J., & Housley, M. (2022). *Fundamentals of Data Engineering: Plan and Build Robust Data Systems*. O'Reilly Media.
4. dbt Labs. *dbt Documentation — Best Practices for Structuring dbt Projects*. https://docs.getdbt.com/best-practices
5. PostgreSQL Global Development Group. *PostgreSQL 18 Documentation — COPY & Schema Design*. https://www.postgresql.org/docs/18/
