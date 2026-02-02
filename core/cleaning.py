import re
import numpy as np
import pandas as pd

def snake(s: str) -> str:
    s = str(s).strip()
    s = re.sub(r"[^\w\s]+", " ", s)
    s = re.sub(r"\s+", "_", s)
    return s.strip("_").lower()

def normalize_email(x):
    if pd.isna(x):
        return np.nan
    x = str(x).strip().lower()
    x = re.sub(r"\s+", "", x)
    if "@" not in x:
        return np.nan
    if "." not in x.split("@")[-1]:
        return np.nan
    return x

def norm_text(x):
    if pd.isna(x):
        return np.nan
    x = str(x).strip()
    x = re.sub(r"\s+", " ", x)
    return x if x else np.nan

def clean_org(x):
    if pd.isna(x):
        return np.nan
    x = str(x).strip()
    x = re.sub(r"\s+", " ", x)
    y = x.lower()
    y = re.sub(r"[^\w\s]", " ", y)
    y = re.sub(r"\s+", " ", y).strip()
    return y if y else np.nan

def infer_year(text: str):
    m = re.search(r"(20\d{2})", str(text))
    return float(m.group(1)) if m else np.nan

def infer_type(text: str):
    s = str(text).lower()
    if "webinar" in s: return "webinar"
    if "forum" in s: return "forum"
    if "lecture" in s: return "public lecture"
    if "workshop" in s: return "workshop"
    if "connect" in s: return "networking"
    return "event"

def pick_col(cols, patterns):
    for pat in patterns:
        rx = re.compile(pat, re.I)
        for c in cols:
            if rx.search(c):
                return c
    return None

def drop_empty(df: pd.DataFrame) -> pd.DataFrame:
    df2 = df.dropna(axis=0, how="all").dropna(axis=1, how="all").copy()
    # drop columns that are only blanks
    for c in list(df2.columns):
        if df2[c].astype(str).str.strip().replace("nan", "").eq("").all():
            df2 = df2.drop(columns=[c])
    return df2

def parse_webinars_sheet(df: pd.DataFrame) -> pd.DataFrame:
    # expects 4 columns: Name/Email/Org/Position with multiple sections
    c0, c1, c2, c3 = df.columns
    session = str(c0).strip()
    records = []
    for _, r in df.iterrows():
        v0, v1, v2, v3 = r.get(c0), r.get(c1), r.get(c2), r.get(c3)
        s0 = str(v0).strip() if pd.notna(v0) else ""
        if re.search(r"^webinar\s*\d+\s*:", s0, flags=re.I):
            session = s0
            continue
        if s0.lower() == "name" and str(v1).strip().lower().startswith("email"):
            continue
        if (pd.isna(v0) or s0=="") and (pd.isna(v1) or str(v1).strip()=="") and (pd.isna(v2) or str(v2).strip()=="") and (pd.isna(v3) or str(v3).strip()==""):
            continue

        records.append({
            "event_name": "CoP Webinars",
            "session_title": session,
            "full_name": norm_text(v0),
            "email": normalize_email(v1),
            "organization": norm_text(v2),
            "job_title": norm_text(v3),
            "phone": np.nan,
        })
    out = pd.DataFrame(records)
    out = out.dropna(subset=["full_name","email","organization","job_title"], how="all")
    return out

