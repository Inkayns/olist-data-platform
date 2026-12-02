# Olist E-Commerce Data Platform (Medallion Architecture)

Data platform berbasis **PostgreSQL 18 + Python (`uv`) + dbt-postgres** menggunakan arsitektur **Medallion (Bronze → Silver → Gold)** dengan dataset publik Olist Brazilian E-Commerce (Kaggle).

- **Live Dashboard:** https://olist-data-platform.streamlit.app/
- **Google Colab (Demo Interaktif Pipeline & SQL):** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Inkayns/olist-data-platform/blob/main/notebooks/olist_data_platform_demo.ipynb)

## Arsitektur Data

1. **Bronze (`bronze.*`)**: 9 tabel mentah hasil ingestion 1:1 dari file CSV (`data/raw/`) menggunakan PostgreSQL `COPY`.
2. **Silver (`silver.*`)**: 8 tabel hasil pembersihan (konversi tipe data, perbaikan BOM & typo kolom, deduplikasi 1 juta baris geolokasi menjadi 19.015 zip code, deduplikasi ulasan, terjemahan kategori ke bahasa Inggris).
3. **Gold (`gold.*`)**:
   - **Dimension**: `dim_customers`, `dim_products`, `dim_sellers`, `dim_geolocation`, `dim_date`
   - **Fact**: `fct_orders`, `fct_order_items`, `fct_payments`, `fct_reviews`
   - **Data Mart**: `mart_sales_monthly`, `mart_delivery_sla`, `mart_seller_performance`

## Menjalankan di Laptop Baru (Clone / Share Project)

```powershell
# 1. Install dependensi Python & dbt
uv sync

# 2. Salin konfigurasi .env (sesuaikan password PostgreSQL)
Copy-Item .env.example .env

# 3. Nyalakan PostgreSQL (via Docker Compose ATAU PostgreSQL lokal)
docker compose up -d

# 4. Unduh 9 file CSV Olist otomatis dari Kaggle
uv run python -m src.download_data

# 5. Bangun seluruh Data Warehouse (Bronze -> Silver -> Gold + 50 tests)
uv run python -m src.run_pipeline

# 6. Verifikasi otomatis integritas platform (6 checks PASS)
uv run python -m src.verify_platform

# 7. Buka Dashboard Interaktif
uv run streamlit run app.py
```

## Menjalankan Server Database (PostgreSQL 18 Port 5433)

```powershell
# Nyalakan PostgreSQL 18 proyek
.\scripts\start_postgres.ps1

# Matikan PostgreSQL 18 proyek
.\scripts\stop_postgres.ps1
```

## Menjalankan Seluruh Pipeline

```powershell
uv run python -m src.run_pipeline
```

## Melihat Isi Database Tanpa Menulis SQL

1. **Via Terminal (Python):**
   ```powershell
   uv run python -m src.inspect_db
   uv run python -m src.inspect_db gold.mart_sales_monthly 10
   ```
2. **Via pgAdmin 4 (GUI):**
   - Klik kanan `Servers` → `Register` → `Server...`
   - **General → Name**: `Olist PostgreSQL 18`
   - **Connection**:
     - Host: `localhost`
     - Port: `5433`
     - Maintenance database: `postgres`
     - Username: `postgres`
     - Password: lihat `.env` (`olist123`)
   - Buka `Databases → olist_dw → Schemas → bronze / silver / gold → Tables`.
3. **Via Web Lineage & Katalog (`dbt docs`):**
   ```powershell
   uv run dbt docs serve --project-dir dbt_olist --profiles-dir dbt_olist
   ```
