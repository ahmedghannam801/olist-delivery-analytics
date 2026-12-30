# Power BI build guide - Olist delivery

Two pages: **Delivery performance** and **Delivery is the product**.
`report/olist_report.pdf` is the rendered output of the same measures.

No `.pbix` is in the repository: Power BI Desktop is Windows-only and this project was
built headlessly. Everything needed to rebuild it is here; about 15 minutes.

## Steps

1. Put the 9 CSVs in one folder and update the paths in the queries
   (`C:\olist\raw\...` in `StgOrders`, `StgItems`, `DimCustomer`, `DimProduct`, `DimSeller`).
2. Get data > Text/CSV for each file, then replace each generated query with the matching
   file in `queries/` (Advanced Editor > paste). Load order does not matter.
3. Create the relationships below (single direction, dimension to fact).
4. Mark `DimDate` as the date table (`Date` column).
5. Load `../lending-club-credit-risk/powerbi/theme.json` or build your own palette.
6. Paste `measures.dax` into a `_Measures` table.

## Relationships

| From | To | Column | Cardinality |
|---|---|---|---|
| DimCustomer[CustomerKey] | FactOrder[CustomerKey] | one row per order's customer | 1:* |
| DimDate[DateKey] | FactOrder[DateKey] | purchase date | 1:* |
| DimDate[DateKey] | FactOrderItem[DateKey] | purchase date | 1:* |
| DimProduct[ProductKey] | FactOrderItem[ProductKey] | product | 1:* |
| DimSeller[SellerKey] | FactOrderItem[SellerKey] | seller | 1:* |
| FactOrder[order_id] | FactOrderItem[order_id] | order to lines | 1:* |

`DimCustomer` is keyed per order, not per person: the dataset has one `customer_id` per order
and a separate `customer_unique_id` for the person. Retention analysis groups on
`customer_unique_id`, which is why both columns are in the dimension.

## Page 1 - Delivery performance

| Visual | Fields |
|---|---|
| 5 cards | Orders, Order Value, Average Delivery Days, Late Rate, Average Review |
| Column | Axis DimDate[YearMonth], Values Orders |
| Line | Axis DimDate[YearMonth], Values Late Rate |
| Column | Axis FactOrder[DeliveryDays] (0-60 filter), Values Orders |
| Bar | Axis DimCustomer[customer_state], Values Late Rate, Top N 10 |
| Clustered bar | Axis DimCustomer[Region], Values Average Promised Days and Average Delivery Days |

## Page 2 - Delivery is the product

| Visual | Fields |
|---|---|
| Column | Axis FactOrder[LateFlag] (or a delivery-outcome column), Values Average Review |
| Stacked column | Axis FactOrder[ReviewScore], Values Orders, Legend late flag |
| Clustered bar | Axis lane (same state / cross state, needs a calculated column), Values Average Delivery Days |
| Table | DimProduct[Category], Orders, Item Value, Average Review, Late Rate (top 10 by Item Value) |
| Bar | Axis DimCustomer[Region], Values Freight % of Price |
| Card | Review Cost of Lateness, Late Rate vs Portfolio |
