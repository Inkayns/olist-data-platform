import sys
import psycopg
from psycopg import sql
from tabulate import tabulate
from src.config import get_pg_config


def show_summary() -> None:
    query = """
        SELECT
            table_schema AS layer,
            table_name,
            table_type
        FROM information_schema.tables
        WHERE table_schema IN ('bronze', 'silver', 'gold')
        ORDER BY
            CASE table_schema WHEN 'bronze' THEN 1 WHEN 'silver' THEN 2 ELSE 3 END,
            table_name;
    """
    with psycopg.connect(**get_pg_config()) as conn:
        with conn.cursor() as cur:
            cur.execute(query)
            tables = cur.fetchall()

            rows = []
            for schema, name, ttype in tables:
                cur.execute(
                    sql.SQL("SELECT COUNT(*) FROM {}.{}").format(
                        sql.Identifier(schema), sql.Identifier(name)
                    )
                )
                count = cur.fetchone()[0]
                rows.append([schema, name, ttype, f"{count:,}"])

    print(tabulate(rows, headers=["Layer", "Tabel / View", "Tipe", "Jumlah Baris"], tablefmt="github"))


def preview_table(target: str, limit: int = 5) -> None:
    if "." not in target:
        print("Gunakan format: <schema>.<nama_tabel>, contoh: gold.mart_sales_monthly")
        return

    schema, table = target.split(".", 1)
    with psycopg.connect(**get_pg_config()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                sql.SQL("SELECT * FROM {}.{} LIMIT %s").format(
                    sql.Identifier(schema), sql.Identifier(table)
                ),
                (limit,),
            )
            cols = [desc[0] for desc in cur.description]
            data = cur.fetchall()

    print(tabulate(data, headers=cols, tablefmt="github"))


if __name__ == "__main__":
    if len(sys.argv) == 1:
        show_summary()
    else:
        limit = int(sys.argv[2]) if len(sys.argv) > 2 else 5
        preview_table(sys.argv[1], limit)
