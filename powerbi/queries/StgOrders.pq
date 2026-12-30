// StgOrders - orders with the delivery measures every other query depends on.
// Source: the CSV files from the Kaggle dataset (olist_orders_dataset.csv,
// plus reviews and payments which are collapsed to one row per order here).
let
    Orders = Csv.Document(File.Contents("C:\olist\raw\olist_orders_dataset.csv"),
                [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    OrdersHeader = Table.PromoteHeaders(Orders, [PromoteAllScalars = true]),
    OrdersTyped = Table.TransformColumnTypes(OrdersHeader, {
        {"order_purchase_timestamp", type datetime}, {"order_approved_at", type datetime},
        {"order_delivered_carrier_date", type datetime},
        {"order_delivered_customer_date", type datetime},
        {"order_estimated_delivery_date", type datetime}}),
    Delivery = Table.AddColumn(OrdersTyped, "DeliveryDays", each
        if [order_delivered_customer_date] = null then null
        else Duration.Days([order_delivered_customer_date] - [order_purchase_timestamp]), Int64.Type),
    Estimate = Table.AddColumn(Delivery, "EstimateDays", each
        Duration.Days([order_estimated_delivery_date] - [order_purchase_timestamp]), Int64.Type),
    Delay = Table.AddColumn(Estimate, "DelayDays", each
        if [order_delivered_customer_date] = null then null
        else Duration.Days([order_delivered_customer_date] - [order_estimated_delivery_date]), Int64.Type),
    LateFlag = Table.AddColumn(Delay, "LateFlag", each
        if [DelayDays] = null then null else if [DelayDays] > 0 then 1 else 0, Int64.Type),
    // reviews: keep the latest review per order
    Reviews = Csv.Document(File.Contents("C:\olist\raw\olist_order_reviews_dataset.csv"),
                [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    ReviewsHeader = Table.PromoteHeaders(Reviews, [PromoteAllScalars = true]),
    ReviewsTyped = Table.TransformColumnTypes(ReviewsHeader, {
        {"review_score", Int64.Type}, {"review_creation_date", type datetime}}),
    ReviewsSorted = Table.Sort(ReviewsTyped, {{"order_id", Order.Ascending}, {"review_creation_date", Order.Descending}}),
    ReviewsUnique = Table.Distinct(ReviewsSorted, {"order_id"}),
    ReviewScore = Table.AddColumn(LateFlag, "ReviewScore", each
        try Record.Field(Table.SelectRows(ReviewsUnique, (r) => r[order_id] = [order_id]){0}, "review_score")
        otherwise null, Int64.Type),
    // payments: sum per order, keep the largest payment type
    Payments = Csv.Document(File.Contents("C:\olist\raw\olist_order_payments_dataset.csv"),
                [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    PaymentsHeader = Table.PromoteHeaders(Payments, [PromoteAllScalars = true]),
    PaymentsTyped = Table.TransformColumnTypes(PaymentsHeader, {
        {"payment_value", type number}, {"payment_installments", Int64.Type}}),
    PaymentValue = Table.AddColumn(ReviewScore, "PaymentValue", each
        try List.Sum(Table.Column(Table.SelectRows(PaymentsTyped, (p) => p[order_id] = [order_id]), "payment_value"))
        otherwise 0, type number),
    Final = Table.SelectColumns(PaymentValue,
        {"order_id", "customer_id", "order_status", "order_purchase_timestamp", "DeliveryDays",
         "EstimateDays", "DelayDays", "LateFlag", "ReviewScore", "PaymentValue"})
in
    Final
