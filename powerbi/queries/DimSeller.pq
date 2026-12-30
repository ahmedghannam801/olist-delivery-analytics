// DimSeller - seller with city and state.
let
    Source = Csv.Document(File.Contents("C:\olist\raw\olist_sellers_dataset.csv"),
                [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Header = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Indexed = Table.AddIndexColumn(Header, "SellerKey", 1, 1, Int64.Type),
    Final = Table.SelectColumns(Indexed, {"SellerKey", "seller_id", "seller_city", "seller_state"})
in
    Final
