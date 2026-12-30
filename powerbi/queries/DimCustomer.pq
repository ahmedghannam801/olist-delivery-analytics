// DimCustomer - customer id (one per order) plus the unique customer behind it.
let
    Source = Csv.Document(File.Contents("C:\olist\raw\olist_customers_dataset.csv"),
                [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Header = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Region = Table.AddColumn(Header, "Region", each
        if List.Contains({"SP","RJ","MG","ES"}, [customer_state]) then "Southeast"
        else if List.Contains({"PR","SC","RS"}, [customer_state]) then "South"
        else if List.Contains({"BA","SE","AL","PE","PB","RN","CE","PI","MA"}, [customer_state]) then "Northeast"
        else if List.Contains({"MT","MS","GO","DF","TO","RO","AC","AM","AP","RR","PA"}, [customer_state]) then "North/Central-West"
        else "Other", type text),
    Indexed = Table.AddIndexColumn(Region, "CustomerKey", 1, 1, Int64.Type),
    Final = Table.SelectColumns(Indexed, {"CustomerKey", "customer_id", "customer_unique_id",
        "customer_zip_code_prefix", "customer_city", "customer_state", "Region"})
in
    Final
