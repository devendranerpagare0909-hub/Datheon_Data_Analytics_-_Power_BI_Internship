# DAX measures — Customer Cohort & Churn Analytics

Create each measure in `FactCustomers` (Modeling > New measure). DAX returns rates as 0–1; format them as percentages with 2 decimals. Do not multiply by 100 in the rate measures. The `Segment Lift vs Overall (pp)` measure is explicitly in percentage points.

## Validation baseline

- Total Customers: 7,043
- Churned Customers: 1,869
- Retained Customers: 5,174
- Churn Rate: 26.54%
- Retention Rate: 73.46%

## Measures

### Total Customers

One row per valid customer; all active filters are respected.

**Format:** Whole number

```dax
Total Customers =
COUNTROWS(FactCustomers)
```

### Churned Customers

Churn = Yes (flag 1).

**Format:** Whole number

```dax
Churned Customers =
SUM(FactCustomers[ChurnFlag])
```

### Retained Customers

Churn = No (flag 1).

**Format:** Whole number

```dax
Retained Customers =
SUM(FactCustomers[RetainedFlag])
```

### Churn Rate

Returns 0–1; format as percent. Blank when denominator is zero.

**Format:** Percentage, 2 decimals

```dax
Churn Rate =
DIVIDE([Churned Customers], [Total Customers])
```

### Retention Rate

Returns 0–1; format as percent.

**Format:** Percentage, 2 decimals

```dax
Retention Rate =
DIVIDE([Retained Customers], [Total Customers])
```

### Customer ID Count

Audit measure; must equal Total Customers in this dataset.

**Format:** Whole number

```dax
Customer ID Count =
DISTINCTCOUNT(FactCustomers[CustomerID])
```

### Overall Baseline Churn Rate

Global baseline; ignores all dimension and fact filters for comparison.

**Format:** Percentage, 2 decimals

```dax
Overall Baseline Churn Rate =
CALCULATE(
    [Churn Rate],
    REMOVEFILTERS(DimContract), REMOVEFILTERS(DimPaymentMethod), REMOVEFILTERS(DimInternetService), REMOVEFILTERS(DimTechSupport), REMOVEFILTERS(DimTenureCohort), REMOVEFILTERS(DimMonthlyChargeBand), REMOVEFILTERS(DimGender), REMOVEFILTERS(DimSeniorCitizen), REMOVEFILTERS(DimChurn),
    REMOVEFILTERS(FactCustomers)
)
```

### Cohort Retention Rate

Alias for matrix values; denominator is the current cohort/cell context.

**Format:** Percentage, 2 decimals

```dax
Cohort Retention Rate =
[Retention Rate]
```

### Average Monthly Charges

Current monthly charges; currency not specified in the source.

**Format:** Decimal, 2 places

```dax
Average Monthly Charges =
AVERAGE(FactCustomers[MonthlyCharges])
```

### Total Billed Charges

Includes 11 zero-tenure imputations flagged in the fact table.

**Format:** Decimal, 2 places

```dax
Total Billed Charges =
SUM(FactCustomers[TotalCharges])
```

### Average Risk Flags

Descriptive flag count; not a predictive model.

**Format:** Decimal, 2 places

```dax
Average Risk Flags =
AVERAGE(FactCustomers[RiskFlagCount])
```

### High Risk Customers (4+)

Unique customers with at least four of six flags.

**Format:** Whole number

```dax
High Risk Customers (4+) =
CALCULATE([Total Customers], FactCustomers[RiskFlagCount] >= 4)
```

### High Risk Churned (4+)

Churned customers with at least four flags.

**Format:** Whole number

```dax
High Risk Churned (4+) =
CALCULATE([Churned Customers], FactCustomers[RiskFlagCount] >= 4)
```

### High Risk Churn Rate (4+)

Churn rate within the 4+ flag group.

**Format:** Percentage, 2 decimals

```dax
High Risk Churn Rate (4+) =
DIVIDE([High Risk Churned (4+)], [High Risk Customers (4+)])
```

### Segment Customers

Disconnected DimRiskSegment axis; respects common dimension filters.

**Format:** Whole number

```dax
Segment Customers =
VAR SegmentKey = SELECTEDVALUE(DimRiskSegment[SegmentKey])
RETURN
SWITCH(
    SegmentKey,
    "FIBER", CALCULATE([Total Customers], FactCustomers[FiberOpticFlag] = 1),
    "NO_SUPPORT", CALCULATE([Total Customers], FactCustomers[NoTechSupportFlag] = 1),
    "MTM", CALCULATE([Total Customers], FactCustomers[MonthToMonthFlag] = 1),
    "HIGH_MONTHLY", CALCULATE([Total Customers], FactCustomers[HighMonthlyChargesFlag] = 1),
    "SHORT", CALCULATE([Total Customers], FactCustomers[ShortTenureFlag] = 1),
    "ECHECK", CALCULATE([Total Customers], FactCustomers[ElectronicCheckFlag] = 1),
    "MTM_ECHECK_SHORT", CALCULATE([Total Customers], FactCustomers[MonthToMonthFlag] = 1, FactCustomers[ElectronicCheckFlag] = 1, FactCustomers[ShortTenureFlag] = 1),
    "FIBER_NO_SUPPORT", CALCULATE([Total Customers], FactCustomers[FiberOpticFlag] = 1, FactCustomers[NoTechSupportFlag] = 1),
    "FOUR_PLUS", CALCULATE([Total Customers], FactCustomers[RiskFlagCount] >= 4),
    "FIBER_SHORT", CALCULATE([Total Customers], FactCustomers[FiberOpticFlag] = 1, FactCustomers[ShortTenureFlag] = 1),
    BLANK()
)
```

