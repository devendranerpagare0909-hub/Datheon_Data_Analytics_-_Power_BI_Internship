# Strategic Customer Retention Recommendations

## DATHON Internship — Task 3

These recommendations are evidence-linked to the uploaded Telco dataset. They are hypotheses for controlled retention pilots, not causal claims.

| Priority | Finding | Evidence | Recommended action | Measure |
| --- | --- | --- | --- | --- |
| P1 | Early-tenure customers need immediate attention | 0–12 months: 1,037/2,186 churned (47.44%); 61–72 months: 93/1,407 (6.61%). | Run a 30/60/90-day onboarding and proactive outreach pilot for short-tenure customers; track cohort-level churn and opt-outs. | Pilot vs control churn; 90-day engagement |
| P1 | Month-to-month is the highest-churn contract | Month-to-month: 42.71% (1,655/3,875); two-year: 2.83% (48/1,695). Month-to-month accounts for 88.55% of churned customers. | Offer transparent one-/two-year migration incentives and renewal reminders; test economics and avoid coercive lock-in. | Contract migration, churn lift, incentive margin |
| P1 | Electronic check is associated with higher churn | Electronic check: 45.29% (1,071/2,365); 57.30% of all churned customers used it. | Audit failed-payment journeys; offer opt-in autopay and clear reminders, then A/B test the experience. Do not infer payment method causes churn. | Payment failure rate, autopay adoption, churn |
| P1 | Explicit lack of Tech Support is a risk signal | TechSupport = No: 41.64% (1,446/3,473); Yes: 15.17% (310/2,044). 'No internet service' is excluded from this comparison. | Offer proactive support and a support trial to eligible internet customers; prioritize fiber customers without support and monitor service quality. | Support adoption, repeat contacts, churn |
| P1 | Fiber optic churn is elevated, especially early | Fiber optic: 41.89% (1,297/3,096); fiber + 0–12 months: 69.88% (645/923). | Audit fiber activation, reliability and early-life support; pilot a service-quality check-in for new fiber customers. | Activation issues, support resolution, churn |
| P1 | Overlapping flags concentrate churn risk | Month-to-month + electronic check + 0–12 months: 63.10% (602/954); 4+ flags: 56.79% (1,183/2,083). | Prioritize the intersection for a targeted save campaign; deduplicate customers across flags and cap outreach frequency. | Unique reach, response, pilot churn lift |
| P3 | High monthly charges warrant value review | MonthlyCharges >= Q3 (89.85): 32.75% (580/1,771), +6.21 percentage points vs baseline. | Review plan value and service experience for high-charge customers; test personalized offers without assuming price alone causes churn. | Offer response, churn, margin |

## 90-day action plan

1. **Days 1–14:** validate eligibility, deduplicate customer IDs, define holdout/control groups and outreach caps.
2. **Days 15–45:** pilot early-tenure onboarding, contract migration, payment experience and fiber/support interventions.
3. **Days 46–90:** compare churn, engagement, opt-outs and incentive margin versus control; scale only if lift and economics are acceptable.

## Guardrails

- Segment flags overlap; never add segment customer counts together.
- High monthly charges means MonthlyCharges >= the fixed full-dataset Q3; ties are included.
- Explicit `TechSupport = No` excludes `No internet service`.
- No causal effect, revenue saving or forecast is claimed.
