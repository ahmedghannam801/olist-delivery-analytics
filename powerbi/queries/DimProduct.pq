// DimProduct - product with the English category and a weight band.
let
    Products = Csv.Document(File.Contents("C:\olist\raw\olist_products_dataset.csv"),
                [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    P = Table.PromoteHeaders(Products, [PromoteAllScalars = true]),
    Translation = Csv.Document(File.Contents("C:\olist\raw\product_category_name_translation.csv"),
                [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    T = Table.PromoteHeaders(Translation, [PromoteAllScalars = true]),
    Merged = Table.NestedJoin(P, {"product_category_name"}, T, {"product_category_name"}, "t", JoinKind.LeftOuter),
    Expanded = Table.ExpandTableColumn(Merged, "t", {"product_category_name_english"}, {"CategoryEN"}),
    Category = Table.AddColumn(Expanded, "Category", each
        if [CategoryEN] = null then "unknown" else [CategoryEN], type text),
    WeightBand = Table.AddColumn(Category, "WeightBand", each
        if [product_weight_g] = null then "9. unknown"
        else if [product_weight_g] < 500 then "1. <0.5kg"
        else if [product_weight_g] < 2000 then "2. 0.5-2kg"
        else if [product_weight_g] < 5000 then "3. 2-5kg"
        else if [product_weight_g] < 15000 then "4. 5-15kg"
        else "5. 15kg+", type text),
    Indexed = Table.AddIndexColumn(WeightBand, "ProductKey", 1, 1, Int64.Type),
    Final = Table.SelectColumns(Indexed, {"ProductKey", "product_id", "Category",
        "product_weight_g", "WeightBand", "product_photos_qty"})
in
    Final
