# Corporate Financial & Margin Performance Dashboard

**DATHON Internship · Task 04** &nbsp;|&nbsp; Power BI Desktop project (PBIP) · six report pages · 2013–2014

The project models the historical income statement, compares actual net sales with **user-configured targets**, and recalculates revenue, cost and margin under **simulated assumptions**. The supplied file is the only historical source.

**Delivery status:** This is an editable Power BI **project**, not a `.pbix`. Windows Power BI Desktop was not available in the build environment. The report, semantic model, Power Query scripts, DAX, input workbooks, control tests and offline dashboard are included. Refreshing the project, running DAX in the engine, checking the native rendering and saving the PBIX are the remaining Desktop steps.

**Source status:** The attachment was `financial_sample.csv`, not an original Excel workbook. [The unmodified upload](Data/financial_sample.csv) contains the expected 700 records and 16 columns. [The included Sheet1 workbook](Data/financial_sample.xlsx) was reconstructed from that CSV. It is not a separately supplied original. The match to the upload has been verified; equivalence to an unprovided original workbook cannot be certified. If an evaluator requires that exact original, obtain it, compare it and point `ActualsPath` at it before submitting.

## Start here

| Goal | Open |
|---|---|
| Explore the working report without Desktop | [Preview/Dashboard.html](Preview/Dashboard.html) — open in a modern browser. All historical data, code and fonts are local. |
| Review or present the six pages | [Preview/Report_Pages.pdf](Preview/Report_Pages.pdf) — export of the **companion**, not a Power BI screenshot. Page 03 shows a labeled 5% test budget; page 05 shows a simulation. Neither is prefilled in the native project. |
| Get the technical walkthrough & financial interpretation | [Docs/PBIX_and_Review_Guide.pdf](Docs/PBIX_and_Review_Guide.pdf) — eight pages, including the acceptance tests. |
| Build the native file | Open `Corporate_Financial_Margin_Performance_Dashboard.pbip` **in the extracted folder** and follow the steps below. |
| Check or reuse the actuals | [Financials_Clean.xlsx](Data/Financials_Clean.xlsx) with reconciliation formulas and grouped snapshots, or [clean CSV](Data/Financials_Clean.csv). |
| Enter targets | [Budget_Input.xlsx](Data/Budget_Input.xlsx) or [Budget_Input.csv](Data/Budget_Input.csv). Both start empty. |

## Save the real PBIX on Windows

1. **Extract the whole ZIP** to a short, local path such as `C:\BI\Task4`. The `.pbip`, `Finance.Report/` and `Finance.SemanticModel/` must stay beside one another. Do not open an individual JSON, TMDL or PBIP from inside the archive.
2. Use a **current 64-bit Power BI Desktop for Windows**, not the browser service or the Report Server edition. If your version exposes preview switches, enable Power BI Projects (`.pbip`), TMDL and the enhanced report format (PBIR) under **File → Options and settings → Options → Preview features**, then restart. If an option is already standard, it may not appear.
3. Open **`Corporate_Financial_Margin_Performance_Dashboard.pbip`**. The shortcut references `Finance.Report/definition.pbir`, which in turn references `../Finance.SemanticModel`. The project ships without a local Desktop cache.
4. **Home → Refresh.** The initial `ActualsPath` value is the text `Embedded`; it reads an embedded copy of the reconstructed Sheet1 via `Excel.Workbook`. `BudgetPath` starts at the text `None`. Those defaults need no external paths. If prompted for a parameter, use those exact values, without additional quotes. To use an external file, see the next section. Apply pending changes and refresh all queries.
5. Under **Transform data**, check `SourceAudit`: 700 rows, 53 missing band labels, 0 duplicates, 0 missing required fields and 0 date, gross, net and profit exceptions. Close & Apply. In **Model view**, check the 10 active single-direction relationships. `DimDate` is the date table with a unique `Date` key. If the mark is missing after a manual rebuild, use **Table tools → Mark as date table → Date**.
6. In **DAX Query View → New query**, paste [QA/Desktop_Checks.dax](QA/Desktop_Checks.dax) and run the queries. Inspect the first control row and the matched months. The base controls below are independent of slicer selections in report view. Test the six native pages, sliders, navigation and cross-filtering. **Ctrl+click** action buttons while editing. Use a product data point → **right-click → Drill through → 06 Detailed financial report**, then the Back button.
7. **File → Save As → Browse this device** (or **Save a copy** where applicable). Select **Power BI Desktop file (`*.pbix`)** and name it exactly:

   **`Corporate_Financial_Margin_Performance_Dashboard.pbix`**

   Close and reopen that PBIX. Verify the totals again and ensure the intended targets and neutral slider selections are saved. Renaming a `.pbip`, `.zip`, or HTML file is not conversion.

