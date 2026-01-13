import pandas as pd
import streamlit as st

from pathlib import Path

DATA_DIR = Path("data")
RAW_PATH = DATA_DIR / "sales_raw.csv"

if not RAW_PATH.exists():
    st.error("Missing data/sales_raw.csv. Please upload the raw data file.")
    st.stop()

df = pd.read_csv(RAW_PATH)

# ---- CLEANING (same logic as clean.py) ----
df.columns = (
    df.columns.astype(str)
    .str.strip()
    .str.lower()
    .str.replace(" ", "_")
)

for col in ["client_name", "area", "lead_source"]:
    df[col] = df[col].astype(str).str.strip()

df["lead_source"] = df["lead_source"].str.replace(r"\s+", " ", regex=True).str.title()

df["date"] = pd.to_datetime(df["date"], errors="coerce")
df["job_value"] = pd.to_numeric(df["job_value"], errors="coerce")

df = df.dropna(subset=["date", "job_value", "job_id", "area", "lead_source"])

df["week_label"] = df["date"].dt.strftime("%Y-W%V")
df["month_label"] = df["date"].dt.strftime("%Y-%m")

st.set_page_config(page_title="Sales & Jobs Dashboard", page_icon="📊", layout="wide")

# ---------- Premium UI CSS + hide Streamlit chrome ----------
st.markdown("""
<style>
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header {visibility: hidden;}

.stApp {
  background: linear-gradient(180deg, #0B1020 0%, #0B1020 35%, #0E1630 100%);
  color: #E8ECF1;
}
.block-container { padding-top: 1.6rem; padding-bottom: 2rem; }

.hero {
  border-radius: 18px;
  padding: 22px 22px 18px 22px;
  background:
    radial-gradient(1200px 600px at 10% 10%, rgba(99,102,241,0.35), transparent 60%),
    radial-gradient(900px 500px at 90% 20%, rgba(34,197,94,0.20), transparent 55%),
    rgba(255,255,255,0.06);
  border: 1px solid rgba(255,255,255,0.12);
  box-shadow: 0 10px 30px rgba(0,0,0,0.35);
  margin-bottom: 14px;
}
.hero-title { font-size: 34px; font-weight: 900; margin: 0; line-height: 1.1; }
.hero-sub { margin-top: 6px; color: rgba(232,236,241,0.78); font-size: 14px; }

.kpi {
  background: rgba(255,255,255,0.06);
  border: 1px solid rgba(255,255,255,0.10);
  border-radius: 16px;
  padding: 16px;
  box-shadow: 0 8px 22px rgba(0,0,0,0.28);
  height: 112px;
}
.kpi-label { color: rgba(232,236,241,0.72); font-size: 13px; margin: 0; }
.kpi-value { font-size: 30px; font-weight: 900; margin: 6px 0 0 0; letter-spacing: 0.3px; }
.kpi-sub { color: rgba(232,236,241,0.60); font-size: 12px; margin-top: 6px; }

.card {
  background: rgba(255,255,255,0.06);
  border: 1px solid rgba(255,255,255,0.10);
  border-radius: 16px;
  padding: 16px 16px 10px 16px;
  box-shadow: 0 8px 22px rgba(0,0,0,0.28);
}

.stTabs [data-baseweb="tab-list"] { gap: 10px; }
.stTabs [data-baseweb="tab"] {
  height: 42px;
  background: rgba(255,255,255,0.05);
  border: 1px solid rgba(255,255,255,0.10);
  border-radius: 12px;
  padding: 8px 14px;
}
.stTabs [aria-selected="true"] {
  background: rgba(99,102,241,0.18) !important;
  border: 1px solid rgba(99,102,241,0.35) !important;
}
</style>
""", unsafe_allow_html=True)

# ---------- Load clean data ----------

df["date"] = pd.to_datetime(df["date"], errors="coerce")
df = df.dropna(subset=["date"])

required = {"job_id","client_name","area","lead_source","job_value","week_label","month_label"}
missing = required - set(df.columns)
if missing:
    st.error(f"Missing columns in data/sales_clean.csv: {sorted(missing)}. Run clean.py again.")
    st.stop()

# ---------- Sidebar filters (clean + client-friendly) ----------
st.sidebar.title("⚙️ Filters")

min_date = df["date"].min().date()
max_date = df["date"].max().date()

