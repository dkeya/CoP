import streamlit as st
import pandas as pd
from core.storage import init_db, read_table, upsert_replace
from core.cleaning import standardize_workbook, build_star_schema

st.set_page_config(page_title="Import - CoP", layout="wide")
con = init_db()

st.title("Import / Refresh Data")
st.write("Upload the latest Excel workbook. The platform will standardize it and rebuild the database tables.")

up = st.file_uploader("Upload workbook (.xlsx)", type=["xlsx"])
if up is None:
    st.stop()

xls = pd.ExcelFile(up)
raw = standardize_workbook(xls)
participants, events, attendance, orgs = build_star_schema(raw)

upsert_replace(con, "participants", participants)
upsert_replace(con, "events", events)
upsert_replace(con, "attendance", attendance)
upsert_replace(con, "organizations", orgs)

st.success("Import completed. Go to Dashboard/Participants/Events to explore.")
st.subheader("Quick check")
c1,c2,c3,c4 = st.columns(4)
c1.metric("Attendance", f"{len(attendance):,}")
c2.metric("Participants", f"{len(participants):,}")
c3.metric("Organizations", f"{len(orgs):,}")
c4.metric("Events", f"{len(events):,}")
