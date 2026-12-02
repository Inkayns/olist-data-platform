import json
import sqlite3
from pathlib import Path
from src.config import BASE_DIR
from src.db_queries import (
    get_cleaning_comparison,
    get_warehouse_inventory,
    load_dbt_test_summary,
    preview_layer_table,
    run_query,
)

SNAPSHOT_PATH = BASE_DIR / "data" / "cloud_snapshot.sqlite"


def export_snapshot() -> None:
    SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    if SNAPSHOT_PATH.exists():
        SNAPSHOT_PATH.unlink()

    with sqlite3.connect(SNAPSHOT_PATH) as conn:
        # 1. Pre-aggregated sales cube for dynamic year & state filtering
        sales_cube = run_query(
            """
            SELECT
                d.year,
                d.year_month,
                c.customer_state,
                COUNT(DISTINCT f.order_id) AS total_orders,
                COUNT(DISTINCT c.customer_unique_id) AS unique_customers,
                COUNT(DISTINCT CASE WHEN c.is_repeat_customer THEN c.customer_unique_id END) AS repeat_customers,
                COALESCE(SUM(f.order_gmv), 0) AS total_gmv,
                COALESCE(SUM(f.avg_review_score), 0) AS sum_review_score,
                COUNT(f.avg_review_score) AS review_count,
                COUNT(*) FILTER (WHERE f.order_status = 'delivered') AS delivered_orders,
                COUNT(*) FILTER (WHERE f.is_late_delivery IS TRUE) AS late_orders
            FROM gold.fct_orders f
            JOIN gold.dim_date d ON f.purchase_date_key = d.date_key
            JOIN gold.dim_customers c ON f.customer_id = c.customer_id
            WHERE f.order_status NOT IN ('canceled', 'unavailable')
            GROUP BY d.year, d.year_month, c.customer_state
            """
        )
        sales_cube.to_sql("snap_sales_cube", conn, index=False)

        # 2. Category revenue cube
        cat_cube = run_query(
            """
            SELECT
                d.year,
                c.customer_state,
                p.category_name_en,
                COUNT(DISTINCT fi.order_id) AS total_orders,
                SUM(fi.price) AS total_revenue
            FROM gold.fct_order_items fi
            JOIN gold.dim_products p ON fi.product_id = p.product_id
            JOIN gold.dim_date d ON fi.purchase_date_key = d.date_key
            JOIN gold.dim_customers c ON fi.customer_id = c.customer_id
            WHERE fi.order_status NOT IN ('canceled', 'unavailable')
            GROUP BY d.year, c.customer_state, p.category_name_en
            """
        )
        cat_cube.to_sql("snap_category_cube", conn, index=False)

        # 3. Payment distribution cube
        pay_cube = run_query(
            """
            SELECT
                d.year,
                c.customer_state,
                p.payment_type,
                COUNT(*) AS tx_count,
                SUM(p.payment_value) AS total_value
            FROM gold.fct_payments p
            JOIN gold.dim_date d ON p.purchase_date_key = d.date_key
            JOIN gold.dim_customers c ON p.customer_id = c.customer_id
            GROUP BY d.year, c.customer_state, p.payment_type
            """
        )
        pay_cube.to_sql("snap_payment_cube", conn, index=False)

        # 4. Full Gold Data Marts
        run_query("SELECT * FROM gold.mart_delivery_sla").to_sql("mart_delivery_sla", conn, index=False)
        run_query("SELECT * FROM gold.mart_seller_performance").to_sql("mart_seller_performance", conn, index=False)

        # 5. Warehouse metadata & cleaning proofs
        inv_df = get_warehouse_inventory()
        inv_df.to_sql("meta_inventory", conn, index=False)
        get_cleaning_comparison().to_sql("meta_cleaning", conn, index=False)

        # 6. dbt test results snapshot
        test_summary = load_dbt_test_summary()
        if test_summary:
            test_summary["details"].to_sql("meta_dbt_tests", conn, index=False)
            conn.execute(
                "CREATE TABLE meta_dbt_info (total INTEGER, passed INTEGER, failed INTEGER, generated_at TEXT)"
            )
            conn.execute(
                "INSERT INTO meta_dbt_info VALUES (?, ?, ?, ?)",
                (
                    test_summary["total"],
                    test_summary["passed"],
                    test_summary["failed"],
                    test_summary["generated_at"],
                ),
            )

        # 7. Table previews (first 100 rows of every bronze/silver/gold table for Table Explorer)
        for _, row in inv_df.iterrows():
            layer = row["layer"]
            tname = row["table_name"]
            prev_df = preview_layer_table(layer, tname, limit=100)
            for col in prev_df.columns:
                if str(prev_df[col].dtype).startswith("datetime") or prev_df[col].dtype == "object":
                    prev_df[col] = prev_df[col].astype(str).replace({"None": None, "NaT": None})
            prev_df.to_sql(f"preview__{layer}__{tname}", conn, index=False)

        conn.commit()

    size_mb = SNAPSHOT_PATH.stat().st_size / (1024 * 1024)
    print(f"Cloud snapshot berhasil dibuat: {SNAPSHOT_PATH} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    export_snapshot()
