// FactCustomers: create a blank query with this name in Power BI Desktop.
// Create a Text parameter named DataFolder pointing to this project's powerbi/data folder.
let
    Source = Csv.Document(File.Contents(DataFolder & "\FactCustomers.csv"), [Delimiter=",", Columns=35, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"CustomerID", type text},
        {"ContractKey", Int64.Type},
        {"PaymentMethodKey", Int64.Type},
        {"InternetServiceKey", Int64.Type},
        {"TechSupportKey", Int64.Type},
        {"TenureCohortKey", Int64.Type},
        {"MonthlyChargeBandKey", Int64.Type},
        {"GenderKey", Int64.Type},
        {"SeniorCitizenKey", Int64.Type},
        {"ChurnKey", Int64.Type},
        {"tenure", Int64.Type},
        {"MonthlyCharges", type number},
        {"TotalCharges", type number},
        {"TotalChargesWasBlank", Int64.Type},
        {"ChurnFlag", Int64.Type},
        {"RetainedFlag", Int64.Type},
        {"FiberOpticFlag", Int64.Type},
        {"NoTechSupportFlag", Int64.Type},
        {"MonthToMonthFlag", Int64.Type},
        {"HighMonthlyChargesFlag", Int64.Type},
        {"ShortTenureFlag", Int64.Type},
        {"ElectronicCheckFlag", Int64.Type},
        {"RiskFlagCount", Int64.Type},
        {"RiskTier", type text},
        {"RiskTierOrder", Int64.Type},
        {"Partner", type text},
        {"Dependents", type text},
        {"PhoneService", type text},
        {"MultipleLines", type text},
        {"OnlineSecurity", type text},
        {"OnlineBackup", type text},
        {"DeviceProtection", type text},
        {"StreamingTV", type text},
        {"StreamingMovies", type text},
        {"PaperlessBilling", type text}
    }, "en-US")
in
    Typed
