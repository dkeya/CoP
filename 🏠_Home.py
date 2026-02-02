import streamlit as st
import pandas as pd
from core.storage import init_db, upsert_replace, read_table
from core.cleaning import standardize_workbook, build_star_schema

st.set_page_config(page_title="SAFIC CoP Insights", layout="wide")

st.title("SAFIC CoP Insights Platform")
st.caption("A lightweight, future-proof CoP analytics tool (clean → standardize → analyze).")

con = init_db()

with st.sidebar:
    st.header("Data")
    mode = st.radio("Choose data source", ["Use existing database", "Upload workbook (Excel)"], index=0)
    if mode == "Upload workbook (Excel)":
        up = st.file_uploader("Upload CoP participant workbook (.xlsx)", type=["xlsx"])
        if up is not None:
            xls = pd.ExcelFile(up)
            raw = standardize_workbook(xls)
            participants, events, attendance, orgs = build_star_schema(raw)

            upsert_replace(con, "participants", participants)
            upsert_replace(con, "events", events)
            upsert_replace(con, "attendance", attendance)
            upsert_replace(con, "organizations", orgs)

            st.success("Loaded and standardized successfully. Navigate to the pages on the left.")
    st.divider()
    st.write("Tip: Upload the latest workbook any time; the platform will rebuild the standardized tables.")

# Load data
participants = read_table(con, "participants")
events = read_table(con, "events")
attendance = read_table(con, "attendance")
orgs = read_table(con, "organizations")

if len(attendance) == 0:
    st.info("No data loaded yet. Use the sidebar to upload the CoP workbook.")
    st.stop()

# High-level KPIs
col1, col2, col3, col4 = st.columns(4)
col1.metric("Attendance records", f"{len(attendance):,}")
col2.metric("Unique participants", f"{participants['participant_id'].nunique():,}")
col3.metric("Unique organizations", f"{orgs['organization_id'].nunique():,}")
col4.metric("Events / sessions", f"{events['event_id'].nunique():,}")

# Touchpoints distribution
tp = attendance.groupby("participant_id")["event_id"].nunique().rename("touchpoints").reset_index()
tp_counts = tp["touchpoints"].value_counts().sort_index().reset_index()
tp_counts.columns = ["touchpoints", "participants"]

st.subheader("Engagement: touchpoints per participant")
st.bar_chart(tp_counts.set_index("touchpoints")["participants"])

st.subheader("Top organizations (by unique participants)")
top_org = (participants.dropna(subset=["organization"])
           .groupby("organization")["participant_id"].nunique()
           .sort_values(ascending=False)
           .head(15)
           .reset_index(name="unique_participants"))
st.dataframe(top_org, use_container_width=True)
