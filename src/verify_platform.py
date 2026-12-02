import sys
from src.db_queries import get_active_backend, get_warehouse_inventory, load_dbt_test_summary, run_query


def verify() -> None:
    backend = get_active_backend()
    if backend != "postgres":
        print("FAIL: PostgreSQL tidak aktif. Jalankan PostgreSQL dan src.run_pipeline terlebih dahulu.")
        sys.exit(1)

    checks = []

    inv = get_warehouse_inventory()
    counts = inv.groupby("layer")["table_name"].count().to_dict()
    checks.append(("Layer Bronze memiliki 9 tabel", counts.get("bronze") == 9, f"actual={counts.get('bronze')}"))
    checks.append(("Layer Silver memiliki 8 tabel", counts.get("silver") == 8, f"actual={counts.get('silver')}"))
    checks.append(("Layer Gold memiliki 12 tabel", counts.get("gold") == 12, f"actual={counts.get('gold')}"))

    geo_silver = int(run_query("SELECT COUNT(*) AS n FROM silver.stg_geolocation").iloc[0]["n"])
    checks.append(("Deduplikasi geolocation (19.015 zip code)", geo_silver == 19015, f"actual={geo_silver:,}"))

    null_cats = int(run_query("SELECT COUNT(*) AS n FROM gold.dim_products WHERE category_name_en IS NULL").iloc[0]["n"])
    checks.append(("0 kategori Inggris null pada dim_products", null_cats == 0, f"actual={null_cats}"))

    dbt_res = load_dbt_test_summary()
    dbt_ok = dbt_res is not None and dbt_res["failed"] == 0 and dbt_res["passed"] >= 50
    dbt_msg = f"{dbt_res['passed']}/{dbt_res['total']} PASS" if dbt_res else "belum dijalankan"
    checks.append(("Automated dbt quality tests lulus 100%", dbt_ok, dbt_msg))

    all_passed = True
    for label, ok, detail in checks:
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {label} ({detail})")
        if not ok:
            all_passed = False

    if not all_passed:
        sys.exit(1)
    print("\nSeluruh verifikasi Data Platform LULUS.")


if __name__ == "__main__":
    verify()
