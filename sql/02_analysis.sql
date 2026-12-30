-- =====================================================================
-- Analysis queries. Each block: @query (export name) and @question.
-- =====================================================================
SET schema 'warehouse';

-- @query: q01_monthly_volume
-- @question: How did order volume, revenue and late delivery move month by month?
SELECT year_month,
       count(*)                                                       AS orders,
       round(sum(payment_value), 0)                                   AS revenue_brl,
       round(avg(payment_value), 2)                                   AS avg_order_value,
       round(avg(late_flag) FILTER (WHERE late_flag IS NOT NULL) * 100, 2) AS late_pct,
       round(avg(delivery_days), 1)                                      AS avg_delivery_days
FROM v_orders
WHERE order_status NOT IN ('canceled', 'unavailable')
GROUP BY 1 ORDER BY 1;

-- @query: q02_delivery_distribution
-- @question: What does the delivery-time distribution look like, not just the average?
SELECT year,
       count(*) FILTER (WHERE delivery_days IS NOT NULL)               AS delivered_orders,
       round(avg(delivery_days), 1)                                    AS avg_days,
       round(median(delivery_days), 1)                                 AS median_days,
       round(quantile_cont(delivery_days, 0.9), 1)                     AS p90_days,
       round(quantile_cont(delivery_days, 0.99), 1)                    AS p99_days,
       max(delivery_days)                                              AS worst_days
FROM v_orders GROUP BY 1 ORDER BY 1;

-- @query: q03_review_vs_delivery
-- @question: How much does a late delivery cost in review score?
SELECT
    CASE WHEN late_flag = 1 THEN 'late' WHEN late_flag = 0 THEN 'on time' ELSE 'not delivered' END AS delivery_outcome,
    count(*)                                                           AS orders,
    round(avg(review_score), 2)                                        AS avg_review,
    round(avg(CASE WHEN review_score = 5 THEN 1.0 ELSE 0 END) * 100, 1) AS five_star_pct,
    round(avg(CASE WHEN review_score <= 2 THEN 1.0 ELSE 0 END) * 100, 1) AS one_two_star_pct
FROM v_orders WHERE review_score IS NOT NULL GROUP BY 1 ORDER BY 1;

-- @query: q04_state_performance
-- @question: Which states wait longest and are late most often?
SELECT customer_state,
       count(*)                                                        AS orders,
       round(avg(delivery_days) FILTER (WHERE delivery_days IS NOT NULL), 1) AS avg_delivery_days,
       round(avg(late_flag) FILTER (WHERE late_flag IS NOT NULL) * 100, 2)   AS late_pct,
       round(avg(review_score), 2)                                     AS avg_review
FROM v_orders
GROUP BY 1 HAVING count(*) >= 500
ORDER BY late_pct DESC LIMIT 15;

-- @query: q05_estimate_bias
-- @question: Is the delivery estimate optimistic, and where is it worst?
SELECT customer_region,
       count(*)                                                        AS delivered_orders,
       round(avg(estimate_days), 1)                                    AS promised_days,
       round(avg(delivery_days), 1)                                    AS actual_days,
       round(avg(estimate_days - delivery_days), 1)                    AS buffer_days,
       round(avg(late_flag) * 100, 2)                                  AS late_pct
FROM v_orders WHERE delivery_days IS NOT NULL
GROUP BY 1 ORDER BY late_pct DESC;

-- @query: q06_category_performance
-- @question: Which categories carry revenue, and which ones disappoint?
SELECT category_en,
       count(DISTINCT order_key)                                       AS orders,
       round(sum(price), 0)                                            AS revenue_brl,
       round(avg(price), 2)                                            AS avg_item_price,
       round(sum(i.freight_value) / sum(i.price) * 100, 1)             AS freight_pct_of_price,
       round(avg(o.review_score), 2)                                   AS avg_review,
       round(avg(o.late_flag) * 100, 2)                                AS late_pct
FROM v_items i JOIN v_orders o USING (order_key)
WHERE category_en <> 'unknown'
GROUP BY 1 HAVING count(DISTINCT order_key) >= 200
ORDER BY revenue_brl DESC LIMIT 15;

