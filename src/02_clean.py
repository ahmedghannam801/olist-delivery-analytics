"""
02 - Clean the Olist tables and derive the delivery measures.

Decisions:
  * timestamps parsed to real timestamps; orders without a delivery timestamp are
    kept (they are the cancelled / still-in-transit ones) but excluded from
    delivery-time measures by a null delivered_at
  * delivery_days = purchase -> delivered, estimate_days = purchase -> estimated,
    delay_days = delivered - estimated (positive = late), late_flag = delay_days > 0
  * reviews: one row per review, 99,224 for 99,441 orders; the small duplicate
    count is collapsed to the latest review per order
  * payments: summed per order, with the dominant payment type kept
  * geolocation: 1,000,163 raw rows collapsed to one centroid per zip prefix
  * product categories translated to English; missing categories -> 'unknown'
Output: data/clean/*.parquet
"""
import pathlib
import duckdb

ROOT = pathlib.Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "olist.duckdb"
CLEAN = ROOT / "data" / "clean"
CLEAN.mkdir(parents=True, exist_ok=True)

STEPS = {
"orders": """
CREATE OR REPLACE TABLE clean_orders AS
SELECT
    order_id,
    customer_id,
    order_status,
    CAST(order_purchase_timestamp AS TIMESTAMP)        AS purchased_at,
    CAST(order_approved_at AS TIMESTAMP)               AS approved_at,
    CAST(order_delivered_carrier_date AS TIMESTAMP)    AS shipped_at,
    CAST(order_delivered_customer_date AS TIMESTAMP)   AS delivered_at,
    CAST(order_estimated_delivery_date AS TIMESTAMP)   AS estimated_at,
    date_diff('day', CAST(order_purchase_timestamp AS TIMESTAMP),
                     CAST(order_delivered_customer_date AS TIMESTAMP)) AS delivery_days,
    date_diff('day', CAST(order_purchase_timestamp AS TIMESTAMP),
                     CAST(order_estimated_delivery_date AS TIMESTAMP)) AS estimate_days,
    date_diff('day', CAST(order_delivered_customer_date AS TIMESTAMP),
                     CAST(order_estimated_delivery_date AS TIMESTAMP)) AS delay_days,
    CASE WHEN order_delivered_customer_date IS NULL THEN NULL
         WHEN CAST(order_delivered_customer_date AS TIMESTAMP)
              > CAST(order_estimated_delivery_date AS TIMESTAMP) THEN 1 ELSE 0 END AS late_flag,
    date_trunc('month', CAST(order_purchase_timestamp AS TIMESTAMP))::DATE AS purchase_month
FROM raw_orders
""",
"items": """
CREATE OR REPLACE TABLE clean_items AS
SELECT order_id, CAST(order_item_id AS INTEGER) AS item_seq, product_id, seller_id,
       CAST(price AS DECIMAL(10,2)) AS price,
       CAST(freight_value AS DECIMAL(10,2)) AS freight_value
FROM raw_order_items
""",
"customers": """
CREATE OR REPLACE TABLE clean_customers AS
SELECT customer_id, customer_unique_id, customer_zip_code_prefix AS zip_prefix,
       lower(customer_city) AS city, upper(customer_state) AS state
FROM raw_customers
""",
"products": """
CREATE OR REPLACE TABLE clean_products AS
SELECT p.product_id,
       coalesce(p.product_category_name, 'unknown') AS category_pt,
       coalesce(t.product_category_name_english, p.product_category_name, 'unknown') AS category_en,
       CAST(p.product_weight_g AS INTEGER) AS weight_g,
       CAST(p.product_photos_qty AS INTEGER) AS photos_qty,
       CAST(p.product_length_cm AS INTEGER) AS length_cm,
       CAST(p.product_height_cm AS INTEGER) AS height_cm,
       CAST(p.product_width_cm AS INTEGER) AS width_cm
FROM raw_products p
LEFT JOIN raw_category_translation t USING (product_category_name)
""",
"sellers": """
CREATE OR REPLACE TABLE clean_sellers AS
SELECT seller_id, seller_zip_code_prefix AS zip_prefix, lower(seller_city) AS city,
       upper(seller_state) AS state
FROM raw_sellers
""",
"payments": """
CREATE OR REPLACE TABLE clean_payments AS
SELECT order_id,
       count(*) AS payment_rows,
       sum(CAST(payment_value AS DECIMAL(10,2))) AS payment_value,
       max(CAST(payment_installments AS INTEGER)) AS max_installments,
       arg_max(payment_type, CAST(payment_value AS DECIMAL(10,2))) AS main_payment_type
FROM raw_payments GROUP BY 1
""",
"reviews": """
CREATE OR REPLACE TABLE clean_reviews AS
SELECT order_id, review_id, CAST(review_score AS INTEGER) AS review_score,
       CAST(review_creation_date AS TIMESTAMP) AS review_created_at,
       CASE WHEN review_comment_message IS NOT NULL AND length(review_comment_message) > 0
            THEN 1 ELSE 0 END AS has_comment
FROM (
    SELECT *, row_number() OVER (PARTITION BY order_id ORDER BY review_creation_date DESC) AS rn
    FROM raw_reviews
) WHERE rn = 1
""",
"geo": """
CREATE OR REPLACE TABLE clean_geo AS
SELECT geolocation_zip_code_prefix AS zip_prefix,
       avg(geolocation_lat) AS lat, avg(geolocation_lng) AS lng, count(*) AS points
FROM raw_geolocation GROUP BY 1
""",
}


def main() -> None:
    con = duckdb.connect(str(DB), config={"memory_limit": "900MB", "threads": 1})
    con.execute("SET preserve_insertion_order=false")
    for name, sql in STEPS.items():
        con.execute(sql)
        n = con.execute(f"SELECT count(*) FROM clean_{name}").fetchone()[0]
        print(f"  clean_{name:12s} {n:>9,} rows")
    for name in STEPS:
        con.execute(f"COPY clean_{name} TO '{CLEAN / (name + '.parquet')}' (FORMAT PARQUET, COMPRESSION ZSTD)")
    q = con.execute("""
        SELECT count(*) AS orders,
               count(*) FILTER (WHERE delivered_at IS NOT NULL) AS delivered,
               round(avg(delivery_days) FILTER (WHERE delivered_at IS NOT NULL), 1) AS avg_delivery_days,
               round(avg(late_flag) FILTER (WHERE late_flag IS NOT NULL) * 100, 2) AS late_pct,
               count(*) FILTER (WHERE order_status = 'canceled') AS cancelled
        FROM clean_orders""").df()
    print(q.T.to_string())
    con.close()


if __name__ == "__main__":
    main()
