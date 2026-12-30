// DimDate - one row per purchase date.
let
    Source = StgOrders,
    Dates = Table.Distinct(Table.SelectColumns(Source, {"order_purchase_timestamp"})),
    WithDate = Table.AddColumn(Dates, "Date", each DateTime.Date([order_purchase_timestamp]), type date),
    Key = Table.AddColumn(WithDate, "DateKey", each Date.Year([Date]) * 10000 + Date.Month([Date]) * 100 + Date.Day([Date]), Int64.Type),
    Year = Table.AddColumn(Key, "Year", each Date.Year([Date]), Int64.Type),
    Quarter = Table.AddColumn(Year, "Quarter", each Date.QuarterOfYear([Date]), Int64.Type),
    MonthNum = Table.AddColumn(Quarter, "MonthNum", each Date.Month([Date]), Int64.Type),
    YearMonth = Table.AddColumn(MonthNum, "YearMonth", each Text.From([Year]) & "-" & Text.PadStart(Text.From([MonthNum]), 2, "0"), type text),
    MonthName = Table.AddColumn(YearMonth, "MonthName", each Date.ToText([Date], "MMM", "en-US"), type text),
    Weekday = Table.AddColumn(MonthName, "WeekdayNum", each Date.DayOfWeek([Date], Day.Monday), Int64.Type),
    Weekend = Table.AddColumn(Weekday, "IsWeekend", each if [WeekdayNum] >= 5 then 1 else 0, Int64.Type),
    Final = Table.SelectColumns(Weekend, {"DateKey", "Date", "Year", "Quarter", "MonthNum", "YearMonth", "MonthName", "WeekdayNum", "IsWeekend"})
in
    Final