-- @query: q07_seller_league
-- @question: Among sellers with real volume, who is fast, who is late, who is rated badly?
WITH s AS (
    SELECT seller_state, seller_key,
           count(DISTINCT i.order_key) AS orders,
           sum(i.price) AS revenue,
           avg(o.late_flag) * 100 AS late_pct,
           avg(o.review_score) AS avg_review,
           avg(o.delivery_days) AS avg_days
    FROM v_items i JOIN v_orders o USING (order_key)
    GROUP BY 1, 2 HAVING count(DISTINCT i.order_key) >= 100
)
SELECT seller_key, seller_state, orders, round(revenue, 0) AS revenue_brl,
       round(late_pct, 1) AS late_pct, round(avg_review, 2) AS avg_review,
       round(avg_days, 1) AS avg_days,
       rank() OVER (ORDER BY revenue DESC) AS revenue_rank
FROM s ORDER BY revenue DESC LIMIT 15;

-- @query: q08_payment_behaviour
-- @question: Do payment method and instalments relate to satisfaction?
SELECT coalesce(main_payment_type, 'unknown') AS payment_type,
       count(*)                                                        AS orders,
       round(avg(payment_value), 2)                                    AS avg_order_value,
       round(avg(max_installments), 1)                                 AS avg_installments,
       round(avg(review_score), 2)                                     AS avg_review,
       round(avg(late_flag) * 100, 2)                                  AS late_pct
FROM v_orders GROUP BY 1 ORDER BY orders DESC;

-- @query: q09_freight_burden
-- @question: How much of the order value is freight, and where does it hurt most?
SELECT o.customer_region,
       count(*)                                                        AS order_lines,
       round(sum(i.freight_value) / sum(i.price) * 100, 1)             AS freight_pct_of_price,
       round(avg(i.freight_value), 2)                                  AS avg_freight_brl
FROM v_items i JOIN v_orders o USING (order_key) GROUP BY 1 ORDER BY freight_pct_of_price DESC;

-- @query: q10_repeat_customers
-- @question: How much of the business is repeat purchase, and are repeaters happier?
WITH per_customer AS (
    SELECT customer_unique_id, count(*) AS orders, avg(review_score) AS avg_review,
           avg(payment_value) AS avg_value
    FROM v_orders o JOIN dim_customer c USING (customer_key)
    GROUP BY 1
)
SELECT CASE WHEN orders = 1 THEN '1 order' WHEN orders = 2 THEN '2 orders' ELSE '3+ orders' END AS segment,
       count(*) AS customers, sum(orders) AS orders,
       round(avg(avg_review), 2) AS avg_review, round(avg(avg_value), 2) AS avg_order_value
FROM per_customer GROUP BY 1 ORDER BY 1;

-- @query: q11_status_funnel
-- @question: What share of orders never reaches the customer, and what does that cost in reviews?
SELECT order_status, count(*) AS orders,
       round(count(*) * 100.0 / sum(count(*)) OVER (), 2) AS pct,
       round(avg(review_score), 2) AS avg_review,
       round(avg(payment_value), 2) AS avg_order_value
FROM v_orders GROUP BY 1 ORDER BY orders DESC;

-- @query: q12_weight_and_freight
-- @question: Does product weight explain freight cost and late delivery?
SELECT p.weight_band,
       count(*)                                                        AS order_lines,
       round(avg(i.freight_value), 2)                                  AS avg_freight_brl,
       round(sum(i.freight_value) / sum(i.price) * 100, 1)             AS freight_pct_of_price,
       round(avg(o.late_flag) * 100, 2)                                AS late_pct
FROM v_items i JOIN v_orders o USING (order_key) JOIN dim_product p ON p.product_key = i.product_key
GROUP BY 1 ORDER BY 1;

-- @query: q13_cross_state
-- @question: Does shipping across state lines explain the delay?
SELECT CASE WHEN i.seller_state = i.customer_state THEN 'same state' ELSE 'cross state' END AS lane,
       count(*)                                                        AS order_lines,
       round(avg(o.delivery_days), 1)                                  AS avg_delivery_days,
       round(avg(o.late_flag) * 100, 2)                                AS late_pct,
       round(avg(o.review_score), 2)                                   AS avg_review
FROM v_items i JOIN v_orders o USING (order_key)
WHERE o.delivery_days IS NOT NULL
GROUP BY 1;

-- @query: q14_review_distribution
-- @question: What does the satisfaction distribution look like, split by delivery outcome?
SELECT review_score,
       count(*) FILTER (WHERE late_flag = 0) AS on_time,
       count(*) FILTER (WHERE late_flag = 1) AS late,
       round(count(*) * 100.0 / sum(count(*)) OVER (), 1) AS pct_of_reviews
FROM v_orders WHERE review_score IS NOT NULL GROUP BY 1 ORDER BY 1;
