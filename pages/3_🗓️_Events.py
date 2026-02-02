import streamlit as st
import pandas as pd
from core.storage import init_db, read_table

st.set_page_config(page_title="Events - CoP", layout="wide")
con = init_db()

events = read_table(con, "events")
attendance = read_table(con, "attendance")

st.title("Events / Sessions")
if len(events) == 0:
    st.info("Load data from the Home page first.")
    st.stop()

sizes = (attendance.groupby("event_id")["participant_id"].nunique()
         .rename("unique_participants")
         .reset_index()
         .merge(events, on="event_id", how="left")
         .sort_values("unique_participants", ascending=False))

etype = st.multiselect("Filter by event type", sorted(sizes["event_type"].dropna().unique().tolist()))
if etype:
    sizes = sizes[sizes["event_type"].isin(etype)]

year = st.multiselect("Filter by year", sorted(sizes["event_year"].dropna().unique().tolist()))
if year:
    sizes = sizes[sizes["event_year"].isin(year)]

st.dataframe(sizes, use_container_width=True)
