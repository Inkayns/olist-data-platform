# LAPORAN TUGAS KELOMPOK
## Perancangan dan Implementasi Data Platform E-Commerce Berbasis Arsitektur Medallion pada Studi Kasus Olist Brazilian E-Commerce

| Informasi | Keterangan |
|---|---|
| **Mata Kuliah** | Data Engineering *(sesuaikan nama mata kuliah)* |
| **Anggota 1** | `[Nama Anggota 1]` `[NIM Anggota 1]` |
| **Anggota 2** | `[Nama Anggota 2]` `[NIM Anggota 2]` |
| **Studi Kasus** | Olist Brazilian E-Commerce Public Dataset |
| **Rujukan Dataset** | Kaggle Brazilian E-Commerce Public Dataset by Olist (`https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce`) |
| **Repositori Kode** | GitHub (`https://github.com/Inkayns/olist-data-platform`) |
| **Dashboard Publik** | Streamlit Cloud (`https://olist-data-platform.streamlit.app/`) |
| **Notebook Interaktif** | Google Colab (`https://colab.research.google.com/github/Inkayns/olist-data-platform/blob/main/notebooks/olist_data_platform_demo.ipynb`) |

## BAB 1 PENDAHULUAN DAN STUDI KASUS

### 1.1 Latar Belakang Studi Kasus

Olist merupakan *platform* *department store* terbesar pada ekosistem *marketplace* di Brasil yang menghubungkan usaha kecil dan menengah (*sellers*) ke berbagai saluran penjualan daring melalui satu kontrak terintegrasi. Ketika pelanggan membeli produk dari toko Olist, penjual menerima notifikasi untuk memenuhi pesanan, kemudian mitra logistik mengirimkan pesanan hingga diterima pelanggan dan pelanggan mengisi survei ulasan kepuasan.

*Dataset* publik Olist di Kaggle berisi catatan riil sekitar 100.000 transaksi *e-commerce* selama periode 4 September 2016 hingga 17 Oktober 2018, mencakup status pesanan, harga, ongkos kirim, metode pembayaran, ulasan pelanggan, atribut produk, data penjual, hingga koordinat geolokasi Brasil. Seluruh data masih terpecah ke dalam 9 *file* CSV terpisah dengan total ukuran 120,2 MB (1.550.922 baris), sehingga belum siap digunakan untuk pelaporan manajemen maupun analitik lintas dimensi secara konsisten.

### 1.2 Profil Sumber Data Mentah

| No | Nama File CSV | Ukuran | Jumlah Baris | Kolom | Peran Entitas |
|---:|---|---:|---:|---:|---|
| 1 | `olist_orders_dataset.csv` | 16,84 MB | 99.441 | 8 | Transaksi utama dan siklus pengiriman |
| 2 | `olist_order_items_dataset.csv` | 14,72 MB | 112.650 | 7 | Rincian item, harga, ongkir, dan penjual |
| 3 | `olist_order_payments_dataset.csv` | 5,51 MB | 103.886 | 5 | Rincian pembayaran dan cicilan per order |
| 4 | `olist_order_reviews_dataset.csv` | 13,78 MB | 99.224 | 7 | Skor ulasan dan komentar pelanggan |
| 5 | `olist_customers_dataset.csv` | 8,62 MB | 99.441 | 5 | Identitas pelanggan dan lokasi |
| 6 | `olist_products_dataset.csv` | 2,27 MB | 32.951 | 9 | Katalog, kategori Portugis, berat dan dimensi |
| 7 | `olist_sellers_dataset.csv` | 0,17 MB | 3.095 | 4 | Data penjual dan lokasi |
| 8 | `olist_geolocation_dataset.csv` | 58,44 MB | 1.000.163 | 5 | Koordinat lintang dan bujur berdasarkan kode pos |
| 9 | `product_category_name_translation.csv` | <0,01 MB | 71 | 2 | Pemetaan kategori Portugis ke Bahasa Inggris |
| | **Total** | **120,20 MB** | **1.550.922** | — | **9 tabel sumber mentah** |

