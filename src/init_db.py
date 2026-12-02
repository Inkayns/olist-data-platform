import psycopg
from psycopg import sql
from src.config import get_pg_config

SCHEMAS = ["bronze", "silver", "gold"]


def init_database() -> None:
    target_db = get_pg_config()["dbname"]
    admin_cfg = get_pg_config(dbname="postgres")

    with psycopg.connect(**admin_cfg, autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (target_db,))
            exists = cur.fetchone() is not None
            if not exists:
                cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(target_db)))
                print(f"Database '{target_db}' berhasil dibuat.")
            else:
                print(f"Database '{target_db}' sudah ada.")

    with psycopg.connect(**get_pg_config(), autocommit=True) as conn:
        with conn.cursor() as cur:
            for schema in SCHEMAS:
                cur.execute(sql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(sql.Identifier(schema)))
            print(f"Schema siap digunakan: {', '.join(SCHEMAS)}")


if __name__ == "__main__":
    init_database()
