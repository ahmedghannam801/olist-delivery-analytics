"""
06 - Build the Power BI template (.pbit) for the Olist project.

The queries read two gzipped CSVs hosted with this project
(https://olist-delivery-analytics.surge.sh/downloads/...) and decompress them in
Power Query, so refresh works on any machine with internet access.
"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "_pbit"))
from pbit_builder import Model, page, visual, textbox, write

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = "https://olist-delivery-analytics.surge.sh/downloads"


def loader(file, types):
    return ["let",
            f'    Url = "{BASE}/{file}",',
            "    File = Binary.Decompress(Binary.Buffer(Web.Contents(Url)), Compression.GZip),",
            "    Csv = Csv.Document(File, [Delimiter = \",\", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),",
            "    Promoted = Table.PromoteHeaders(Csv, [PromoteAllScalars = true]),",
            "    Typed = Table.TransformColumnTypes(Promoted, {" + ", ".join(f'{{"{c}", {t}}}' for c, t in types) + "})",
            "in", "    Typed"]


ORDERS = loader("fact_order.csv.gz", [
    ("order_key", "Int64.Type"), ("date_key", "Int64.Type"), ("delivery_days", "Int64.Type"),
    ("estimate_days", "Int64.Type"), ("delay_days", "Int64.Type"), ("late_flag", "Int64.Type"),
    ("review_score", "Int64.Type"), ("payment_value", "type number"), ("max_installments", "Int64.Type"),
    ("items", "Int64.Type"), ("item_value", "type number"), ("freight_value", "type number")])
ITEMS = loader("fact_order_item.csv.gz", [
    ("order_item_key", "Int64.Type"), ("order_key", "Int64.Type"), ("date_key", "Int64.Type"),
    ("price", "type number"), ("freight_value", "type number"), ("gross_value", "type number")])
DATE = ["let", "    Source = StgOrders,",
        "    Keep = Table.Distinct(Table.SelectColumns(Source, {\"date_key\"})),",
        "    Year = Table.AddColumn(Keep, \"Year\", each Number.IntegerDivide([date_key], 10000), Int64.Type),",
        "    Month = Table.AddColumn(Year, \"MonthNum\", each Number.Mod(Number.IntegerDivide([date_key], 100), 100), Int64.Type),",
        "    YM = Table.AddColumn(Month, \"YearMonth\", each Text.From([Year]) & \"-\" & Text.PadStart(Text.From([MonthNum]), 2, \"0\"), type text)",
        "in", "    YM"]
CUSTOMER = ["let", "    Source = StgOrders,",
            "    Keep = Table.Distinct(Table.SelectColumns(Source, {\"customer_state\", \"customer_region\"}))",
            "in", "    Keep"]
PRODUCT = ["let", "    Source = StgItems,",
           "    Keep = Table.Distinct(Table.SelectColumns(Source, {\"category\", \"weight_band\"}))",
           "in", "    Keep"]


def build(out_path):
    m = Model(name="OlistDelivery")
    so = m.table("StgOrders", ORDERS, hidden=True)
    for c, t in [("order_key", "int64"), ("date_key", "int64"), ("customer_state", "string"),
                 ("customer_region", "string"), ("payment_type", "string"), ("order_status", "string"),
                 ("delivery_days", "int64"), ("estimate_days", "int64"), ("delay_days", "int64"),
                 ("late_flag", "int64"), ("review_score", "int64"), ("payment_value", "double"),
                 ("max_installments", "int64"), ("items", "int64"), ("item_value", "double"),
                 ("freight_value", "double")]:
        so.column(c, t)
    si = m.table("StgItems", ITEMS, hidden=True)
    for c, t in [("order_item_key", "int64"), ("order_key", "int64"), ("date_key", "int64"),
                 ("category", "string"), ("weight_band", "string"), ("price", "double"),
                 ("freight_value", "double"), ("gross_value", "double")]:
        si.column(c, t)

    fact = m.table("FactOrder", ["let", "    Source = StgOrders,", "    Keep = Table.SelectColumns(Source,",
                                 "        {\"order_key\", \"order_id\", \"date_key\", \"customer_state\",",
                                 "         \"payment_type\", \"order_status\", \"delivery_days\", \"estimate_days\",",
                                 "         \"delay_days\", \"late_flag\", \"review_score\", \"payment_value\",",
                                 "         \"max_installments\", \"items\"})", "in", "    Keep"])
    for c, t, s in [("order_key", "int64", "none"), ("order_id", "string", "none"), ("date_key", "int64", "none"),
                    ("customer_state", "string", "none"), ("payment_type", "string", "none"),
                    ("order_status", "string", "none"), ("delivery_days", "int64", "none"),
                    ("estimate_days", "int64", "none"), ("delay_days", "int64", "none"),
                    ("late_flag", "int64", "none"), ("review_score", "int64", "none"),
                    ("payment_value", "double", "sum"), ("max_installments", "int64", "none"),
                    ("items", "int64", "sum")]:
        fact.column(c, t, hidden=c in ("order_key", "date_key", "customer_state", "payment_type"), summarize=s)

    fi = m.table("FactOrderItem", ["let", "    Source = StgItems,", "    Keep = Table.SelectColumns(Source,",
                                   "        {\"order_item_key\", \"order_key\", \"date_key\", \"category\", \"weight_band\",",
                                   "         \"price\", \"freight_value\", \"gross_value\"})", "in", "    Keep"])
    for c, t, s in [("order_item_key", "int64", "none"), ("order_key", "int64", "none"), ("date_key", "int64", "none"),
                    ("category", "string", "none"), ("weight_band", "string", "none"),
                    ("price", "double", "sum"), ("freight_value", "double", "sum"), ("gross_value", "double", "sum")]:
        fi.column(c, t, hidden=c in ("order_item_key", "order_key", "date_key"), summarize=s)

    date = m.table("DimDate", DATE)
    date.column("date_key", "int64").column("Year", "int64").column("MonthNum", "int64").column("YearMonth", "string")
    cust = m.table("DimCustomer", CUSTOMER)
    cust.column("customer_state", "string").column("customer_region", "string")
    prod = m.table("DimProduct", PRODUCT)
    prod.column("category", "string").column("weight_band", "string")

    ms = m.table("_Measures")
    ms.column("Dummy", "string", hidden=True)
    ms.measure("Orders", "COUNTROWS ( FactOrder )", "#,0", "01 Volume")
    ms.measure("Order Value", "SUM ( FactOrder[payment_value] )", "R$ #,0", "01 Volume")
    ms.measure("Average Order Value", "DIVIDE ( [Order Value], [Orders] )", "R$ #,0", "01 Volume")
    ms.measure("Items Sold", "COUNTROWS ( FactOrderItem )", "#,0", "01 Volume")
    ms.measure("Delivered Orders", "CALCULATE ( [Orders], NOT ISBLANK ( FactOrder[delivery_days] ) )", "#,0", "02 Delivery")
    ms.measure("Average Delivery Days", "AVERAGE ( FactOrder[delivery_days] )", "0.0", "02 Delivery")
    ms.measure("Late Orders", "CALCULATE ( [Orders], FactOrder[late_flag] = 1 )", "#,0", "02 Delivery")
    ms.measure("Late Rate", "DIVIDE ( [Late Orders], [Delivered Orders] )", "0.00%", "02 Delivery")
    ms.measure("Average Promised Days", "AVERAGE ( FactOrder[estimate_days] )", "0.0", "02 Delivery")
    ms.measure("Delivery Buffer Days", "[Average Promised Days] - [Average Delivery Days]", "0.0", "02 Delivery")
    ms.measure("Average Review", "AVERAGE ( FactOrder[review_score] )", "0.00", "03 Satisfaction")
    ms.measure("Low Score Orders", "CALCULATE ( [Orders], FactOrder[review_score] <= 2 )", "#,0", "03 Satisfaction")
    ms.measure("Low Score Rate", "DIVIDE ( [Low Score Orders], COUNTROWS ( FILTER ( FactOrder, NOT ISBLANK ( FactOrder[review_score] ) ) ) )", "0.0%", "03 Satisfaction")
    ms.measure("Review On Time", "CALCULATE ( [Average Review], FactOrder[late_flag] = 0 )", "0.00", "03 Satisfaction")
    ms.measure("Review Late", "CALCULATE ( [Average Review], FactOrder[late_flag] = 1 )", "0.00", "03 Satisfaction")
    ms.measure("Review Cost of Lateness", "[Review On Time] - [Review Late]", "0.00", "03 Satisfaction")
    ms.measure("Freight Value", "SUM ( FactOrderItem[freight_value] )", "R$ #,0", "04 Freight")
    ms.measure("Item Value", "SUM ( FactOrderItem[price] )", "R$ #,0", "04 Freight")
    ms.measure("Freight % of Price", "DIVIDE ( [Freight Value], [Item Value] )", "0.0%", "04 Freight")
    ms.measure("Orders YoY %", "VAR cur = [Orders] VAR py = CALCULATE ( [Orders], SAMEPERIODLASTYEAR ( DimDate[YearMonth] ) ) RETURN DIVIDE ( cur - py, py )", "0.0%", "05 Time")
    ms.measure("KPI Late Rate", "FORMAT ( [Late Rate], \"0.0%\" )", None, "06 Presentation")

    m.relationship("FactOrderItem", "order_key", "FactOrder", "order_key")
    m.relationship("FactOrder", "date_key", "DimDate", "date_key")
    m.relationship("FactOrderItem", "date_key", "DimDate", "date_key")
    m.relationship("FactOrder", "customer_state", "DimCustomer", "customer_state")
    m.relationship("FactOrderItem", "category", "DimProduct", "category")

    p1 = page("Delivery performance", [
        textbox("t1", 20, 16, 900, 50, "Olist delivery performance, 2016-2018", size="20pt", bold=True),
        textbox("t2", 20, 66, 900, 30,
                "Source: Olist Brazilian e-commerce public dataset (Kaggle, publisher olistbr). 99,441 orders.",
                size="9pt", color="#6B7280"),
        visual("card", "v1", 20, 110, 240, 110, "_Measures", values=[("Orders", True, None)], title="Orders"),
        visual("card", "v2", 275, 110, 240, 110, "_Measures", values=[("Order Value", True, None)], title="Order value"),
        visual("card", "v3", 530, 110, 240, 110, "_Measures", values=[("Late Rate", True, None)], title="Late rate"),
        visual("card", "v4", 785, 110, 240, 110, "_Measures", values=[("Average Review", True, None)], title="Average review"),
        visual("clusteredColumnChart", "v5", 20, 240, 620, 220, "DimDate",
               category=[("YearMonth", False, None)], values=[("Orders", True, None)], title="Orders by month"),
        visual("lineChart", "v6", 650, 240, 610, 220, "DimDate",
               category=[("YearMonth", False, None)], values=[("Late Rate", True, None)], title="Late rate by month"),
        visual("clusteredColumnChart", "v7", 20, 470, 620, 220, "DimCustomer",
               category=[("customer_state", False, None)], values=[("Late Rate", True, None)], title="Late rate by state"),
        visual("clusteredColumnChart", "v8", 650, 470, 610, 220, "DimProduct",
               category=[("category", False, None)], values=[("Freight % of Price", True, None)], title="Freight % of price by category"),
    ])
    p2 = page("Satisfaction", [
        textbox("t3", 20, 16, 900, 50, "Delivery is the product", size="20pt", bold=True),
        visual("clusteredColumnChart", "v9", 20, 90, 620, 280, "FactOrder",
               category=[("late_flag", False, None)], values=[("Average Review", True, None)], title="Average review: late vs on time"),
        visual("clusteredColumnChart", "v10", 650, 90, 610, 280, "FactOrder",
               category=[("review_score", False, None)], values=[("Orders", True, None)], title="Review distribution"),
        visual("clusteredColumnChart", "v11", 20, 390, 620, 280, "DimProduct",
               category=[("weight_band", False, None)], values=[("Freight % of Price", True, None)], title="Freight % of price by weight"),
        visual("tableEx", "v12", 650, 390, 610, 280, "DimProduct",
               category=[("category", False, None)],
               values=[("Orders", True, None), ("Average Review", True, None), ("Late Rate", True, None)],
               title="Category detail"),
    ])
    return write(out_path, m, [p1, p2],
                 description="Olist delivery and satisfaction analysis. Refresh reads the gzipped CSVs hosted with this project.")


if __name__ == "__main__":
    p = build(ROOT / "powerbi" / "olist-delivery-analytics.pbit")
    print("written", p, p.stat().st_size, "bytes")
