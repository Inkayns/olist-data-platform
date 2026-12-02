import json
import sqlite3
from decimal import Decimal
from functools import lru_cache
import pandas as pd
import psycopg
from psycopg import sql
from src.config import BASE_DIR, SNAPSHOT_PATH, get_pg_config


def is_postgres_available() -> bool:
    try:
        cfg = get_pg_config()
        cfg["connect_timeout"] = 1
        with psycopg.connect(**cfg) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        return True
    except Exception:
        return False


@lru_cache(maxsize=1)
def get_active_backend() -> str:
    if is_postgres_available():
        return "postgres"
    if SNAPSHOT_PATH.exists():
        return "snapshot"
    raise RuntimeError(
        "PostgreSQL tidak terjangkau dan file data/cloud_snapshot.sqlite tidak ditemukan."
    )


def run_query(query: str, params: tuple | None = None) -> pd.DataFrame:
    with psycopg.connect(**get_pg_config()) as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            cols = [desc[0] for desc in cur.description]
            rows = cur.fetchall()

    df = pd.DataFrame(rows, columns=cols)
    for col in df.columns:
        if df[col].dtype == "object" and not df[col].empty:
            first_valid = df[col].dropna()
            if not first_valid.empty and isinstance(first_valid.iloc[0], Decimal):
                df[col] = df[col].astype(float)
    return df


def _run_sqlite(query: str, params: tuple | list = ()) -> pd.DataFrame:
    with sqlite3.connect(SNAPSHOT_PATH) as conn:
        return pd.read_sql_query(query, conn, params=params)


def _placeholders(n: int) -> str:
    return ",".join(["?"] * n)


def get_filter_options() -> tuple[list[int], list[str]]:
    if get_active_backend() == "postgres":
        years_df = run_query(
            """
            SELECT DISTINCT d.year
            FROM gold.fct_orders f
            JOIN gold.dim_date d ON f.purchase_date_key = d.date_key
            ORDER BY d.year
            """
        )
        states_df = run_query(
            """
            SELECT DISTINCT customer_state
            FROM gold.dim_customers
            ORDER BY customer_state
            """
        )
    else:
        years_df = _run_sqlite("SELECT DISTINCT year FROM snap_sales_cube ORDER BY year")
        states_df = _run_sqlite(
            "SELECT DISTINCT customer_state FROM snap_sales_cube ORDER BY customer_state"
        )
    return years_df["year"].astype(int).tolist(), states_df["customer_state"].tolist()


def get_sales_kpis(years: list[int], states: list[str]) -> pd.DataFrame:
    if get_active_backend() == "postgres":
        return run_query(
            """
            SELECT
                COUNT(DISTINCT f.order_id) AS total_orders,
                COUNT(DISTINCT c.customer_unique_id) AS unique_customers,
                COUNT(DISTINCT CASE WHEN c.is_repeat_customer THEN c.customer_unique_id END) AS repeat_customers,
                COALESCE(SUM(f.order_gmv), 0) AS total_gmv,
                COALESCE(AVG(f.order_gmv), 0) AS avg_order_value,
                COALESCE(AVG(f.avg_review_score), 0) AS avg_review_score,
                COALESCE(
                    100.0 * COUNT(*) FILTER (WHERE f.is_late_delivery IS TRUE)
                    / NULLIF(COUNT(*) FILTER (WHERE f.order_status = 'delivered'), 0),
                    0
                ) AS late_rate_pct
            FROM gold.fct_orders f
            JOIN gold.dim_date d ON f.purchase_date_key = d.date_key
            JOIN gold.dim_customers c ON f.customer_id = c.customer_id
            WHERE f.order_status NOT IN ('canceled', 'unavailable')
              AND d.year = ANY(%s)
              AND c.customer_state = ANY(%s)
            """,
            (years, states),
        )

    y_ph, s_ph = _placeholders(len(years)), _placeholders(len(states))
    return _run_sqlite(
        f"""
        SELECT
            COALESCE(SUM(total_orders), 0) AS total_orders,
            COALESCE(SUM(unique_customers), 0) AS unique_customers,
            COALESCE(SUM(repeat_customers), 0) AS repeat_customers,
            COALESCE(SUM(total_gmv), 0) AS total_gmv,
            CASE WHEN SUM(total_orders) > 0 THEN SUM(total_gmv) / SUM(total_orders) ELSE 0 END AS avg_order_value,
            CASE WHEN SUM(review_count) > 0 THEN SUM(sum_review_score) / SUM(review_count) ELSE 0 END AS avg_review_score,
            CASE WHEN SUM(delivered_orders) > 0 THEN 100.0 * SUM(late_orders) / SUM(delivered_orders) ELSE 0 END AS late_rate_pct
        FROM snap_sales_cube
        WHERE year IN ({y_ph}) AND customer_state IN ({s_ph})
        """,
        [*years, *states],
    )


