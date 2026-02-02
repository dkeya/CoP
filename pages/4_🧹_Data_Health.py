import streamlit as st
import pandas as pd
from core.storage import init_db, read_table

st.set_page_config(page_title="Data Health - CoP", layout="wide")
con = init_db()

participants = read_table(con, "participants")

st.title("Data Health")

if len(participants) == 0:
    st.info("Load data from the Home page first.")
    st.stop()

missing = participants.isna().mean().sort_values(ascending=False).reset_index()
missing.columns = ["field", "missing_rate"]
st.subheader("Missingness")
st.dataframe(missing, use_container_width=True)

st.subheader("Potential duplicates (same email appears multiple times)")
dups = (participants.dropna(subset=["email"])
        .groupby("email")["participant_id"].nunique()
        .sort_values(ascending=False))
dups = dups[dups > 1].reset_index(name="count")
st.dataframe(dups, use_container_width=True)
