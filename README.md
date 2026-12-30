<!-- header -->
<p align="center">
  <a href="https://olist-delivery-analytics.surge.sh"><img alt="Live report" src="https://img.shields.io/badge/live%20report-olist-delivery-analytics.surge.sh-2ea44f?style=flat-square"></a>
  <img alt="Python 3" src="https://img.shields.io/badge/Python%203-3776AB?style=flat-square&logo=python&logoColor=white"> <img alt="SQL · DuckDB" src="https://img.shields.io/badge/SQL%20·%20DuckDB-FFF000?style=flat-square&logo=duckdb&logoColor=black"> <img alt="Power BI" src="https://img.shields.io/badge/Power%20BI-F2C811?style=flat-square&logo=powerbi&logoColor=white"> <img alt="99,441 orders" src="https://img.shields.io/badge/99%2C441%20orders-4B8BBE?style=flat-square">
</p>

<p align="center">
  <a href="https://olist-delivery-analytics.surge.sh"><img src="report/page1_delivery.png" width="49%" alt="Page 1: delivery"></a>
  <a href="https://olist-delivery-analytics.surge.sh"><img src="report/page2_satisfaction.png" width="49%" alt="Page 2: satisfaction"></a>
</p>

<p align="center"><b><a href="https://olist-delivery-analytics.surge.sh">Read the live report →</a></b> &nbsp;·&nbsp; <a href="powerbi/olist-delivery-analytics.pbit">Power BI template</a> · <a href="report/olist_report.pdf">PDF report</a></p>

# Olist: does delivery explain satisfaction?

A full analytics pipeline over the **Olist Brazilian e-commerce dataset** — 99,441 orders,
112,650 order lines, 1,000,163 geolocation rows, 9 tables: Python cleaning, a SQL star schema
with two facts, fourteen documented queries with their results, and a two-page Power BI model
and report.

The question: **how much of customer satisfaction is explained by the delivery experience,
and where should the promise be tightened?**

---

## 1. The data

| | |
|---|---|
| Source | "Brazilian E-Commerce Public Dataset by Olist", published by Olist on Kaggle |
| Where | https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce |
| Volume | 9 CSVs, 45 MB zipped / 126 MB uncompressed |
| Period | orders placed September 2016 – October 2018 |
| Grain | one order (99,441), one order line (112,650) |
| Licence | published by Olist for public analysis; no customer names, addresses or payment details beyond zip prefix and city |

## 2. Pipeline

```
data/raw/olist.zip ─► 01_load.py ─► data/olist.duckdb (raw_* tables)
                                │
                                ▼
                     02_clean.py ─► data/clean/*.parquet + delivery measures
                                │
                                ▼
                     03_build_warehouse.py ─► warehouse schema (2 facts, 6 dimensions)
                                │
                     ┌──────────┴───────────┐
                     ▼                      ▼
            04_run_analysis.py        05_dashboard.py
            sql/results/*.csv         report/*.pdf, *.png
```

Reproduce:

```bash
python src/01_load.py && python src/02_clean.py && python src/03_build_warehouse.py
python src/04_run_analysis.py && python src/05_dashboard.py
```

## 3. Cleaning decisions

| Issue | Decision |
|---|---|
| timestamps are text | parsed to `TIMESTAMP`; `delivery_days`, `estimate_days`, `delay_days`, `late_flag` derived from purchase date |
| 2,965 orders never delivered | kept, with a null `delivered_at`; excluded from delivery-time measures but included in status and review analysis |
| 99,224 reviews for 99,441 orders, some orders with two reviews | latest review per order kept → 98,673 |
| 103,886 payment rows for 99,441 orders (split payments) | summed per order; dominant payment type kept |
| 1,000,163 geolocation rows for 19,015 zip prefixes | collapsed to one centroid per prefix |
| product categories in Portuguese, 623 products with no category | translated to English, missing → `unknown` |
| one order in the payment table with no order record | dropped by the join (1 row) |

## 4. The warehouse

| Table | Rows | Grain |
|---|---|---|
| `fact_order` | 99,441 | one order: delivery days, delay, late flag, review score, payment value, items |
| `fact_order_item` | 112,650 | one order line: price, freight, product, seller |
| `dim_date` | 634 | purchase date, with weekday and weekend flag |
| `dim_customer` | 99,441 | customer id, unique customer, city, state, region |
| `dim_product` | 32,951 | category (PT/EN), weight, dimensions, weight band |
| `dim_seller` | 3,095 | seller city and state |
| `dim_status` | 8 | order status |
| `dim_payment_type` | 5 | dominant payment type |

Two facts share the conformed dimensions (fact constellation): revenue lives at line grain,
delivery and satisfaction at order grain, so neither has to be duplicated.

## 5. What the numbers say

**Volume and speed.** 99,441 orders, R$16.0m of order value, average order R$161.
96,476 orders were delivered (97.0%): **average 12.5 days** from purchase to doorstep,
median 9, 90th percentile 23 days, worst case 210 days. 625 orders were cancelled (0.63%)
and 609 unavailable (0.61%). Average review: **4.09 out of 5**.