def get_monthly_sales(years: list[int], states: list[str]) -> pd.DataFrame:
    if get_active_backend() == "postgres":
        return run_query(
            """
            SELECT
                d.year_month,
                COUNT(DISTINCT f.order_id) AS total_orders,
                COALESCE(SUM(f.order_gmv), 0) AS total_gmv,
                COALESCE(AVG(f.avg_review_score), 0) AS avg_review_score,
                COALESCE(
                    100.0 * COUNT(*) FILTER (WHERE f.is_late_delivery IS TRUE)
                    / NULLIF(COUNT(*) FILTER (WHERE f.order_status = 'delivered'), 0),
                    0
                ) AS late_rate_pct
            FROM gold.fct_orders f
            JOIN gold.dim_date d ON f.purchase_date_key = d.date_key
            JOIN gold.dim_customers c ON f.customer_id = c.customer_id
            WHERE f.order_status NOT IN ('canceled', 'unavailable')
              AND d.year = ANY(%s)
              AND c.customer_state = ANY(%s)
            GROUP BY d.year_month
            ORDER BY d.year_month
            """,
            (years, states),
        )

    y_ph, s_ph = _placeholders(len(years)), _placeholders(len(states))
    return _run_sqlite(
        f"""
        SELECT
            year_month,
            SUM(total_orders) AS total_orders,
            SUM(total_gmv) AS total_gmv,
            CASE WHEN SUM(review_count) > 0 THEN SUM(sum_review_score) / SUM(review_count) ELSE 0 END AS avg_review_score,
            CASE WHEN SUM(delivered_orders) > 0 THEN 100.0 * SUM(late_orders) / SUM(delivered_orders) ELSE 0 END AS late_rate_pct
        FROM snap_sales_cube
        WHERE year IN ({y_ph}) AND customer_state IN ({s_ph})
        GROUP BY year_month
        ORDER BY year_month
        """,
        [*years, *states],
    )


def get_top_categories(years: list[int], states: list[str], limit: int = 10) -> pd.DataFrame:
    if get_active_backend() == "postgres":
        return run_query(
            """
            SELECT
                p.category_name_en,
                COUNT(DISTINCT fi.order_id) AS total_orders,
                SUM(fi.price) AS total_revenue
            FROM gold.fct_order_items fi
            JOIN gold.dim_products p ON fi.product_id = p.product_id
            JOIN gold.dim_date d ON fi.purchase_date_key = d.date_key
            JOIN gold.dim_customers c ON fi.customer_id = c.customer_id
            WHERE fi.order_status NOT IN ('canceled', 'unavailable')
              AND d.year = ANY(%s)
              AND c.customer_state = ANY(%s)
            GROUP BY p.category_name_en
            ORDER BY total_revenue DESC
            LIMIT %s
            """,
            (years, states, limit),
        )

    y_ph, s_ph = _placeholders(len(years)), _placeholders(len(states))
    return _run_sqlite(
        f"""
        SELECT
            category_name_en,
            SUM(total_orders) AS total_orders,
            SUM(total_revenue) AS total_revenue
        FROM snap_category_cube
        WHERE year IN ({y_ph}) AND customer_state IN ({s_ph})
        GROUP BY category_name_en
        ORDER BY total_revenue DESC
        LIMIT ?
        """,
        [*years, *states, limit],
    )


def get_payment_distribution(years: list[int], states: list[str]) -> pd.DataFrame:
    if get_active_backend() == "postgres":
        return run_query(
            """
            SELECT
                p.payment_type,
                COUNT(*) AS tx_count,
                SUM(p.payment_value) AS total_value
            FROM gold.fct_payments p
            JOIN gold.dim_date d ON p.purchase_date_key = d.date_key
            JOIN gold.dim_customers c ON p.customer_id = c.customer_id
            WHERE d.year = ANY(%s)
              AND c.customer_state = ANY(%s)
            GROUP BY p.payment_type
            ORDER BY total_value DESC
            """,
            (years, states),
        )

    y_ph, s_ph = _placeholders(len(years)), _placeholders(len(states))
    return _run_sqlite(
        f"""
        SELECT
            payment_type,
            SUM(tx_count) AS tx_count,
            SUM(total_value) AS total_value
        FROM snap_payment_cube
        WHERE year IN ({y_ph}) AND customer_state IN ({s_ph})
        GROUP BY payment_type
        ORDER BY total_value DESC
        """,
        [*years, *states],
    )


def get_delivery_sla(states: list[str]) -> pd.DataFrame:
    if get_active_backend() == "postgres":
        return run_query(
            """
            SELECT *
            FROM gold.mart_delivery_sla
            WHERE customer_state = ANY(%s)
            ORDER BY delivered_orders DESC
            """,
            (states,),
        )

    s_ph = _placeholders(len(states))
    return _run_sqlite(
        f"SELECT * FROM mart_delivery_sla WHERE customer_state IN ({s_ph}) ORDER BY delivered_orders DESC",
        states,
    )


