// StgItems - one row per order line, with the product and seller keys attached later.
let
    Items = Csv.Document(File.Contents("C:\olist\raw\olist_order_items_dataset.csv"),
                [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Header = Table.PromoteHeaders(Items, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Header, {
        {"order_item_id", Int64.Type}, {"price", type number}, {"freight_value", type number},
        {"shipping_limit_date", type datetime}}),
    Gross = Table.AddColumn(Typed, "GrossValue", each [price] + [freight_value], type number)
in
    Gross
