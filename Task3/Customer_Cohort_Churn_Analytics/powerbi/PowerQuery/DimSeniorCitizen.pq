// DimSeniorCitizen: create a blank query with this name in Power BI Desktop.
// Create a Text parameter named DataFolder pointing to this project's powerbi/data folder.
let
    Source = Csv.Document(File.Contents(DataFolder & "\DimSeniorCitizen.csv"), [Delimiter=",", Columns=3, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"SeniorCitizenKey", Int64.Type},
        {"SeniorCitizen", type text},
        {"SortOrder", Int64.Type}
    }, "en-US")
in
    Typed
