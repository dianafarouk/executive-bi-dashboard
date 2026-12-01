# 📊 Executive BI Dashboard

Interactive retail performance dashboard built with **Streamlit** and **Plotly**.

🔗 **Live app:** https://YOUR-APP-NAME.streamlit.app  <!-- replace after deploying -->

![Dashboard overview](screenshots/overview.png)
![Drill-down](screenshots/drilldown.png)

## Features
- 4 sidebar filters (date range, region, category, segment) with empty-state handling
- 5 KPI cards with deltas vs the previous period and a margin target
- 4 interactive Plotly views: trend, comparison, relationship (discount vs margin), drill-down treemap
- Automated insight callout that rewrites itself as filters change
- Download the filtered data as CSV

## Dataset
Superstore-style retail orders (`data/superstore.csv`): order date, segment, region, category, sub-category, sales, quantity, discount, profit.

## Run locally
```bash
python -m venv .venv
.venv\Scripts\Activate.ps1        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Business recommendations
<!-- Update these numbers from YOUR dashboard after loading your final dataset -->
1. **Fix or reprice Tables.** It is the only sub-category losing money and the main drag on overall margin. Review supplier cost and stop deep discounts on it.
2. **Cap discounts at 20-30%.** Orders discounted 30%+ run at a far lower margin than average. Require approval above that threshold.
3. **Double down on high-margin lines** (Copiers, Paper, Labels, Binders) in the strongest region with bundles and promotions.

## Project structure
```
app.py                 # Streamlit app
data/superstore.csv    # dataset
.streamlit/config.toml # custom theme
requirements.txt
```
