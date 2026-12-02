import csv
import time
import psycopg
from psycopg import sql
from src.config import RAW_DATA_DIR, get_pg_config

DATASET_TABLES = {
    "olist_customers_dataset.csv": "customers",
    "olist_geolocation_dataset.csv": "geolocation",
    "olist_order_items_dataset.csv": "order_items",
    "olist_order_payments_dataset.csv": "order_payments",
    "olist_order_reviews_dataset.csv": "order_reviews",
    "olist_orders_dataset.csv": "orders",
    "olist_products_dataset.csv": "products",
    "olist_sellers_dataset.csv": "sellers",
    "product_category_name_translation.csv": "product_category_translation",
}


def read_csv_headers(csv_path) -> list[str]:
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        return [col.strip() for col in next(reader)]


def ingest_all() -> None:
    start_total = time.perf_counter()

    with psycopg.connect(**get_pg_config()) as conn:
        with conn.cursor() as cur:
            for filename, table_name in DATASET_TABLES.items():
                csv_path = RAW_DATA_DIR / filename
                if not csv_path.exists():
                    raise FileNotFoundError(f"File tidak ditemukan: {csv_path}")

                columns = read_csv_headers(csv_path)
                col_defs = sql.SQL(", ").join(
                    sql.SQL("{} TEXT").format(sql.Identifier(c)) for c in columns
                )

                cur.execute(
                    sql.SQL(
                        "CREATE TABLE IF NOT EXISTS bronze.{} ({}, _ingested_at TIMESTAMPTZ DEFAULT NOW())"
                    ).format(sql.Identifier(table_name), col_defs)
                )
                cur.execute(sql.SQL("TRUNCATE TABLE bronze.{}").format(sql.Identifier(table_name)))

                col_list = sql.SQL(", ").join(sql.Identifier(c) for c in columns)
                copy_stmt = sql.SQL(
                    "COPY bronze.{} ({}) FROM STDIN WITH (FORMAT csv, HEADER true, NULL '')"
                ).format(sql.Identifier(table_name), col_list)

                t0 = time.perf_counter()
                with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
                    with cur.copy(copy_stmt) as copy:
                        while chunk := f.read(65536):
                            copy.write(chunk)

                cur.execute(sql.SQL("SELECT COUNT(*) FROM bronze.{}").format(sql.Identifier(table_name)))
                row_count = cur.fetchone()[0]
                elapsed = time.perf_counter() - t0
                print(f"bronze.{table_name:<30} | {row_count:>10,} baris | {elapsed:.2f}s")

        conn.commit()

    print(f"Ingestion selesai dalam {time.perf_counter() - start_total:.2f}s.")


if __name__ == "__main__":
    ingest_all()