If opening fails, update Desktop, extract all nested files and check the project paths before editing anything. See [Docs/Rebuild.md](Docs/Rebuild.md) for the complete manual assembly route, including visual roles, filters, relationships and parameter settings.

## Source and refresh parameters

Change parameters with **Home → Transform data → Edit parameters**, or **Manage Parameters** in the Power Query editor. Use the full path including the filename. Changing a parameter **replaces** its input; it does not append files.

| Parameter | Default | Other accepted input |
|---|---|---|
| `ActualsPath` | `Embedded` | `C:\BI\Task4\Data\financial_sample.csv` for the exact upload, or the full path of an `.xlsx` with `Sheet1`. Choose one. |
| `BudgetPath` | `None` | Full path to `Budget_Input.xlsx` (named tables `BudgetInput` and `BudgetConfig`) or a compatible budget CSV, including the offline export. |

The actuals query expects this assignment's 700-row, 16-column schema. It fails explicitly on missing columns, bad dates, missing required values, an unexpected record count or broken identities. It does not drop losses or remove repeated transactions. It counts exact duplicates before the technical row index. All six half-cent rows are preserved at fixed-decimal precision. The original CSV remains byte-for-byte intact. The dollar sign is a reporting convention, not a currency conversion. No actuals prior to September 2013 exist.

To compare an independently obtained workbook, use Python 3.10+ and `openpyxl` from the project root. These checks are optional for Desktop operation. `--original` compares all 16 normalized values, including repeated-row multiplicity, without depending on row order.

```powershell
py -m pip install openpyxl
py QA\verify.py
py QA\verify.py --original "C:\Source\financial_sample.xlsx"
py QA\verify.py --budget "C:\BI\Task4\Data\Budget_Input.xlsx"
```

For a genuine workbook that differs, **investigate the differences**; do not combine the sources. Use Desktop's appropriate privacy settings for your files and refresh. Keep the default embedded source if the CSV is the only available evidence and disclose that fact.

## Financial controls

| Metric | All records | Meaning |
|---|---:|---|
| Units | 1,125,806 | Fractional units retained |
| Gross sales | $127,931,598.50 | Sum of recorded gross sales |
| Discounts | $9,205,248.24 | Deduct once from gross |
| Net sales | **$118,726,350.26** | Sum of `Sales`; equals gross − discounts |
| COGS | $101,832,648.00 | Recorded cost, not manufacturing price × units |
| Profit | **$16,893,702.26** | Sum of `Profit`; equals net sales − COGS |
| Gross profit margin | **14.229109%** | Profit / net sales |
| COGS ratio | 85.770891% | COGS / net sales |
| Discount ratio | 7.195445% | Discounts / gross sales |

- **2013** includes only September–December: 175 records; sales $26,415,255.51; profit $3,878,464.51. **2014** includes 12 months: 525 records; sales $92,311,094.75; profit $13,015,237.75. Matched September–December sales increased **36.88%** and profit **40.15%**. Do not compare the two entire years as equal periods.
- **Enterprise** lost $614,545.625 (−3.13% margin). Its $842,760 gross contribution before discounts was less than discounts of $1,457,305.625. All 58 loss-making records were in this segment. At constant volume and cost, break-even discount was 4.00% versus 6.92% realized. Review discount approval and pricing; this is not a causal estimate of demand.
- **Government** earned 67.41% of profit. **Paseo** led product profit at $4,797,437.95. The United States had the most net sales ($25,029,830.165); France earned the most profit ($3,781,020.78). Third decimal places reflect real half-cent data, not calculation mistakes.

## Configure a plan without fabricating a budget