## BAB 2 ANALISA PERMASALAHAN DAN KEBUTUHAN

### 2.1 Identifikasi Permasalahan

Berdasarkan hasil *data profiling* langsung terhadap 9 *file* CSV mentah Olist, ditemukan dua kelompok permasalahan utama, yaitu permasalahan dari sisi bisnis dan permasalahan dari sisi teknis data.

#### 2.1.1 Permasalahan Bisnis

1. **Tingginya keterlambatan pengiriman yang menurunkan kepuasan pelanggan:** Dari 96.470 pesanan terkirim yang memiliki tanggal estimasi lengkap, sebanyak 7.826 pesanan (8,11%) diterima melewati estimasi pengiriman. Keterlambatan ini berdampak signifikan pada reputasi *platform*, di mana rata-rata skor ulasan pesanan tepat waktu mencapai 4,29 dari 5,00, sedangkan pesanan terlambat turun menjadi 2,57 dari 5,00 (penurunan 1,72 poin).
2. **Retensi pelanggan sangat rendah dan sulit dilacak pada data mentah:** Sistem transaksi Olist menghasilkan `customer_id` baru untuk setiap pesanan (99.441 nilai unik), padahal identitas pelanggan sebenarnya berada pada kolom `customer_unique_id` (96.096 nilai unik). Tanpa pemodelan yang benar, tim bisnis akan keliru menghitung jumlah pelanggan maupun *repeat order* (yang faktanya hanya 3,15% dari pelanggan aktif).
3. **Risiko salah hitung pendapatan (*double counting* GMV):** Satu pesanan (`order_id`) dapat memiliki banyak item (`order_items`, 112.650 baris) sekaligus banyak metode pembayaran (`order_payments`, 103.886 baris, misalnya gabungan *voucher* dan kartu kredit). Menggabungkan ketiga *file* mentah secara langsung di *spreadsheet* menyebabkan perkalian baris (*fan-out*) dan penggelembungan nilai GMV.
4. **Ketidakseragaman performa logistik antar wilayah dan penjual:** Sebaran pelanggan mencakup 27 negara bagian Brasil dengan perbedaan waktu kirim ekstrem, misalnya Sao Paulo (SP) rata-rata 8,76 hari dengan keterlambatan 5,89%, sedangkan Rio de Janeiro (RJ) 15,31 hari dengan keterlambatan 13,47% dan Maranhao (MA) 21,57 hari dengan keterlambatan 19,67%. Manajemen memerlukan pemantauan *service level agreement* (SLA) per wilayah dan per penjual secara terpusat.

#### 2.1.2 Permasalahan Data Teknis

1. **Data silo tanpa skema relasional:** Sembilan *file* CSV terpisah tanpa *primary key*, *foreign key*, maupun validasi tipe data.
2. **Duplikasi masif pada data geolokasi:** *File* `olist_geolocation_dataset.csv` memiliki 1.000.163 baris untuk hanya 19.015 kode pos unik (rata-rata lebih dari 52 koordinat per kode pos). Melakukan *join* langsung terhadap tabel pelanggan atau penjual akan meledakkan volume data puluhan kali lipat.
3. **Anomali *encoding* dan penamaan skema:** *File* `product_category_name_translation.csv` mengandung karakter UTF-8 *byte order mark* (BOM) pada *header* kolom pertama, sedangkan *file* `olist_products_dataset.csv` memiliki *typo* permanen pada nama kolom (`product_name_lenght` dan `product_description_lenght`).
4. **Data kosong (*missing values*) dan kategori tidak terpetakan:** Sebanyak 610 produk tidak memiliki `product_category_name`, panjang nama atau deskripsi, maupun jumlah foto; 2 produk tidak memiliki dimensi atau berat; 2 kategori produk (`pc_gamer` dan `portateis_cozinha_e_preparadores_de_alimentos`) tidak tersedia di tabel terjemahan Bahasa Inggris; serta 3 baris transaksi pembayaran memiliki `payment_type` bernilai `'not_defined'`.
5. **Duplikasi *identifier* ulasan:** *File* `olist_order_reviews_dataset.csv` memiliki 99.224 baris, tetapi `review_id` unik hanya 98.410 karena satu ulasan dapat merujuk pada lebih dari satu `order_id`, sehingga membutuhkan *composite key* `(review_id, order_id)`.

