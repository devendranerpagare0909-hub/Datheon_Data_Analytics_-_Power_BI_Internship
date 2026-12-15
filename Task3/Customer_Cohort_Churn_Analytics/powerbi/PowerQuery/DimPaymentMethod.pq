// DimPaymentMethod: create a blank query with this name in Power BI Desktop.
// Create a Text parameter named DataFolder pointing to this project's powerbi/data folder.
let
    Source = Csv.Document(File.Contents(DataFolder & "\DimPaymentMethod.csv"), [Delimiter=",", Columns=3, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"PaymentMethodKey", Int64.Type},
        {"PaymentMethod", type text},
        {"SortOrder", Int64.Type}
    }, "en-US")
in
    Typed
