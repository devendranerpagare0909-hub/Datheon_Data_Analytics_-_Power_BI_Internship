# Browser validation report

Real Chromium/Playwright checks against the running Dash application.

- Customer Churn Overview: route rendered; 2 Plotly chart(s); six navigation links present.
- Customer Cohort Analysis: route rendered; 1 Plotly chart(s); six navigation links present.
- Contract and Payment Analysis: route rendered; 2 Plotly chart(s); six navigation links present.
- High-Risk Customer Analysis: route rendered; 1 Plotly chart(s); six navigation links present.
- Churn Visualization: route rendered; 5 Plotly chart(s); six navigation links present.
- Business Insights and Recommendations: route rendered; 0 Plotly chart(s); six navigation links present.
- Filters: Month-to-month = 3,875 / 1,655; combined with Electronic check and 0–12 months = 954 / 602; reset restored 7,043. Selection persisted across navigation.
- Empty selection: no customers for Month-to-month + Electronic check + 49–60 months + No internet; zero counts and blank rates shown; reset recovered.
- Chart hover: native Plotly tooltip displayed the Month-to-month category.
- Downloads: PDF, Excel, cohort PNG and recommendations returned HTTP 200 with attachment headers.
- Mobile: 390 px viewport; overview and risk rendered without horizontal page overflow.
- JavaScript: zero uncaught page errors.