### Segment Churned

Disconnected DimRiskSegment axis; respects common dimension filters.

**Format:** Whole number

```dax
Segment Churned =
VAR SegmentKey = SELECTEDVALUE(DimRiskSegment[SegmentKey])
RETURN
SWITCH(
    SegmentKey,
    "FIBER", CALCULATE([Churned Customers], FactCustomers[FiberOpticFlag] = 1),
    "NO_SUPPORT", CALCULATE([Churned Customers], FactCustomers[NoTechSupportFlag] = 1),
    "MTM", CALCULATE([Churned Customers], FactCustomers[MonthToMonthFlag] = 1),
    "HIGH_MONTHLY", CALCULATE([Churned Customers], FactCustomers[HighMonthlyChargesFlag] = 1),
    "SHORT", CALCULATE([Churned Customers], FactCustomers[ShortTenureFlag] = 1),
    "ECHECK", CALCULATE([Churned Customers], FactCustomers[ElectronicCheckFlag] = 1),
    "MTM_ECHECK_SHORT", CALCULATE([Churned Customers], FactCustomers[MonthToMonthFlag] = 1, FactCustomers[ElectronicCheckFlag] = 1, FactCustomers[ShortTenureFlag] = 1),
    "FIBER_NO_SUPPORT", CALCULATE([Churned Customers], FactCustomers[FiberOpticFlag] = 1, FactCustomers[NoTechSupportFlag] = 1),
    "FOUR_PLUS", CALCULATE([Churned Customers], FactCustomers[RiskFlagCount] >= 4),
    "FIBER_SHORT", CALCULATE([Churned Customers], FactCustomers[FiberOpticFlag] = 1, FactCustomers[ShortTenureFlag] = 1),
    BLANK()
)
```

### Segment Retained

Disconnected DimRiskSegment axis; respects common dimension filters.

**Format:** Whole number

```dax
Segment Retained =
VAR SegmentKey = SELECTEDVALUE(DimRiskSegment[SegmentKey])
RETURN
SWITCH(
    SegmentKey,
    "FIBER", CALCULATE([Retained Customers], FactCustomers[FiberOpticFlag] = 1),
    "NO_SUPPORT", CALCULATE([Retained Customers], FactCustomers[NoTechSupportFlag] = 1),
    "MTM", CALCULATE([Retained Customers], FactCustomers[MonthToMonthFlag] = 1),
    "HIGH_MONTHLY", CALCULATE([Retained Customers], FactCustomers[HighMonthlyChargesFlag] = 1),
    "SHORT", CALCULATE([Retained Customers], FactCustomers[ShortTenureFlag] = 1),
    "ECHECK", CALCULATE([Retained Customers], FactCustomers[ElectronicCheckFlag] = 1),
    "MTM_ECHECK_SHORT", CALCULATE([Retained Customers], FactCustomers[MonthToMonthFlag] = 1, FactCustomers[ElectronicCheckFlag] = 1, FactCustomers[ShortTenureFlag] = 1),
    "FIBER_NO_SUPPORT", CALCULATE([Retained Customers], FactCustomers[FiberOpticFlag] = 1, FactCustomers[NoTechSupportFlag] = 1),
    "FOUR_PLUS", CALCULATE([Retained Customers], FactCustomers[RiskFlagCount] >= 4),
    "FIBER_SHORT", CALCULATE([Retained Customers], FactCustomers[FiberOpticFlag] = 1, FactCustomers[ShortTenureFlag] = 1),
    BLANK()
)
```

### Segment Churn Rate

Returns blank when no segment is selected by visual context.

**Format:** Percentage, 2 decimals

```dax
Segment Churn Rate =
DIVIDE([Segment Churned], [Segment Customers])
```

### Segment Retention Rate

Retention within the selected segment.

**Format:** Percentage, 2 decimals

```dax
Segment Retention Rate =
DIVIDE([Segment Retained], [Segment Customers])
```

### Segment Lift vs Overall (pp)

Percentage-point difference vs global baseline; not a relative percent lift.

**Format:** Decimal, 2 places

```dax
Segment Lift vs Overall (pp) =
IF(
    ISBLANK([Segment Churn Rate]),
    BLANK(),
    ([Segment Churn Rate] - [Overall Baseline Churn Rate]) * 100
)
```

## Segment logic

`DimRiskSegment` is disconnected. Use its `Segment` field as a chart axis, not as a global slicer. The segment measures switch on `SELECTEDVALUE(DimRiskSegment[SegmentKey])`, and each branch applies flags to the fact table while preserving the active dimension filters. No segment selection means blank; this is intentional for totals. Individual flags overlap; never sum their customer counts. The 4+ flag group is unique and non-overlapping at the customer level.

## Power BI status

Power BI Desktop is not available in this Linux environment. DAX syntax and model artifacts were prepared and structurally checked, but were not executed in Desktop. Validate all values with `validation_checks.csv` after import.