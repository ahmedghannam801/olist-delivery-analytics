"""
01 - Download and load the Olist Brazilian e-commerce dataset.

Source : Kaggle dataset "Brazilian E-Commerce Public Dataset by Olist"
         https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
         (published by Olist; 9 CSVs, 45 MB zipped, 126 MB uncompressed)
Output : data/raw/csv/*.csv  and  data/olist.duckdb (raw tables)

Run:  python src/01_load.py            (downloads if the zip is missing)
"""
import pathlib, urllib.request, zipfile
import duckdb

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CSV = RAW / "csv"
URL = "https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce"
TABLES = {
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}


def download() -> None:
    zip_path = RAW / "olist.zip"
    CSV.mkdir(parents=True, exist_ok=True)
    if not zip_path.exists():
        print("downloading the dataset ...")
        urllib.request.urlretrieve(URL, zip_path)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(CSV)
    print(f"{len(list(CSV.glob('*.csv')))} CSV files in {CSV}")


def main() -> None:
    download()
    db = ROOT / "data" / "olist.duckdb"
    if db.exists():
        db.unlink()
    con = duckdb.connect(str(db), config={"memory_limit": "900MB", "threads": 1})
    for table, filename in TABLES.items():
        con.execute(f"""CREATE TABLE raw_{table} AS
                        SELECT * FROM read_csv_auto('{CSV / filename}', header=true)""")
        n = con.execute(f"SELECT count(*) FROM raw_{table}").fetchone()[0]
        print(f"  raw_{table:20s} {n:>9,} rows")
    con.close()


if __name__ == "__main__":
    main()