### 2.2 Analisa Kebutuhan

#### 2.2.1 Kebutuhan Fungsional

| Kode | Kebutuhan Fungsional | Target Solusi pada Platform |
|---|---|---|
| **KF-01** | *Automated batch ingestion* | Memuat 9 *file* CSV ke lapisan penyimpanan mentah (`bronze`) secara otomatis, cepat, dan *idempotent* tanpa duplikasi saat dijalankan ulang. |
| **KF-02** | *Data cleaning and standardization* | Membersihkan BOM, memperbaiki *typo* kolom, mengonversi tipe data numerik dan *timestamp*, menangani nilai *null*, menerjemahkan seluruh kategori produk ke Bahasa Inggris, dan mendeduplikasi 1 juta baris geolokasi menjadi 19.015 kode pos unik di lapisan `silver`. |
| **KF-03** | *Dimensional data modeling* | Membangun *data warehouse* berbentuk *star schema* (tabel *fact* dan *dimension*) di lapisan `gold` agar agregasi GMV, item, pembayaran, dan ulasan bebas dari *double counting*. |
| **KF-04** | *Automated data quality testing* | Menjalankan pengujian otomatis keunikan *primary key*, integritas *foreign key*, *not null*, dan domain nilai (*accepted values*) pada setiap eksekusi *pipeline*. |
| **KF-05** | *Business data mart and serving* | Menyediakan tabel agregat siap konsumsi (`mart_sales_monthly`, `mart_delivery_sla`, `mart_seller_performance`), katalog *data lineage*, *notebook* Google Colab interaktif, serta *dashboard* visualisasi web. |

#### 2.2.2 Kebutuhan Nonfungsional

1. **Arsitektur berlapis (*medallion architecture*):** Pemisahan tegas antara data mentah (`bronze`), data bersih (`silver`), dan data analitik siap pakai (`gold`) agar proses audit dan perbaikan mudah ditelusuri.
2. **Idempotensi dan *reproducibility*:** *Pipeline* dapat dijalankan berulang kali dengan hasil identik, didukung *virtual environment* terisolasi (`uv`) serta konfigurasi kontainer opsional (`docker-compose.yml`).
3. **Performa pemrosesan tinggi:** Proses *ingestion* 1,55 juta baris harus selesai dalam hitungan detik menggunakan mekanisme *bulk load* `PostgreSQL COPY` maupun `DuckDB read_csv_auto`.
4. **Keterbacaan dan aksesibilitas:** Seluruh model terdokumentasi otomatis melalui grafik *data lineage* (`dbt docs`) serta dapat diakses secara visual melalui GUI (pgAdmin 4 dan *dashboard* Streamlit) maupun dijalankan langsung di *browser* melalui Google Colab.

## BAB 3 IMPLEMENTASI ARSITEKTUR DATA PLATFORM

### 3.1 Arsitektur Data Platform Medallion ELT

*Platform* dibangun menggunakan pola *extract, load, and transform* (ELT) dengan *medallion architecture* di atas PostgreSQL 18 sebagai *data warehouse* utama dan direplikasi secara portabel ke Google Colab menggunakan *in-memory* DuckDB SQL.

Pemilihan pendekatan **ELT** (dan bukan **ETL** tradisional) didasarkan pada kebutuhan auditabilitas dan fleksibilitas *pipeline*. Pada pola ETL klasik, data harus dibersihkan terlebih dahulu di luar *database* sebelum dimuat ke *data warehouse*, sehingga apabila muncul anomali format baru atau perubahan aturan bisnis, proses ekstraksi dari sumber asli harus diulang dari awal. Sebaliknya, pada pola ELT, seluruh 9 *file* CSV mentah langsung dimuat apa adanya ke lapisan `bronze` menggunakan `COPY` dalam waktu kurang dari 4,58 detik, lalu seluruh transformasi dijalankan di dalam *database* oleh `dbt Core`. Dengan cara ini, salinan data mentah tetap terjaga sebagai sumber kebenaran (*single source of truth*), proses *load* terhindar dari kegagalan tipe data, dan aturan pembersihan pada lapisan `silver` maupun `gold` dapat diperbarui sewaktu-waktu tanpa perlu mengulang ekstraksi data mentah.

