// DimMonthlyChargeBand: create a blank query with this name in Power BI Desktop.
// Create a Text parameter named DataFolder pointing to this project's powerbi/data folder.
let
    Source = Csv.Document(File.Contents(DataFolder & "\DimMonthlyChargeBand.csv"), [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"MonthlyChargeBandKey", Int64.Type},
        {"MonthlyChargeBand", type text},
        {"SortOrder", Int64.Type},
        {"Definition", type text}
    }, "en-US")
in
    Typed
