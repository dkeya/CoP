import streamlit as st
import pandas as pd
from core.storage import init_db, read_table

st.set_page_config(page_title="Dashboard - CoP", layout="wide")
con = init_db()

participants = read_table(con, "participants")
events = read_table(con, "events")
attendance = read_table(con, "attendance")

st.title("Dashboard")

if len(attendance) == 0:
    st.info("Load data from the Home page first.")
    st.stop()

# KPIs
c1,c2,c3,c4 = st.columns(4)
c1.metric("Attendance records", f"{len(attendance):,}")
c2.metric("Unique participants", f"{participants['participant_id'].nunique():,}")
c3.metric("Events / sessions", f"{events['event_id'].nunique():,}")
c4.metric("Missing emails", f"{participants['email'].isna().mean():.1%}")

# Event sizes
st.subheader("Event/session size (unique participants)")
event_sizes = (attendance.merge(events, on="event_id", how="left")
               .groupby(["event_name","event_type","event_year"])["participant_id"]
               .nunique()
               .sort_values(ascending=False)
               .reset_index(name="unique_participants"))
st.dataframe(event_sizes, use_container_width=True)

st.subheader("Returning participants (2+ touchpoints)")
tp = attendance.groupby("participant_id")["event_id"].nunique()
returners = tp[tp>=2].index
st.metric("Returners (2+ events)", f"{len(returners):,}", help="Participants who appear in at least two events/sessions.")