```diagram:arch```

### 3.2 Pemilihan Stack Teknologi Data Engineering

| Komponen Platform | Teknologi yang Dipilih | Alasan Teknis |
|---|---|---|
| *Data warehouse* dan penyimpanan | **PostgreSQL 18.6** (*schema* `bronze`, `silver`, `gold`) | RDBMS *open-source* standar industri dengan dukungan kuat terhadap *window functions*, CTE, `COPY` berkecepatan tinggi, dan integrasi penuh dengan `dbt` serta pgAdmin 4. |
| *Ingestion* dan *pipeline runner* | **Python 3.11 (`uv`, `psycopg 3`)** | Memungkinkan *streaming* `COPY FROM STDIN` langsung dari CSV berkarakter BOM ke PostgreSQL secara cepat dan *idempotent*. |
| *Transformation, modeling, and testing* | **dbt Core 1.12 (`dbt-postgres`)** | Standar industri *analytics engineering* untuk transformasi SQL modular, manajemen dependensi DAG, pengujian kualitas data otomatis (`dbt test`), dan dokumentasi *lineage* (`dbt docs`). |
| *Serving* dan visualisasi | **Streamlit 1.67 dan Altair** | Menghubungkan langsung lapisan `gold` dan *metadata warehouse* ke antarmuka web interaktif tanpa perlu memelihara *server* BI berat. |
| *Interactive notebook* | **Google Colab dan DuckDB** | Memungkinkan penguji dan dosen menjalankan seluruh alur Bronze, Silver, Gold, uji kualitas, dan grafik langsung di *browser* tanpa instalasi lokal. |
| Portabilitas lingkungan | **Docker Compose (`docker-compose.yml`)** | Memudahkan anggota tim atau penguji mereplikasi *instance* PostgreSQL dengan satu perintah di mesin berbeda. |

### 3.3 Implementasi Penyimpanan pada Database PostgreSQL 18

Database `olist_dw` diinisialisasi otomatis oleh `src/init_db.py` dengan tiga *schema* terpisah sesuai tanggung jawab *medallion*:

| Layer (*Schema*) | Jumlah Tabel | Total Baris | Fungsi Penyimpanan |
|---|---:|---:|---|
| `bronze` | 9 tabel | 1.550.922 | Menyimpan salinan mentah 1:1 dari CSV bertipe `TEXT` ditambah kolom audit `_ingested_at`. Menjamin proses *load* tidak pernah gagal akibat anomali tipe data sumber. |
| `silver` | 8 tabel | 569.898 | Menyimpan data bersih hasil normalisasi tipe data, perbaikan skema, penerjemahan kategori, dan deduplikasi. |
| `gold` | 12 tabel | 571.097 | Menyimpan model *star schema* (5 *dimension* dan 4 *fact*) serta 3 *data mart* teragregasi yang siap langsung dibaca *dashboard* maupun *query* bisnis. |

### 3.4 Implementasi Star Schema dan Business Data Mart

```diagram:erd```

Selain 5 tabel *dimension* (`dim_customers`, `dim_products`, `dim_sellers`, `dim_geolocation`, `dim_date`) dan 4 tabel *fact* (`fct_orders`, `fct_order_items`, `fct_payments`, `fct_reviews`), dibangun 3 *business data mart* siap pakai, yaitu `gold.mart_sales_monthly` (24 baris), `gold.mart_delivery_sla` (27 baris), dan `gold.mart_seller_performance` (3.053 baris). Pada pengujian kualitas otomatis via `dbt test`, seluruh 50 aturan uji (`unique`, `not_null`, `relationships`, dan `accepted_values`) berhasil lulus 100% (`PASS=50 WARN=0 ERROR=0`).

