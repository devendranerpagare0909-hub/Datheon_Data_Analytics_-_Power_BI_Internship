// DimRiskSegment: create a blank query with this name in Power BI Desktop.
// Create a Text parameter named DataFolder pointing to this project's powerbi/data folder.
let
    Source = Csv.Document(File.Contents(DataFolder & "\DimRiskSegment.csv"), [Delimiter=",", Columns=6, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"SegmentKey", type text},
        {"Segment", type text},
        {"SegmentType", type text},
        {"Definition", type text},
        {"Priority", type text},
        {"SortOrder", Int64.Type}
    }, "en-US")
in
    Typed
