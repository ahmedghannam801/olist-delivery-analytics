// FactOrderItem - one row per order line, joined to the order fact and the dimensions.
let
    Source = StgItems,
    WithOrder = Table.NestedJoin(Source, {"order_id"}, FactOrder, {"order_id"}, "o", JoinKind.Inner),
    OrderKey = Table.ExpandTableColumn(WithOrder, "o", {"DateKey"}, {"DateKey"}),
    WithProduct = Table.NestedJoin(OrderKey, {"product_id"}, DimProduct, {"product_id"}, "p", JoinKind.LeftOuter),
    ProductKey = Table.ExpandTableColumn(WithProduct, "p", {"ProductKey"}, {"ProductKey"}),
    WithSeller = Table.NestedJoin(ProductKey, {"seller_id"}, DimSeller, {"seller_id"}, "s", JoinKind.LeftOuter),
    SellerKey = Table.ExpandTableColumn(WithSeller, "s", {"SellerKey"}, {"SellerKey"}),
    Final = Table.SelectColumns(SellerKey,
        {"order_id", "order_item_id", "DateKey", "ProductKey", "SellerKey", "price", "freight_value", "GrossValue"})
in
    Final