Dalam pemodelan *star schema* tersebut, terdapat perbedaan konseptual yang tegas antara **produk** dan **item**. **Produk** (`dim_products`) merepresentasikan entitas master katalog barang unik berdasarkan `product_id` beserta atribut fisiknya seperti kategori, berat, dan dimensi. Sebaliknya, **item** (`fct_order_items`) merepresentasikan **jumlah item** atau baris unit barang yang dibeli pada setiap transaksi pesanan (`order_item_id`). Sebagai contoh, satu produk yang sama dapat tercatat sebagai beberapa *item* apabila dibeli berulang kali, atau satu pesanan dapat terdiri atas beberapa *jumlah item* sekaligus. Pemisahan kedua konsep ini menjaga agar perhitungan volume *jumlah item* terjual, harga barang, dan ongkos kirim tetap presisi tanpa mencampuradukkan rincian transaksi dengan data master katalog produk.

## BAB 4 EKSEKUSI PIPELINE DAN VISUALISASI PADA GOOGLE COLAB

Untuk memudahkan akses, pengujian ulang, dan transparansi kode tanpa instalasi *server* PostgreSQL di laptop penguji, seluruh alur *data engineering* dipaketkan ke dalam *notebook* interaktif Google Colab (`notebooks/olist_data_platform_demo.ipynb`). Berikut adalah rincian kode, hasil eksekusi (*output*), serta visualisasi grafik yang dijalankan langsung pada Google Colab.

### 4.1 Tahap 1 Setup dan Pengunduhan Dataset Kaggle

Pada tahap pertama, *notebook* menyiapkan pustaka `duckdb`, `pandas`, dan `matplotlib`, lalu mengunduh 9 *file* CSV Olist langsung dari *endpoint* Kaggle secara otomatis tanpa memerlukan kunci API.

```colab_code:1```

```colab_output:1```

### 4.2 Tahap 2 Profiling Data Mentah Sebelum Pengolahan

Sebelum transformasi dilakukan, kode membaca sampel *file* mentah untuk membuktikan keberadaan 5 permasalahan teknis awal pada *dataset* Olist.

```colab_code:2```

```colab_output:2```

### 4.3 Tahap 3 Penyimpanan Awal Layer Bronze

Seluruh 9 *file* CSV mentah dimuat ke dalam skema `bronze.*` pada mesin *data warehouse* DuckDB (`olist_dw.duckdb`) dengan tipe teks dan stempel waktu `_ingested_at`.

```colab_code:3```

```colab_output:3```

### 4.4 Tahap 4 Transformasi Data Layer Silver

Transformasi pembersihan dipecah menjadi tiga sel SQL agar mudah ditelusuri: (4.4.1) konversi waktu dan kalkulasi keterlambatan pesanan serta item, (4.4.2) perbaikan *typo* nama kolom produk, pemetaan terjemahan kategori Bahasa Inggris, dan pembayaran, serta (4.4.3) deduplikasi ulasan menggunakan `ROW_NUMBER()` dan deduplikasi 1.000.163 baris geolokasi menjadi 19.015 kode pos unik.

```colab_code:4```

```colab_output:4```

```colab_code:5```

```colab_output:5```

```colab_code:6```

```colab_output:6```

### 4.5 Tahap 5 Pembangunan Data Layer Gold Star Schema dan Data Mart

Pada tahap ini dibentuk lengkap 12 tabel *gold* yang terdiri dari 5 tabel *dimension*, 4 tabel *fact*, dan 3 *business data mart* (`mart_sales_monthly`, `mart_delivery_sla`, dan `mart_seller_performance`).

```colab_code:7```

```colab_output:7```

```colab_code:8```

```colab_output:8```

```colab_code:9```

```colab_output:9```

### 4.6 Tahap 6 Pemrosesan dan Validasi Kualitas Data

Seluruh tabel *gold* dan *silver* diuji secara otomatis untuk memastikan nol pelanggaran pada keunikan *primary key*, integritas *foreign key*, nilai skor ulasan, dan kelengkapan kategori produk.

```colab_code:10```

```colab_output:10```

