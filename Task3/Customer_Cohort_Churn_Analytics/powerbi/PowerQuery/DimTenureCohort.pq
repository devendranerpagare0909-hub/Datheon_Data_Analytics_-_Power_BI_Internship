// DimTenureCohort: create a blank query with this name in Power BI Desktop.
// Create a Text parameter named DataFolder pointing to this project's powerbi/data folder.
let
    Source = Csv.Document(File.Contents(DataFolder & "\DimTenureCohort.csv"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"TenureCohortKey", Int64.Type},
        {"TenureCohort", type text},
        {"SortOrder", Int64.Type},
        {"TenureMin", Int64.Type},
        {"TenureMax", Int64.Type}
    }, "en-US")
in
    Typed