def get_seller_performance(min_orders: int = 10) -> pd.DataFrame:
    if get_active_backend() == "postgres":
        return run_query(
            """
            SELECT *
            FROM gold.mart_seller_performance
            WHERE total_orders >= %s
            ORDER BY total_product_revenue DESC
            """,
            (min_orders,),
        )

    return _run_sqlite(
        "SELECT * FROM mart_seller_performance WHERE total_orders >= ? ORDER BY total_product_revenue DESC",
        [min_orders],
    )


def get_warehouse_inventory() -> pd.DataFrame:
    if get_active_backend() == "postgres":
        with psycopg.connect(**get_pg_config()) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT table_schema, table_name, table_type
                    FROM information_schema.tables
                    WHERE table_schema IN ('bronze', 'silver', 'gold')
                    ORDER BY
                        CASE table_schema WHEN 'bronze' THEN 1 WHEN 'silver' THEN 2 ELSE 3 END,
                        table_name
                    """
                )
                tables = cur.fetchall()
                rows = []
                for schema, name, ttype in tables:
                    cur.execute(
                        sql.SQL("SELECT COUNT(*) FROM {}.{}").format(
                            sql.Identifier(schema), sql.Identifier(name)
                        )
                    )
                    count = cur.fetchone()[0]
                    rows.append((schema, name, ttype, count))
        return pd.DataFrame(rows, columns=["layer", "table_name", "table_type", "row_count"])

    return _run_sqlite("SELECT * FROM meta_inventory")


def preview_layer_table(layer: str, table_name: str, limit: int = 50) -> pd.DataFrame:
    if layer not in {"bronze", "silver", "gold"}:
        raise ValueError("Layer tidak valid.")

    if get_active_backend() == "postgres":
        with psycopg.connect(**get_pg_config()) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    sql.SQL("SELECT * FROM {}.{} LIMIT %s").format(
                        sql.Identifier(layer), sql.Identifier(table_name)
                    ),
                    (limit,),
                )
                cols = [desc[0] for desc in cur.description]
                rows = cur.fetchall()
        return pd.DataFrame(rows, columns=cols)

    safe_table = f"preview__{layer}__{table_name}"
    if not all(ch.isalnum() or ch == "_" for ch in safe_table):
        raise ValueError("Nama tabel tidak valid.")
    return _run_sqlite(f'SELECT * FROM "{safe_table}" LIMIT ?', [min(limit, 100)])


def get_cleaning_comparison() -> pd.DataFrame:
    if get_active_backend() == "postgres":
        return run_query(
            """
            SELECT
                'Deduplikasi Geolocation' AS proses,
                (SELECT COUNT(*) FROM bronze.geolocation) AS sebelum_bronze,
                (SELECT COUNT(*) FROM silver.stg_geolocation) AS sesudah_silver_gold,
                '1 juta koordinat mentah diringkas menjadi 19.015 zip code unik' AS catatan
            UNION ALL
            SELECT
                'Kategori Produk Null / Unmapped',
                (SELECT COUNT(*) FROM bronze.products WHERE product_category_name IS NULL OR product_category_name = ''),
                (SELECT COUNT(*) FROM gold.dim_products WHERE category_name_en IS NULL),
                'Seluruh produk memiliki kategori Inggris (termasuk uncategorized)'
            UNION ALL
            SELECT
                'Review Unik (Composite Key)',
                (SELECT COUNT(*) FROM bronze.order_reviews),
                (SELECT COUNT(*) FROM gold.fct_reviews),
                'Seluruh review tervalidasi unik pada kunci (review_id, order_id)'
            """
        )

    return _run_sqlite("SELECT * FROM meta_cleaning")


def load_dbt_test_summary() -> dict | None:
    results_path = BASE_DIR / "dbt_olist" / "target" / "run_results.json"
    if results_path.exists():
        with open(results_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        results = data.get("results", [])
        test_results = [r for r in results if str(r.get("unique_id", "")).startswith("test.")]
        if test_results:
            passed = sum(1 for r in test_results if r.get("status") in {"pass", "success"})
            failed = sum(1 for r in test_results if r.get("status") not in {"pass", "success"})
            return {
                "total": len(test_results),
                "passed": passed,
                "failed": failed,
                "generated_at": data.get("metadata", {}).get("generated_at", "-"),
                "details": pd.DataFrame(
                    [
                        {
                            "test_name": r.get("unique_id", "").split(".")[-2]
                            if len(r.get("unique_id", "").split(".")) >= 2
                            else r.get("unique_id", ""),
                            "status": r.get("status"),
                            "execution_time_s": round(float(r.get("execution_time", 0.0)), 3),
                        }
                        for r in test_results
                    ]
                ),
            }

    if SNAPSHOT_PATH.exists():
        info_df = _run_sqlite("SELECT * FROM meta_dbt_info")
        if not info_df.empty:
            info = info_df.iloc[0]
            return {
                "total": int(info["total"]),
                "passed": int(info["passed"]),
                "failed": int(info["failed"]),
                "generated_at": str(info["generated_at"]),
                "details": _run_sqlite("SELECT * FROM meta_dbt_tests"),
            }
    return None