### 4.7 Tahap 7 Visualisasi Hasil Analisa pada Google Colab

Sebagai keluaran akhir *notebook*, kode menghasilkan grafik gabungan 3 panel yang menampilkan tren GMV bulanan, 10 negara bagian dengan persentase keterlambatan tertinggi, serta perbandingan skor ulasan antara pengiriman tepat waktu dan terlambat.

```colab_code:11```

```diagram:colab```

## BAB 5 HASIL ANALISA EMPIRIS DAN PEMBAHASAN

### 5.1 Ringkasan Kinerja Transaksi

Hasil *query* langsung terhadap lapisan `gold.*` pada PostgreSQL 18 menunjukkan bahwa selama periode pengamatan terdapat 98.207 pesanan valid (tidak termasuk pesanan dibatalkan atau tidak tersedia) dengan total *gross merchandise value* (GMV) sebesar BRL 15.735.527,03 dan rata-rata nilai pesanan (*average order value*) BRL 160,23. Jumlah pelanggan unik tercatat sebanyak 94.990 orang, namun pelanggan yang melakukan pembelian ulang (*repeat customer*) hanya 2.989 orang atau 3,15%, yang mengonfirmasi bahwa akuisisi pelanggan baru tinggi tetapi retensi masih rendah. Puncak penjualan bulanan terjadi pada November 2017 bertepatan dengan momen *Black Friday* dengan 7.423 pesanan dan total GMV BRL 1.172.191,68.

### 5.2 Dampak Keterlambatan Pengiriman terhadap Skor Ulasan

| Status Pengiriman | Jumlah Order | Rata Rata Lama Kirim | Rata Rata Skor Review |
|---|---:|---:|---:|
| Tepat Waktu (`is_late_delivery = False`) | 88.644 (91,89%) | 10,88 hari | **4,29 / 5,00** |
| Terlambat (`is_late_delivery = True`) | 7.826 (8,11%) | 31,52 hari | **2,57 / 5,00** |

Temuan tersebut membuktikan korelasi kuat antara performa logistik dan kepuasan pelanggan. Puncak permasalahan logistik terjadi pada Maret 2018 ketika tingkat keterlambatan melonjak ke 21,36% dan menurunkan rata-rata skor ulasan bulanan menjadi 3,76.

### 5.3 Wilayah dengan Tingkat Keterlambatan Tertinggi

| Negara Bagian | Order Terkirim | Order Terlambat | Late Rate (%) | Rata Rata Kirim (Hari) | Avg Review Score |
|---|---:|---:|---:|---:|---:|
| MA (Maranhao) | 717 | 141 | **19,67%** | 21,57 | 3,83 |
| CE (Ceara) | 1.279 | 196 | **15,32%** | 21,27 | 3,94 |
| BA (Bahia) | 3.256 | 457 | **14,04%** | 19,34 | 3,93 |
| RJ (Rio de Janeiro) | 12.350 | 1.664 | **13,47%** | 15,31 | 3,97 |
| PA (Para) | 946 | 117 | **12,37%** | 23,77 | 3,91 |
| *Pembanding: SP (Sao Paulo)* | *40.501* | *2.387* | *5,89%* | *8,76* | *4,25* |

Rio de Janeiro (RJ) menjadi prioritas perbaikan logistik paling mendesak karena merupakan pasar terbesar kedua (12.350 pesanan) namun memiliki 1.664 kasus keterlambatan (13,47%).

### 5.4 Kategori Produk dan Metode Pembayaran Dominan

Lima kategori produk dengan pendapatan tertinggi (dalam Bahasa Inggris hasil pemetaan lapisan `silver`) adalah `health_beauty` (BRL 1.255.695,13), `watches_gifts` (BRL 1.198.185,21), `bed_bath_table` (BRL 1.035.964,06), `sports_leisure` (BRL 979.740,92), dan `computers_accessories` (BRL 904.322,02). Dari sisi pembayaran, kartu kredit mendominasi 78,34% total nilai transaksi (BRL 12,54 juta), diikuti `boleto` 17,92% (BRL 2,87 juta), `voucher` 2,37%, dan `debit_card` 1,36%.

