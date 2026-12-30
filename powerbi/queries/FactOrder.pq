// FactOrder - one row per order: delivery, review and payment, with keys only.
let
    Source = StgOrders,
    Customer = Table.NestedJoin(Source, {"customer_id"}, DimCustomer, {"customer_id"}, "c", JoinKind.LeftOuter),
    CustomerKey = Table.ExpandTableColumn(Customer, "c", {"CustomerKey"}, {"CustomerKey"}),
    WithDate = Table.AddColumn(CustomerKey, "Date", each DateTime.Date([order_purchase_timestamp]), type date),
    DateKey = Table.AddColumn(WithDate, "DateKey", each Date.Year([Date]) * 10000 + Date.Month([Date]) * 100 + Date.Day([Date]), Int64.Type),
    WithDateDim = Table.NestedJoin(DateKey, {"DateKey"}, DimDate, {"DateKey"}, "d", JoinKind.LeftOuter),
    DateKeyFinal = Table.ExpandTableColumn(WithDateDim, "d", {"DateKey"}, {"DateKeyDim"}),
    Final = Table.SelectColumns(DateKeyFinal,
        {"order_id", "CustomerKey", "DateKeyDim", "order_status", "DeliveryDays", "EstimateDays",
         "DelayDays", "LateFlag", "ReviewScore", "PaymentValue"}),
    Renamed = Table.RenameColumns(Final, {{"DateKeyDim", "DateKey"}})
in
    Renamed
