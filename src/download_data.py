import urllib.request
import zipfile
from src.config import BASE_DIR, RAW_DATA_DIR

KAGGLE_ZIP_URL = "https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce"


def download_olist_dataset() -> None:
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    existing = list(RAW_DATA_DIR.glob("*.csv"))
    if len(existing) >= 9:
        print(f"Dataset sudah lengkap ({len(existing)} file CSV) di {RAW_DATA_DIR}")
        return

    zip_path = BASE_DIR / "data" / "olist.zip"
    print("Mengunduh dataset Olist dari Kaggle...")
    urllib.request.urlretrieve(KAGGLE_ZIP_URL, zip_path)

    print("Mengekstrak file CSV...")
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(RAW_DATA_DIR)

    zip_path.unlink(missing_ok=True)
    csv_files = sorted(RAW_DATA_DIR.glob("*.csv"))
    print(f"Selesai. {len(csv_files)} file CSV siap di {RAW_DATA_DIR}")


if __name__ == "__main__":
    download_olist_dataset()