## BAB 6 PEMBAGIAN KERJA KELOMPOK DAN PANDUAN DEMO

### 6.1 Pembagian Peran Kelompok

| Anggota | Fokus Tanggung Jawab | Artefak Utama |
|---|---|---|
| **Anggota 1 (*Data Engineer*)** | *Profiling* data mentah, perancangan penyimpanan PostgreSQL 18, pembangunan *ingestion* `bronze`, transformasi `silver`, pemodelan *star schema* `gold` di `dbt`, serta *automated quality tests* (50/50 PASS). | `src/init_db.py`, `src/ingest_bronze.py`, `dbt_olist/models/silver/*`, `dbt_olist/models/gold/dim_* & fct_*`, `docker-compose.yml` |
| **Anggota 2 (*Analytics Engineer*)** | Analisa permasalahan bisnis dan kebutuhan KPI, pembangunan 3 *business data mart* (`gold.mart_*`), orkestrasi *runner*, *dashboard* interaktif Streamlit, *notebook* Google Colab, serta kompilasi laporan. | `dbt_olist/models/gold/mart_*`, `src/run_pipeline.py`, `src/db_queries.py`, `app.py`, `notebooks/olist_data_platform_demo.ipynb`, Laporan Akhir |

### 6.2 Skenario Demo Langsung

1. **Eksekusi *pipeline* lokal (`uv run python -m src.run_pipeline`):** Memperlihatkan *ingestion* 1,55 juta baris (4,58 detik), pembangunan 20 model `dbt`, dan 50/50 *automated test* PASS.
2. **Diagram *data lineage* (`scripts/open_dbt_docs.ps1`):** Menunjukkan alur dependensi grafis dari `bronze` ke `silver` hingga `gold`.
3. **Dashboard Web Interaktif (`https://olist-data-platform.streamlit.app/`):** Menampilkan ringkasan KPI, SLA pengiriman, performa penjual, serta *Monitor Data Platform* (*Table Explorer* tanpa menulis SQL).
4. **Eksekusi Terbuka via Google Colab:** Membuka *notebook* Colab dan menjalankan *Run all* untuk membuktikan seluruh proses pengolahan hingga visualisasi berjalan konsisten.

## BAB 7 KESIMPULAN DAN DAFTAR RUJUKAN

### 7.1 Kesimpulan

1. Analisa terhadap 9 *dataset* mentah Olist berhasil mengidentifikasi masalah bisnis utama (keterlambatan pengiriman 8,11% yang menurunkan skor ulasan dari 4,29 menjadi 2,57, rendahnya retensi pelanggan sebesar 3,15%, serta risiko *double counting* GMV) dan masalah teknis data (duplikasi 1 juta baris geolokasi, *typo* kolom, karakter BOM, serta 612 produk tanpa kategori Inggris).
2. Implementasi *data platform* berbasis PostgreSQL 18, Python (`psycopg COPY`), `dbt Core`, Streamlit, dan *notebook* Google Colab (DuckDB) dengan *medallion architecture* berhasil mengubah 1,55 juta baris CSV mentah menjadi *data warehouse* terstruktur (9 tabel `bronze`, 8 tabel `silver`, 12 tabel `gold`) yang tervalidasi otomatis dan siap dieksplorasi secara interaktif.

### 7.2 Daftar Rujukan

1. Olist dan Andre Sionek. (2018). *Brazilian E-Commerce Public Dataset by Olist*. Kaggle. `https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce`
2. Kimball, R., dan Ross, M. (2013). *The Data Warehouse Toolkit: The Definitive Guide to Dimensional Modeling* (edisi ke-3). Wiley.
3. Reis, J., dan Housley, M. (2022). *Fundamentals of Data Engineering: Plan and Build Robust Data Systems*. O'Reilly Media.
4. dbt Labs. *dbt Documentation: Best Practices for Structuring dbt Projects*. `https://docs.getdbt.com/best-practices`
5. PostgreSQL Global Development Group. *PostgreSQL 18 Documentation: COPY and Schema Design*. `https://www.postgresql.org/docs/18/`