**Late delivery is the single biggest driver of dissatisfaction.**

| Delivery outcome | Orders | Avg review | 1–2 star share |
|---|---|---|---|
| On time | 88,168 | **4.29** | 9.2% |
| Late | 7,662 | **2.57** | 54.0% |
| Never delivered | 2,843 | **1.75** | 78.1% |

A late order loses 1.7 review points on average and is six times more likely to get one or
two stars. Overall late rate: **8.11%**.

**Where it goes wrong:**

* **State.** Maranhão (MA) 19.7% late, Ceará (CE) 15.3%, Bahia (BA) 14.0%, Rio de Janeiro (RJ)
  13.5% on 12,852 orders, Pará (PA) 12.4% — against a national 8.1%.
* **Region.** The Northeast is the worst: 19.9 actual days against a 31.3-day promise, yet
  14.3% still arrive late. The Southeast (66,198 delivered orders) is 7.5%.
* **Lane.** Cross-state lines take 15.0 days and are 9.0% late; same-state lines take 7.9 days
  and are 6.0% late, and score 4.20 against 4.02.
* **Peaks.** Late rate doubles around high-volume months: 14.3% in November 2017 and 16.4% in
  March 2018, against 3–5% in quiet months.

**Money:**

* Freight is **21.7% of item price in the Northeast**, 19.0% North/Central-West, 17.6% South,
  15.1% Southeast.
* Light items carry the heaviest relative freight: under 0.5 kg pays 20.2% of the item price in
  freight, while 0.5–2 kg pays 15.8%.
* Payment mix: credit card 74,975 orders (75.4%), boleto 19,784 (19.9%), voucher 3,151.
  Satisfaction barely differs by method (4.00–4.17).

**Retention.** 93,099 of 96,096 unique customers bought once (96.9%); 2,745 bought twice and
252 bought three or more times. Repeat customers score slightly higher (4.27 vs 4.08), so the
delivery experience is the lever that would move a first order into a second.

## 6. Recommendations

1. **Set the promise per lane, not nationally.** Same-state 7.9 days and cross-state 15.0 days
   are different products. A lane-level estimate (origin state → destination state) would cut
   the 8% late rate without padding every promise.
2. **Fix the Northeast first.** It is 9% of delivered orders but the worst on all three metrics
   (14.3% late, 21.7% freight, 4.0 rating). A regional carrier or a local-warehouse pilot pays
   back in review score, not just cost.
3. **Protect peak months.** Late rate trebles in high-volume months. Capacity planning for
   November and March is worth more than any UI change.
4. **Price freight for light, cheap items.** At 20% of item price, freight kills conversion on
   exactly the categories that drive order count. A free-shipping threshold above the median
   basket is the standard fix.
5. **Treat undelivered orders as a separate queue.** 1,234 cancelled or unavailable orders
   average 1.75 stars; a refund-and-explain flow within 48 hours protects the rating.
6. **Measure delivery against the promise, not the average.** The average is fine (12.5 days
   against a 22–31 day promise); the tail is what costs the rating.

## 7. Limitations

* **No cost data.** Revenue is order value, not margin; there is no COGS, marketing spend or
  carrier invoice, so "profitability" here means order value only.
* **The estimate is loose on average.** Promised 22–31 days against 12.5 actual means the
  average order is early; the problem is the 8% tail, not the mean.
* **Geolocation is a zip centroid**, not an address, so distance is a proxy.
* **2016 is nearly empty** (296 orders) — the analysis really starts in January 2017.
* **Delivery time is measured to the customer**, so it includes the last mile and failed
  attempts; carrier performance cannot be separated from seller handling.
* **Reviews are voluntary and skewed** (57.8% are five stars), so absolute levels matter less
  than the gap between on-time and late.

## 8. Power BI

`powerbi/olist-delivery-analytics.pbit` is a real Power BI template: 8 tables (FactOrder and
FactOrderItem plus a hidden staging query each, DimDate, DimCustomer, DimProduct), 5
relationships, 21 DAX measures across volume, delivery, satisfaction, freight, time
intelligence and presentation, and two report pages with 15 visuals placed and bound.

Its queries read `fact_order.csv.gz` and `fact_order_item.csv.gz` from this project's own
site (`https://olist-delivery-analytics.surge.sh/downloads/...`) and decompress them inside
Power Query, so refresh needs no local files. `powerbi/measures.dax` and
`powerbi/README.md` remain the hand-written reference for the measures and the visual
layout. `report/olist_report.pdf` is the rendered equivalent of both pages.

## 9. Files

```
src/01_load.py            download + load the 9 raw tables
src/02_clean.py           typing, delivery measures, review/payment/geo collapse
src/03_build_warehouse.py star schema build
src/04_run_analysis.py    run every query, export CSV
src/05_dashboard.py       render the two report pages
sql/01_schema.sql         two facts, six dimensions, reporting views
sql/02_analysis.sql       14 queries with their business questions
sql/results/*.csv         every result
report/olist_report.pdf, report/page*.png
powerbi/                  Power Query, DAX, build guide
```
