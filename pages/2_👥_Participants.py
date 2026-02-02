import streamlit as st
import pandas as pd
from core.storage import init_db, read_table

st.set_page_config(page_title="Participants - CoP", layout="wide")
con = init_db()

participants = read_table(con, "participants")
attendance = read_table(con, "attendance")

st.title("Participants")

if len(participants) == 0:
    st.info("Load data from the Home page first.")
    st.stop()

# Add touchpoints
tp = attendance.groupby("participant_id")["event_id"].nunique().rename("touchpoints")
df = participants.merge(tp, on="participant_id", how="left")
df["touchpoints"] = df["touchpoints"].fillna(0).astype(int)

q = st.text_input("Search (name, email, org, title)")
if q:
    ql = q.lower()
    mask = (
        df["full_name"].fillna("").str.lower().str.contains(ql) |
        df["email"].fillna("").str.lower().str.contains(ql) |
        df["organization"].fillna("").str.lower().str.contains(ql) |
        df["job_title"].fillna("").str.lower().str.contains(ql)
    )
    df = df.loc[mask]

min_tp = st.slider("Minimum touchpoints", 1, int(df["touchpoints"].max() if len(df) else 1), 1)
df = df.loc[df["touchpoints"] >= min_tp]

st.dataframe(df.sort_values(["touchpoints","organization"], ascending=[False, True]),
             use_container_width=True)