def standardize_workbook(xls: pd.ExcelFile) -> pd.DataFrame:
    standard_rows = []
    for sh in xls.sheet_names:
        raw = pd.read_excel(xls, sheet_name=sh, dtype=str)
        df = drop_empty(raw)
        df.columns = [snake(c) for c in df.columns]

        if sh.lower() == "cop_webinars":
            web = pd.read_excel(xls, sheet_name=sh, dtype=str)
            w = parse_webinars_sheet(web)
            standard_rows.append(w)
            continue

        cols = list(df.columns)
        name_col = pick_col(cols, [r"^name$", r"full_?name", r"participant", r"attendee"])
        email_col = pick_col(cols, [r"email", r"e_mail", r"email_address", r"company_personal_email"])
        org_col = pick_col(cols, [r"organization", r"organisation", r"company_organization", r"institution"])
        title_col = pick_col(cols, [r"title_position", r"job_title", r"position", r"title", r"designation", r"role", r"job"])
        phone_col = pick_col(cols, [r"phone", r"mobile", r"contact", r"tel", r"phone_number"])

        n = len(df)
        tmp = pd.DataFrame({
            "event_name": [sh]*n,
            "session_title": [np.nan]*n,
            "full_name": df[name_col] if name_col else [np.nan]*n,
            "email": df[email_col] if email_col else [np.nan]*n,
            "organization": df[org_col] if org_col else [np.nan]*n,
            "job_title": df[title_col] if title_col else [np.nan]*n,
            "phone": df[phone_col] if phone_col else [np.nan]*n,
        })
        tmp["full_name"] = tmp["full_name"].map(norm_text)
        tmp["email"] = tmp["email"].map(normalize_email)
        tmp["organization"] = tmp["organization"].map(norm_text)
        tmp["job_title"] = tmp["job_title"].map(norm_text)
        tmp["phone"] = tmp["phone"].map(norm_text)

        standard_rows.append(tmp)

    attendance_raw = pd.concat(standard_rows, ignore_index=True)
    attendance_raw = attendance_raw.dropna(subset=["full_name","email","organization","job_title","phone"], how="all").copy()

    # webinar sessions become distinct events
    attendance_raw["event_name_full"] = attendance_raw.apply(
        lambda r: r["session_title"] if (r["event_name"]=="CoP Webinars" and pd.notna(r["session_title"])) else r["event_name"],
        axis=1
    )
    return attendance_raw

def build_star_schema(attendance_raw: pd.DataFrame):
    # Events
    events = (attendance_raw[["event_name_full"]]
              .drop_duplicates()
              .assign(event_year=lambda d: d["event_name_full"].map(infer_year),
                      event_type=lambda d: d["event_name_full"].map(infer_type))
              .sort_values(["event_year","event_name_full"], na_position="last")
              .reset_index(drop=True))
    events["event_id"] = ["E%03d" % (i+1) for i in range(len(events))]
    events = events.rename(columns={"event_name_full":"event_name"})[["event_id","event_name","event_type","event_year"]]

    event_id_map = dict(zip(events["event_name"], events["event_id"]))

    # Participants
    df = attendance_raw.copy()
    df["email_std"] = df["email"].map(normalize_email)
    df["name_norm"] = df["full_name"].fillna("").str.strip().str.lower().str.replace(r"\s+"," ", regex=True)
    df["org_norm"] = df["organization"].map(clean_org)

    def make_key(row):
        if pd.notna(row["email_std"]):
            return "em:" + row["email_std"]
        key = (row["name_norm"] + "|" + (row["org_norm"] if pd.notna(row["org_norm"]) else ""))
        return "nx:" + key.strip("|")

    df["participant_key"] = df.apply(make_key, axis=1)

    participants = (df.sort_values(["participant_key"])
                      .drop_duplicates("participant_key", keep="first")
                      .copy())
    participants["participant_id"] = ["P%04d" % (i+1) for i in range(len(participants))]
    participants = participants[["participant_id","full_name","email_std","phone","organization","job_title","participant_key","org_norm","name_norm"]]
    participants = participants.rename(columns={"email_std":"email"})

    key_to_pid = dict(zip(participants["participant_key"], participants["participant_id"]))
    df["participant_id"] = df["participant_key"].map(key_to_pid)

    # Attendance
    df["event_id"] = df["event_name_full"].map(event_id_map)
    attendance = df[["event_id","participant_id"]].copy()
    attendance["attended"] = True

    # Organizations
    orgs = (participants[["organization","org_norm"]]
            .dropna(subset=["organization"])
            .drop_duplicates()
            .reset_index(drop=True))
    orgs["organization_id"] = ["O%04d" % (i+1) for i in range(len(orgs))]
    orgs = orgs[["organization_id","organization","org_norm"]]

    return participants, events, attendance, orgs