- The original source contains **neither a confirmed budget nor a manufacturing cost-center ID**. Nothing is silently assigned a target or mapped to a fictional plant. Manufacturing analysis compares unit-weighted manufacturing price with recorded COGS per unit. A future cost-center dimension requires genuine actual and planning keys and an approved allocation rule.
- Planning grain is **month start × country × product × segment × discount band**. 700 source rows produce **688** unique keys. Repeated keys share one target. All five shared dimensions filter both facts. A new unobserved key is rejected, not silently dropped. No target is repeated at transaction level.
- **Excel:** Enter a nonnegative amount in `Targets!F6:F693`. Leave unplanned keys blank. Optionally enter an explicit uplift such as `5%` in `Setup!A6`. Manual amounts, including zero, override the uplift. Nonzero uplifts round each key to cents, away from zero at ties; `0%` preserves source precision. A blank setup and blank manual cells mean **no plan**. `Reference sales` is read-only context, ignored on import. Save and set `BudgetPath`, apply, and refresh. Desktop reads the workbook; it does not write back to Excel.
- **Offline:** In `Dashboard.html`, filter first, then choose **Budget → Edit targets**. Enter an amount per key, allocate an overall total in proportion to sales (largest remainders keep the cent total exact), or enter a change over actuals. Save. Repeat for other markets or products. Export the target CSV to persist all keys and point the Desktop `BudgetPath` at that file. Storage depends on the browser; downloads and printing may require opening the downloaded HTML locally. There is **no automatic sync** between the preview and Desktop.
- **Coverage:** `Entered Budget` counts existing amounts; `Planned Keys / Planning Keys` is coverage. `Budget Sales`, variance and achievement require every observed key **in the active slice** to have a target. A complete product can show results while the company remains partial. An explicitly zero budget allows a dollar variance and uses the requested 0% fallback for both rates; this is not an economically meaningful percentage.
- **Formulas:** variance = actual net sales − budget; variance % = `DIVIDE(variance, budget, 0)`; achievement % = `DIVIDE(actual, budget, 0)`. Power BI's percentage format scales these decimal results once. Green means favorable; red means unfavorable. The `5%` example yields $124,662,668.19 budget and −$5,936,317.93 variance. It is an illustration, not supplied history.

## Forecast assumptions

All four disconnected numeric inputs use integer steps of 1 and default to zero. Their DAX measures scale selected integers by 1/100. The model applies a **counterfactual to the selected observed periods**, not an invented time series. Forecasts are never appended to the fact or used as actuals.

| Control | Range | Effect |
|---|---:|---|
| Sales Growth Percentage | −30% to +30% | Unit volume `v` changes revenue and COGS |
| Discount Percentage | −15 to +15 pp | Add `d` percentage points to each observed rate, clamped per row |
| Manufacturing Cost Adjustment | −25% to +25% | Unit COGS assumption `c`, not plant attribution |
| Revenue Growth Assumption | −20% to +20% | Price / mix change `p`, not a second volume assumption |

`Scale = (1+v)(1+p)`. Multiply gross by Scale. Projected discounts are `Scale × Σ max(0, min(Gᵢ, Dᵢ + d × Gᵢ))`. Net = projected gross − projected discounts. Cost = actual COGS × `(1+v)(1+c)`. Profit = projected net − projected cost. Margin and cost ratio use projected net. A separate sensitivity axis shocks unit cost by −10 to +10 pp in 2 pp steps. At zero extra shock it equals projected margin. The four input zeros reproduce actuals. Tested example `(8, 2, 4, 3)` produces net sales **$129,224,969.83**, profit **$14,846,539.59** and margin **11.49%**.

## What is inside

- `Finance.Report/definition/` — six PBIR pages, native visuals, synchronized slicers, page navigation, reset actions, tooltips, drill interactions and conditional formatting. `StaticResources` contains the navy theme.
- `Finance.SemanticModel/definition/` — Microsoft TOM-serialized TMDL, 13 tables, 10 active one-way relationships, 107 explicit measures in 10 display folders. [Model diagram](Docs/Financial_Model.svg) · [relationship keys](Logic/Relationships.csv) · [column metadata](Logic/Model_Columns.csv).
- `Logic/PowerQuery/` — 15 individual M sources, including parameters and the local workbook binary expression. The `.pq` filenames are the query names. `Logic/Model.bim` is a separate TOM export for model tools, not an additional live model.
- [Measure expressions](Logic/DAX_Measures.dax) · [dictionary with folders and formats](Logic/Measure_Dictionary.csv) · [calculated table formulas](Logic/Calculated_Tables.dax) · [visual binding inventory](Logic/Report_Visuals.csv) · [theme](Logic/DathonNavy.json).
- `QA/` — [scope and outcomes](QA/Validation.md), repeatable workbook checks, [Desktop test queries](QA/Desktop_Checks.dax), [profiling](QA/Source_Profile.csv), [row controls](QA/Row_Checks.csv), [39 control rows](QA/Control_Totals.csv), [budget cases](QA/Budget_Tests.csv), [scenario cases](QA/Scenario_Tests.csv) and file hashes. The test cases are deliberately isolated from the model.

The native layout and browser companion use the same source, financial definitions and controls but are distinct implementations. The web preview is not a renderer for the PBIR files. Final Power BI behavior must be reviewed in Desktop.
