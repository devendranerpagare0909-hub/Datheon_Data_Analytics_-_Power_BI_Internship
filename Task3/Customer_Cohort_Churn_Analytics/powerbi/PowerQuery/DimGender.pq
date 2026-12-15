// DimGender: create a blank query with this name in Power BI Desktop.
// Create a Text parameter named DataFolder pointing to this project's powerbi/data folder.
let
    Source = Csv.Document(File.Contents(DataFolder & "\DimGender.csv"), [Delimiter=",", Columns=3, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"GenderKey", Int64.Type},
        {"gender", type text},
        {"SortOrder", Int64.Type}
    }, "en-US")
in
    Typed
