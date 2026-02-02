import duckdb
import pandas as pd
import streamlit as st
from pathlib import Path

DB_PATH = Path("data/cop.duckdb")


@st.cache_resource
def get_con():
    """
    Create ONE DuckDB connection per running Streamlit app process.
    This avoids Windows file-lock errors caused by multiple open connections.
    """
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))
    return con


def init_db():
    con = get_con()

    con.execute("""
    CREATE TABLE IF NOT EXISTS participants(
        participant_id VARCHAR,
        full_name VARCHAR,
        email VARCHAR,
        phone VARCHAR,
        organization VARCHAR,
        job_title VARCHAR,
        participant_key VARCHAR,
        org_norm VARCHAR,
        name_norm VARCHAR
    );
    """)

    con.execute("""
    CREATE TABLE IF NOT EXISTS events(
        event_id VARCHAR,
        event_name VARCHAR,
        event_type VARCHAR,
        event_year DOUBLE
    );
    """)

    con.execute("""
    CREATE TABLE IF NOT EXISTS attendance(
        event_id VARCHAR,
        participant_id VARCHAR,
        attended BOOLEAN
    );
    """)

    con.execute("""
    CREATE TABLE IF NOT EXISTS organizations(
        organization_id VARCHAR,
        organization VARCHAR,
        org_norm VARCHAR
    );
    """)

    return con


def upsert_replace(con, table: str, df: pd.DataFrame):
    # simplest robust approach: replace the whole table with new df
    con.execute(f"DELETE FROM {table};")
    con.register("tmp_df", df)
    con.execute(f"INSERT INTO {table} SELECT * FROM tmp_df;")
    con.unregister("tmp_df")


def read_table(con, table: str) -> pd.DataFrame:
    return con.execute(f"SELECT * FROM {table}").df()


def close_db():
    """
    Optional: manual reset if something goes wrong.
    """
    try:
        con = get_con()
        con.close()
    except Exception:
        pass
    st.cache_resource.clear()
