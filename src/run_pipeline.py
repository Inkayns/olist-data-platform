import os
import subprocess
import sys
from src.config import BASE_DIR
from src.init_db import init_database
from src.ingest_bronze import ingest_all
from src.inspect_db import show_summary


def run_dbt(args: list[str]) -> None:
    dbt_dir = BASE_DIR / "dbt_olist"
    env = os.environ.copy()
    cmd = [sys.executable, "-m", "dbt.cli.main", *args, "--profiles-dir", str(dbt_dir)]
    result = subprocess.run(cmd, cwd=dbt_dir, env=env)
    if result.returncode != 0:
        raise RuntimeError(f"Perintah dbt gagal: {' '.join(args)}")


def main() -> None:
    print("[1/5] Inisialisasi database dan schema Medallion...")
    init_database()

    print("\n[2/5] Memuat 9 file CSV ke layer Bronze...")
    ingest_all()

    print("\n[3/5] Membangun layer Silver & Gold (Star Schema + Mart) via dbt...")
    run_dbt(["run"])

    print("\n[4/5] Menjalankan automated data quality tests via dbt...")
    run_dbt(["test"])

    print("\n[5/5] Membuat dokumentasi & data lineage (dbt docs)...")
    run_dbt(["docs", "generate"])

    print("\nRingkasan isi Data Warehouse (olist_dw):")
    show_summary()


if __name__ == "__main__":
    main()
