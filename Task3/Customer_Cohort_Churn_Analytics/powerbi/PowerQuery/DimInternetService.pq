// DimInternetService: create a blank query with this name in Power BI Desktop.
// Create a Text parameter named DataFolder pointing to this project's powerbi/data folder.
let
    Source = Csv.Document(File.Contents(DataFolder & "\DimInternetService.csv"), [Delimiter=",", Columns=3, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"InternetServiceKey", Int64.Type},
        {"InternetService", type text},
        {"SortOrder", Int64.Type}
    }, "en-US")
in
    Typed
