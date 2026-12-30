-- =====================================================================
-- Star schema for the Olist delivery and satisfaction warehouse (DuckDB).
-- Two facts sharing conformed dimensions:
--   fact_order       grain = one order   (delivery, review, payment)
--   fact_order_item  grain = one order line (price, freight, product, seller)
-- =====================================================================
CREATE SCHEMA IF NOT EXISTS warehouse;
SET schema 'warehouse';

CREATE OR REPLACE TABLE dim_date AS
SELECT DISTINCT
    CAST(strftime(purchased_at, '%Y%m%d') AS INTEGER) AS date_key,
    CAST(purchased_at AS DATE)                        AS date,
    year(purchased_at)                                AS year,
    quarter(purchased_at)                             AS quarter,
    month(purchased_at)                               AS month_num,
    strftime(purchased_at, '%Y-%m')                   AS year_month,
    strftime(purchased_at, '%b')                      AS month_name,
    dayofweek(purchased_at)                           AS weekday_num,
    CASE WHEN dayofweek(purchased_at) IN (0, 6) THEN 1 ELSE 0 END AS is_weekend
FROM clean_orders WHERE purchased_at IS NOT NULL;

CREATE OR REPLACE TABLE dim_customer AS
SELECT
    row_number() OVER (ORDER BY customer_id) AS customer_key,
    customer_id, customer_unique_id, zip_prefix, city, state,
    CASE
        WHEN state IN ('SP','RJ','MG','ES') THEN 'Southeast'
        WHEN state IN ('PR','SC','RS') THEN 'South'
        WHEN state IN ('BA','SE','AL','PE','PB','RN','CE','PI','MA') THEN 'Northeast'
        WHEN state IN ('MT','MS','GO','DF','TO','RO','AC','AM','AP','RR','PA') THEN 'North/Central-West'
        ELSE 'Other' END AS region
FROM clean_customers;

CREATE OR REPLACE TABLE dim_product AS
SELECT
    row_number() OVER (ORDER BY product_id) AS product_key,
    product_id, category_pt, category_en, weight_g, photos_qty,
    length_cm, height_cm, width_cm,
    CASE
        WHEN weight_g IS NULL THEN '9. unknown'
        WHEN weight_g < 500 THEN '1. <0.5kg'
        WHEN weight_g < 2000 THEN '2. 0.5-2kg'
        WHEN weight_g < 5000 THEN '3. 2-5kg'
        WHEN weight_g < 15000 THEN '4. 5-15kg'
        ELSE '5. 15kg+' END AS weight_band
FROM clean_products;

CREATE OR REPLACE TABLE dim_seller AS
SELECT row_number() OVER (ORDER BY seller_id) AS seller_key,
       seller_id, zip_prefix, city, state
FROM clean_sellers;

CREATE OR REPLACE TABLE dim_status AS
SELECT row_number() OVER (ORDER BY order_status) AS status_key, order_status
FROM (SELECT DISTINCT order_status FROM clean_orders);

CREATE OR REPLACE TABLE dim_payment_type AS
SELECT row_number() OVER (ORDER BY main_payment_type) AS payment_type_key, main_payment_type
FROM (SELECT DISTINCT main_payment_type FROM clean_payments WHERE main_payment_type IS NOT NULL);

CREATE OR REPLACE TABLE fact_order AS
SELECT
    row_number() OVER (ORDER BY o.order_id)              AS order_key,
    o.order_id,
    c.customer_key,
    CAST(strftime(o.purchased_at, '%Y%m%d') AS INTEGER)  AS date_key,
    s.status_key,
    pt.payment_type_key,
    o.order_status,
    o.delivery_days,
    o.estimate_days,
    o.delay_days,
    o.late_flag,
    r.review_score,
    r.has_comment,
    coalesce(p.payment_value, 0)                         AS payment_value,
    coalesce(p.max_installments, 1)                      AS max_installments,
    coalesce(i.items, 0)                                 AS items,
    coalesce(i.item_value, 0)                            AS item_value,
    coalesce(i.freight_value, 0)                         AS freight_value
FROM clean_orders o
JOIN dim_customer c ON c.customer_id = o.customer_id
JOIN dim_status s   ON s.order_status = o.order_status
LEFT JOIN clean_payments p ON p.order_id = o.order_id
LEFT JOIN dim_payment_type pt ON pt.main_payment_type = p.main_payment_type
LEFT JOIN clean_reviews r ON r.order_id = o.order_id
LEFT JOIN (
    SELECT order_id, count(*) AS items, sum(price) AS item_value, sum(freight_value) AS freight_value
    FROM clean_items GROUP BY 1
) i ON i.order_id = o.order_id;

CREATE OR REPLACE TABLE fact_order_item AS
SELECT
    row_number() OVER (ORDER BY i.order_id, i.item_seq)  AS order_item_key,
    f.order_key,
    pr.product_key,
    se.seller_key,
    f.date_key,
    i.item_seq,
    i.price,
    i.freight_value,
    i.price + i.freight_value                             AS gross_value
FROM clean_items i
JOIN fact_order f  ON f.order_id = i.order_id
JOIN dim_product pr ON pr.product_id = i.product_id
JOIN dim_seller se  ON se.seller_id = i.seller_id;

CREATE OR REPLACE VIEW v_orders AS
SELECT f.*, d.year, d.year_month, d.month_num, d.weekday_num, d.is_weekend,
       c.state AS customer_state, c.region AS customer_region,
       pt.main_payment_type
FROM fact_order f
JOIN dim_date d ON d.date_key = f.date_key
JOIN dim_customer c ON c.customer_key = f.customer_key
LEFT JOIN dim_payment_type pt ON pt.payment_type_key = f.payment_type_key;

CREATE OR REPLACE VIEW v_items AS
SELECT i.*, p.category_en, p.weight_band, se.state AS seller_state, o.customer_state
FROM fact_order_item i
JOIN dim_product p ON p.product_key = i.product_key
JOIN dim_seller se ON se.seller_key = i.seller_key
JOIN v_orders o ON o.order_key = i.order_key;
