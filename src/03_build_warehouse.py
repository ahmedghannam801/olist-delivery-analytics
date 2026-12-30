"""
03 - Build the Olist warehouse (star schema) from the cleaned tables.

Input : data/olist.duckdb (clean_* tables), sql/01_schema.sql
Output: warehouse schema in the same database
"""
import pathlib
import duckdb

ROOT = pathlib.Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "olist.duckdb"


def main() -> None:
    con = duckdb.connect(str(DB), config={"memory_limit": "900MB", "threads": 1})
    con.execute("SET preserve_insertion_order=false")
    con.execute((ROOT / "sql" / "01_schema.sql").read_text())
    for t in ["dim_date", "dim_customer", "dim_product", "dim_seller", "dim_status",
              "dim_payment_type", "fact_order", "fact_order_item"]:
        n = con.execute(f"SELECT count(*) FROM warehouse.{t}").fetchone()[0]
        print(f"  {t:18s} {n:>9,}")
    lost = con.execute("""SELECT (SELECT count(*) FROM clean_orders)
                               - (SELECT count(*) FROM warehouse.fact_order)""").fetchone()[0]
    print(f"orders lost in the joins: {lost}")
    con.close()


if __name__ == "__main__":
    main()
