# SAFIC CoP Insights Platform (Streamlit)

## What this is
A lightweight CoP analytics tool that:
1) accepts the latest CoP participant workbook (.xlsx)
2) cleans + standardizes it into a small set of tables (participants, events, attendance, organizations)
3) provides dashboards for reach, engagement and data quality

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## How to use
- Open the Home page.
- Upload the workbook in the sidebar (or use the Import page).
- Explore Dashboard, Participants, Events and Data Health.

## Future-proofing
- Any new activity can be added by just adding a new worksheet with (at minimum) Name + Email + Organization.
- Webinar sheets that contain multiple sessions stacked are supported.
- The standardized tables are stored in DuckDB (`data/cop.duckdb`).