start_date, end_date = st.sidebar.date_input(
    "Date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

area_options = ["All"] + sorted(df["area"].unique())
source_options = ["All"] + sorted(df["lead_source"].unique())

area_choice = st.sidebar.selectbox("Area", area_options, index=0)
source_choice = st.sidebar.selectbox("Lead source", source_options, index=0)

filtered = df.loc[
    (df["date"] >= pd.to_datetime(start_date)) &
    (df["date"] <= pd.to_datetime(end_date) + pd.Timedelta(days=1))
].copy()

if area_choice != "All":
    filtered = filtered[filtered["area"] == area_choice]

if source_choice != "All":
    filtered = filtered[filtered["lead_source"] == source_choice]

# If empty, warn but show all data (client-safe)
if filtered.empty:
    st.warning("No data matches your filters. Showing all data instead.")
    filtered = df.copy()

# ---------- Header ----------
st.markdown(f"""
<div class="hero">
  <div class="hero-title">Sales & Jobs Dashboard</div>
  <div class="hero-sub">
    Clear visibility into jobs, revenue, areas, and lead sources • Showing <b>{start_date}</b> to <b>{end_date}</b>
  </div>
</div>
""", unsafe_allow_html=True)

# ---------- KPIs ----------
total_revenue = float(filtered["job_value"].sum())
total_jobs = int(filtered["job_id"].nunique())
avg_job = float(filtered["job_value"].mean()) if len(filtered) else 0.0

best_area = "-"
best_source = "-"
if len(filtered):
    best_area = filtered.groupby("area")["job_value"].sum().sort_values(ascending=False).index[0]
    best_source = filtered.groupby("lead_source")["job_value"].sum().sort_values(ascending=False).index[0]

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f"""
    <div class="kpi">
      <p class="kpi-label">💰 Total Revenue</p>
      <p class="kpi-value">R {total_revenue:,.0f}</p>
      <p class="kpi-sub">All jobs in selected period</p>
    </div>
    """, unsafe_allow_html=True)

with c2:
    st.markdown(f"""
    <div class="kpi">
      <p class="kpi-label">📦 Total Jobs</p>
      <p class="kpi-value">{total_jobs}</p>
      <p class="kpi-sub">Unique job IDs</p>
    </div>
    """, unsafe_allow_html=True)

with c3:
    st.markdown(f"""
    <div class="kpi">
      <p class="kpi-label">📈 Avg Job Value</p>
      <p class="kpi-value">R {avg_job:,.0f}</p>
      <p class="kpi-sub">Average revenue per job</p>
    </div>
    """, unsafe_allow_html=True)

with c4:
    st.markdown(f"""
    <div class="kpi">
      <p class="kpi-label">🏆 Top Performer</p>
      <p class="kpi-value" style="font-size:18px; margin-top:10px;">{best_area}</p>
      <p class="kpi-sub">Best area • Best source: {best_source}</p>
    </div>
    """, unsafe_allow_html=True)

st.write("")

# ---------- Tabs ----------
tab1, tab2, tab3 = st.tabs(["📆 Jobs", "💰 Revenue", "📍 Leads"])

with tab1:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("Jobs per Week & Month")

    jobs_week = filtered.groupby("week_label")["job_id"].nunique().sort_index()
    jobs_month = filtered.groupby("month_label")["job_id"].nunique().sort_index()

    a, b = st.columns(2)
    with a:
        st.caption("Jobs per Week")
        st.line_chart(jobs_week)
    with b:
        st.caption("Jobs per Month")
        st.bar_chart(jobs_month)

    st.markdown("</div>", unsafe_allow_html=True)

with tab2:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("Revenue per Job & per Area")

    rev_by_area = filtered.groupby("area")["job_value"].sum().sort_values(ascending=False)
    top_jobs = filtered.set_index("job_id")["job_value"].sort_values(ascending=False).head(10)

    a, b = st.columns(2)
    with a:
        st.caption("Revenue by Area")
        st.bar_chart(rev_by_area)
    with b:
        st.caption("Top Jobs (by value)")
        st.bar_chart(top_jobs)

    st.markdown("</div>", unsafe_allow_html=True)

with tab3:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("Where Leads Are Coming From")

    leads_count = filtered.groupby("lead_source")["job_id"].nunique().sort_values(ascending=False)
    leads_value = filtered.groupby("lead_source")["job_value"].sum().sort_values(ascending=False)

    a, b = st.columns(2)
    with a:
        st.caption("Leads by Count")
        st.bar_chart(leads_count)
    with b:
        st.caption("Leads by Revenue")
        st.bar_chart(leads_value)

    st.markdown("</div>", unsafe_allow_html=True)

with st.expander("📄 View Job Details"):
    show = filtered.sort_values("date", ascending=False)[["date","job_id","client_name","area","lead_source","job_value"]]

    st.dataframe(show, use_container_width=True)
