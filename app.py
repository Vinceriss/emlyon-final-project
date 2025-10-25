# ============================================================
# Streamlit Quality Dashboard
# Consulting-style, multi-page, with global filters
# Data source: ./Supplier data.xlsx  (same folder as this file)
# ============================================================

import os
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# Try to enable the Forecast page; if not available, we’ll show a helpful note
try:
    from statsmodels.tsa.statespace.sarimax import SARIMAX
    from statsmodels.tsa.stattools import adfuller
    STATS_AVAILABLE = True
except Exception:
    STATS_AVAILABLE = False

# ------------------------------
# Page config & polished styling
# ------------------------------
st.set_page_config(
    page_title="Supplier Quality Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------
# Academic Dashboard Header
# ------------------------------
st.markdown("""
<div style="background-color:#f0f8ff; padding:15px; border-radius:8px; border-left:5px solid #1f77b4; margin-bottom:15px; color:black;">
    <p style="margin:0; font-size:14px; color:black;">
        <span style="font-size:20px; font-weight:bold;">Final Assignment - Group 14 - Streamlit Dashboard</span><br>
        <strong>Course:</strong> Business Analytics – EM Lyon Business School<br>
        <strong>Professor:</strong> Imen Ben Mohamed<br>
        <strong>Project:</strong> Final Assignment<br>
        <strong>Group 14:</strong> Vincent Claes & Danielle Gromball<br>
        <strong>Date:</strong> October 2025
    </p>
</div>
""", unsafe_allow_html=True)


# CSS polish: KPI cards & subtle blue theme
st.markdown("""
<style>
/* Global font sizing & spacing */
html, body, [class*="css"]  {
    font-family: Inter, system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial, "Apple Color Emoji", "Segoe UI Emoji";
}
.small { font-size:12px; color:#5b6770; }
.kpi {
  padding: 12px 16px; border-left: 6px solid #1f77b4; background: #f7fbff;
  border-radius: 6px; margin-bottom: 8px;
}
.kpi-title { font-size: 12px; color:#5b6770; }
.kpi-value { font-size: 24px; font-weight: 700; color:#0f172a; }
hr { border: none; border-top: 1px solid #e5e7eb; margin: 10px 0 4px 0; }
</style>
""", unsafe_allow_html=True)

# ------------------------------
# Helpers
# ------------------------------
def kfmt(x: float) -> str:
    try:
        x = float(x)
    except Exception:
        return str(x)
    if x >= 1_000_000:
        return f"{x/1_000_000:.1f}M"
    if x >= 1_000:
        return f"{x/1_000:.1f}K"
    return f"{int(round(x))}"

def minmax_series(s: pd.Series) -> pd.Series:
    s = s.astype(float)
    mn, mx = s.min(), s.max()
    if mx == mn:
        return pd.Series(0.0, index=s.index)
    return (s - mn) / (mx - mn)

# ------------------------------
# Data Loading (cached)
# ------------------------------
@st.cache_data(show_spinner=False)
def load_data(path: str) -> pd.DataFrame:
    if not os.path.exists(path):
        st.error(f"Could not find Excel file: {path}")
        st.stop()
    df = pd.read_excel(path, sheet_name="Supplier Quality")
    # Ensure expected columns exist
    expected = [
        "Date","Vendor","Plant Location","Category","Material Type",
        "Defect Type","Defect","Total Defect Qty","Total Downtime Minutes"
    ]
    missing = [c for c in expected if c not in df.columns]
    if missing:
        st.error(f"❌ Missing columns in Excel: {missing}")
        st.stop()
    df["Date"] = pd.to_datetime(df["Date"])
    return df

DATA_PATH = "Supplier data.xlsx"
df = load_data(DATA_PATH)

# ------------------------------
# Global Filters (Sidebar)
# ------------------------------
st.sidebar.header("Global Filters")

vendors = sorted(df["Vendor"].dropna().unique().tolist())
plants  = sorted(df["Plant Location"].dropna().unique().tolist())
mtypes  = sorted(df["Material Type"].dropna().unique().tolist())

min_date, max_date = df["Date"].min(), df["Date"].max()
date_range = st.sidebar.slider(
    "Date range", min_value=min_date.to_pydatetime(), max_value=max_date.to_pydatetime(),
    value=(min_date.to_pydatetime(), max_date.to_pydatetime()),
    format="YYYY-MM-DD"
)

sel_vendors = st.sidebar.multiselect("Vendor", options=["ALL"]+vendors, default=["ALL"])
sel_plants  = st.sidebar.multiselect("Plant Location", options=["ALL"]+plants, default=["ALL"])
sel_mtypes  = st.sidebar.multiselect("Material Type", options=["ALL"]+mtypes, default=["ALL"])

top_n = st.sidebar.slider("Top N (for rankings)", 5, 20, 10)

# Apply filters
dff = df[(df["Date"] >= pd.to_datetime(date_range[0])) & (df["Date"] <= pd.to_datetime(date_range[1]))]
if "ALL" not in sel_vendors and len(sel_vendors) > 0:
    dff = dff[dff["Vendor"].isin(sel_vendors)]
if "ALL" not in sel_plants and len(sel_plants) > 0:
    dff = dff[dff["Plant Location"].isin(sel_plants)]
if "ALL" not in sel_mtypes and len(sel_mtypes) > 0:
    dff = dff[dff["Material Type"].isin(sel_mtypes)]

# ------------------------------
# Navigation (Pages)
# ------------------------------
PAGES = [
    "Overview",
    "Vendor Performance",
    "Plant Performance",
    "Supplier–Material Risk",
    "Supplier–Plant Risk",
    "Consistency (Across Plants)",
    "Supplier Priority Ranking",
    "Forecast (6 months)"
]
page = st.sidebar.radio("Pages", PAGES, index=0)

# ------------------------------
# Shared Computations
# ------------------------------
def compute_vendor_summary(df_: pd.DataFrame) -> pd.DataFrame:
    return (df_.groupby("Vendor", as_index=False)
              .agg({"Total Defect Qty":"sum","Total Downtime Minutes":"sum"}))

def compute_plant_summary(df_: pd.DataFrame) -> pd.DataFrame:
    return (df_.groupby("Plant Location", as_index=False)
              .agg({"Total Defect Qty":"sum","Total Downtime Minutes":"sum"}))

def compute_vm(df_: pd.DataFrame) -> pd.DataFrame:
    vm = (df_.groupby(["Vendor","Material Type"], as_index=False)
            .agg({"Total Defect Qty":"sum","Total Downtime Minutes":"sum"}))
    tot_def = df_["Total Defect Qty"].sum() or 1
    tot_down= df_["Total Downtime Minutes"].sum() or 1
    vm["Defect %"]   = 100 * vm["Total Defect Qty"] / tot_def
    vm["Downtime %"] = 100 * vm["Total Downtime Minutes"] / tot_down
    vm["Combo"] = vm["Vendor"] + " — " + vm["Material Type"]
    return vm

def compute_sp(df_: pd.DataFrame) -> pd.DataFrame:
    sp = (df_.groupby(["Vendor","Plant Location"], as_index=False)
            .agg({"Total Defect Qty":"sum","Total Downtime Minutes":"sum"}))
    tot_def = df_["Total Defect Qty"].sum() or 1
    tot_down= df_["Total Downtime Minutes"].sum() or 1
    sp["Defect %"]   = 100 * sp["Total Defect Qty"] / tot_def
    sp["Downtime %"] = 100 * sp["Total Downtime Minutes"] / tot_down
    sp["Combo"] = sp["Vendor"] + " — " + sp["Plant Location"]
    return sp

def compute_cv_table(df_: pd.DataFrame) -> pd.DataFrame:
    base = (df_.groupby(["Vendor","Material Type","Plant Location"], as_index=False)
              .agg({"Total Defect Qty":"sum"}))
    counts = base.groupby(["Vendor","Material Type"]).size().reset_index(name="plant_count")
    base2 = base.merge(counts, on=["Vendor","Material Type"])
    base2 = base2[base2["plant_count"] >= 2].copy()
    if base2.empty:
        return pd.DataFrame(columns=["Vendor","Material Type","mean","std","CV %","Combo"])
    cv = (base2.groupby(["Vendor","Material Type"])["Total Defect Qty"]
              .agg(["mean","std"]).reset_index())
    cv["CV %"] = (cv["std"] / cv["mean"]).replace([np.inf, -np.inf], np.nan) * 100
    cv["CV %"] = cv["CV %"].fillna(0)
    cv["Combo"] = cv["Vendor"] + " — " + cv["Material Type"]
    return cv

def compute_priority(df_: pd.DataFrame, cv_table: pd.DataFrame) -> pd.DataFrame:
    sup = (df_.groupby("Vendor", as_index=False)
            .agg({"Total Defect Qty":"sum", "Total Downtime Minutes":"sum"})
            .rename(columns={"Total Defect Qty":"Total Defects",
                             "Total Downtime Minutes":"Total Downtime"}))
    avg_cv = cv_table.groupby("Vendor", as_index=False)["CV %"].mean().rename(columns={"CV %":"Avg CV %"})
    sup = sup.merge(avg_cv, on="Vendor", how="left").fillna({"Avg CV %":0})

    sup["Defects_norm"]  = minmax_series(sup["Total Defects"])
    sup["Downtime_norm"] = minmax_series(sup["Total Downtime"])
    sup["CV_norm"]       = minmax_series(sup["Avg CV %"])

    sup["Priority Score"] = 0.60*sup["Defects_norm"] + 0.30*sup["Downtime_norm"] + 0.10*sup["CV_norm"]

    def risk_flag(s):
        if s >= 0.75: return "High Risk"
        if s >= 0.45: return "Medium Risk"
        return "Low Risk"
    sup["Risk Level"] = sup["Priority Score"].apply(risk_flag)

    def action_plan(r):
        if r == "High Risk": return "Immediate corrective action + supplier audit"
        if r == "Medium Risk": return "Process review + performance monitoring"
        return "Maintain and monitor"
    sup["Recommended Action"] = sup["Risk Level"].apply(action_plan)
    return sup.sort_values("Priority Score", ascending=False)

def ts_monthly(df_: pd.DataFrame) -> pd.Series:
    return (df_.set_index("Date")
              .resample("MS")["Total Defect Qty"]
              .sum()
              .asfreq("MS")
              .fillna(0))

# ------------------------------
# Header
# ------------------------------
st.title("Supplier Quality Dashboard")
st.caption("Professional, interactive analytics — Vendor, Plant, Material Type, Consistency, Priority & Forecast")

# ------------------------------
# PAGE: Overview
# ------------------------------
if page == "Overview":
    total_def = int(dff["Total Defect Qty"].sum())
    total_down= int(dff["Total Downtime Minutes"].sum())
    n_vendors = dff["Vendor"].nunique()
    n_plants  = dff["Plant Location"].nunique()

    c1, c2, c3, c4 = st.columns(4)
    with c1: st.markdown(f"<div class='kpi'><div class='kpi-title'>Total Defects</div><div class='kpi-value'>{total_def:,}</div></div>", unsafe_allow_html=True)
    with c2: st.markdown(f"<div class='kpi'><div class='kpi-title'>Total Downtime (min)</div><div class='kpi-value'>{total_down:,}</div></div>", unsafe_allow_html=True)
    with c3: st.markdown(f"<div class='kpi'><div class='kpi-title'>Vendors</div><div class='kpi-value'>{n_vendors}</div></div>", unsafe_allow_html=True)
    with c4: st.markdown(f"<div class='kpi'><div class='kpi-title'>Plants</div><div class='kpi-value'>{n_plants}</div></div>", unsafe_allow_html=True)

    ts = ts_monthly(dff)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ts.index, y=ts.values, mode="lines+markers",
                             name="Actual", line=dict(width=3, color="#1f77b4")))
    fig.update_layout(title="Monthly Total Defect Quantity", height=420, margin=dict(l=20,r=20,t=60,b=20))
    st.plotly_chart(fig, use_container_width=True)

# ------------------------------
# PAGE: Vendor Performance
# ------------------------------
elif page == "Vendor Performance":
    v = compute_vendor_summary(dff)
    c1, c2 = st.columns(2)

    with c1:
        v1 = v.sort_values("Total Defect Qty", ascending=False).head(top_n)
        fig = px.bar(v1, x="Total Defect Qty", y="Vendor", orientation="h",
                     title=f"Top {len(v1)} Vendors by Total Defects",
                     text=v1["Total Defect Qty"].map(lambda x: f"{kfmt(x)}"))
        colors = ["#d62728"] + ["#1f77b4"]*(len(v1)-1) if len(v1) else []
        fig.update_traces(marker_color=colors, textposition="outside")
        fig.update_layout(height=460, margin=dict(l=10,r=10,t=60,b=20))
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        v2 = v.sort_values("Total Downtime Minutes", ascending=False).head(top_n)
        fig = px.bar(v2, x="Total Downtime Minutes", y="Vendor", orientation="h",
                     title=f"Top {len(v2)} Vendors by Total Downtime",
                     text=v2["Total Downtime Minutes"].map(lambda x: f"{kfmt(x)}"))
        colors = ["#d62728"] + ["#1f77b4"]*(len(v2)-1) if len(v2) else []
        fig.update_traces(marker_color=colors, textposition="outside")
        fig.update_layout(height=460, margin=dict(l=10,r=10,t=60,b=20))
        st.plotly_chart(fig, use_container_width=True)

# ------------------------------
# PAGE: Plant Performance
# ------------------------------
elif page == "Plant Performance":
    p = compute_plant_summary(dff)
    c1, c2 = st.columns(2)
    with c1:
        p1 = p.sort_values("Total Defect Qty", ascending=False).head(top_n)
        fig = px.bar(p1, x="Total Defect Qty", y="Plant Location", orientation="h",
                     title=f"Top {len(p1)} Plants by Total Defects",
                     text=p1["Total Defect Qty"].map(lambda x: f"{kfmt(x)}"))
        colors = ["#d62728"] + ["#1f77b4"]*(len(p1)-1) if len(p1) else []
        fig.update_traces(marker_color=colors, textposition="outside")
        fig.update_layout(height=460, margin=dict(l=10,r=10,t=60,b=20))
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        p2 = p.sort_values("Total Downtime Minutes", ascending=False).head(top_n)
        fig = px.bar(p2, x="Total Downtime Minutes", y="Plant Location", orientation="h",
                     title=f"Top {len(p2)} Plants by Total Downtime",
                     text=p2["Total Downtime Minutes"].map(lambda x: f"{kfmt(x)}"))
        colors = ["#d62728"] + ["#1f77b4"]*(len(p2)-1) if len(p2) else []
        fig.update_traces(marker_color=colors, textposition="outside")
        fig.update_layout(height=460, margin=dict(l=10,r=10,t=60,b=20))
        st.plotly_chart(fig, use_container_width=True)

# ------------------------------
# PAGE: Supplier–Material Risk
# ------------------------------
elif page == "Supplier–Material Risk":
    vm = compute_vm(dff)
    c1, c2 = st.columns(2)

    with c1:
        v1 = vm.sort_values("Total Defect Qty", ascending=False).head(top_n)
        fig = px.bar(v1, x="Total Defect Qty", y="Combo", orientation="h",
                     title=f"Top {len(v1)} Supplier–Material by Total Defects",
                     text=v1.apply(lambda r: f"{kfmt(r['Total Defect Qty'])} ({r['Defect %']:.1f}%)", axis=1))
        colors = ["#d62728"] + ["#1f77b4"]*(len(v1)-1) if len(v1) else []
        fig.update_traces(marker_color=colors, textposition="outside")
        fig.update_layout(height=500, margin=dict(l=10,r=10,t=60,b=20))
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        v2 = vm.sort_values("Total Downtime Minutes", ascending=False).head(top_n)
        fig = px.bar(v2, x="Total Downtime Minutes", y="Combo", orientation="h",
                     title=f"Top {len(v2)} Supplier–Material by Total Downtime",
                     text=v2.apply(lambda r: f"{kfmt(r['Total Downtime Minutes'])} ({r['Downtime %']:.1f}%)", axis=1))
        colors = ["#d62728"] + ["#1f77b4"]*(len(v2)-1) if len(v2) else []
        fig.update_traces(marker_color=colors, textposition="outside")
        fig.update_layout(height=500, margin=dict(l=10,r=10,t=60,b=20))
        st.plotly_chart(fig, use_container_width=True)

# ------------------------------
# PAGE: Supplier–Plant Risk
# ------------------------------
elif page == "Supplier–Plant Risk":
    sp = compute_sp(dff)
    c1, c2 = st.columns(2)
    with c1:
        s1 = sp.sort_values("Total Defect Qty", ascending=False).head(top_n)
        fig = px.bar(s1, x="Total Defect Qty", y="Combo", orientation="h",
                     title=f"Top {len(s1)} Supplier–Plant by Total Defects",
                     text=s1.apply(lambda r: f"{kfmt(r['Total Defect Qty'])} ({r['Defect %']:.1f}%)", axis=1))
        colors = ["#d62728"] + ["#1f77b4"]*(len(s1)-1) if len(s1) else []
        fig.update_traces(marker_color=colors, textposition="outside")
        fig.update_layout(height=500, margin=dict(l=10,r=10,t=60,b=20))
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        s2 = sp.sort_values("Total Downtime Minutes", ascending=False).head(top_n)
        fig = px.bar(s2, x="Total Downtime Minutes", y="Combo", orientation="h",
                     title=f"Top {len(s2)} Supplier–Plant by Total Downtime",
                     text=s2.apply(lambda r: f"{kfmt(r['Total Downtime Minutes'])} ({r['Downtime %']:.1f}%)", axis=1))
        colors = ["#d62728"] + ["#1f77b4"]*(len(s2)-1) if len(s2) else []
        fig.update_traces(marker_color=colors, textposition="outside")
        fig.update_layout(height=500, margin=dict(l=10,r=10,t=60,b=20))
        st.plotly_chart(fig, use_container_width=True)

# ------------------------------
# PAGE: Consistency (Across Plants)
# ------------------------------
elif page == "Consistency (Across Plants)":
    cv = compute_cv_table(dff).sort_values("CV %", ascending=False).head(top_n)
    if cv.empty:
        st.info("No Vendor–Material appears in 2+ plants within the selected filters.")
    else:
        fig = px.bar(cv, x="CV %", y="Combo", orientation="h",
                     title=f"Top {len(cv)} Least Consistent Supplier–Material Across Plants (High Variation)",
                     text=cv["CV %"].map(lambda v: f"{v:.1f}%"))
        colors = ["#d62728"] + ["#1f77b4"]*(len(cv)-1) if len(cv) else []
        fig.update_traces(marker_color=colors, textposition="outside")
        fig.update_layout(height=520, margin=dict(l=10,r=10,t=60,b=20))
        st.plotly_chart(fig, use_container_width=True)

# ------------------------------
# PAGE: Supplier Priority Ranking
# ------------------------------
elif page == "Supplier Priority Ranking":
    cv_table = compute_cv_table(dff)
    sup = compute_priority(dff, cv_table)
    top = sup.head(top_n).copy()
    color_map = {"High Risk":"#d62728","Medium Risk":"#ff7f0e","Low Risk":"#2ca02c"}

    fig = px.bar(top, x="Priority Score", y="Vendor", orientation="h",
                 color="Risk Level", color_discrete_map=color_map,
                 title=f"Top {len(top)} Supplier Improvement Priority (Weighted)")
    fig.update_traces(text=top["Priority Score"].map(lambda x: f"{x:.2f}"), textposition="outside")
    fig.update_layout(height=480, margin=dict(l=10,r=10,t=60,b=20))
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### Priority Table")
    st.dataframe(
        top[["Vendor","Total Defects","Total Downtime","Avg CV %","Priority Score","Risk Level","Recommended Action"]]
          .style.format({"Total Defects":"{:,}","Total Downtime":"{:,}","Avg CV %":"{:.1f}","Priority Score":"{:.2f}"}),
        use_container_width=True
    )

# ------------------------------
# PAGE: Forecast (6 months)
# ------------------------------
elif page == "Forecast (6 months)":
    st.markdown("**Method**: AIC-selected ARIMA/SARIMA forecast of monthly *Total Defect Qty* with 95% CI.")
    ts = ts_monthly(dff)

    if len(ts) < 8:
        st.warning("Not enough monthly points to fit a reliable model. Please extend the date range.")
        st.line_chart(ts)
    else:
        if not STATS_AVAILABLE:
            st.info("`statsmodels` not available — showing history only.\n\n"
                    "Tip: `pip install statsmodels` to enable forecasting.")
            st.line_chart(ts)
        else:
            # Stationarity hint (ADF)
            adf_stat, pval, *_ = adfuller(ts.values, autolag="AIC")
            st.caption(f"ADF statistic = {adf_stat:,.3f} | p-value = {pval:.4f} "
                       f"→ {'stationary' if pval<0.05 else 'likely non-stationary'}")

            # Small AIC search
            s = 12 if len(ts) >= 18 else 0
            p_vals, d_vals, q_vals = [0,1,2], [0,1], [0,1,2]
            P_vals = [0,1] if s else [0]
            D_vals = [0,1] if s else [0]
            Q_vals = [0,1] if s else [0]

            best = {"aic": np.inf, "order": None, "seasonal": None, "fit": None}
            for p in p_vals:
                for d in d_vals:
                    for q in q_vals:
                        for P in P_vals:
                            for D in D_vals:
                                for Q in Q_vals:
                                    order = (p,d,q)
                                    seasonal = (P,D,Q,s) if s else (0,0,0,0)
                                    try:
                                        model = SARIMAX(
                                            ts, order=order, seasonal_order=seasonal,
                                            enforce_stationarity=False, enforce_invertibility=False
                                        )
                                        res = model.fit(disp=False)
                                        if res.aic < best["aic"]:
                                            best = {"aic":res.aic,"order":order,"seasonal":seasonal,"fit":res}
                                    except Exception:
                                        continue

            steps = 6
            fc = best["fit"].get_forecast(steps=steps)
            mean = fc.predicted_mean
            ci = fc.conf_int(alpha=0.05)
            lo, hi = ci.iloc[:,0], ci.iloc[:,1]

            # Plot
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=ts.index, y=ts.values, mode="lines+markers",
                                     name="Actual", line=dict(width=3, color="#1f77b4")))
            fig.add_trace(go.Scatter(x=mean.index, y=mean.values, mode="lines+markers",
                                     name="Forecast (6 mo)", line=dict(width=3, dash="dash", color="#ff7f0e")))
            ci_x = pd.concat([pd.Series(mean.index), pd.Series(mean.index[::-1])])
            ci_y = pd.concat([hi, lo[::-1]])

            fig.add_trace(go.Scatter(
                x=ci_x,
                y=ci_y,
                fill="toself",
                name="95% CI",
                line=dict(color="rgba(0,0,0,0)"),
                fillcolor="rgba(255,165,0,0.2)"
            ))
            fig.update_layout(title="Total Defect Quantity — 6-Month Forecast (95% CI)",
                              height=460, margin=dict(l=10,r=10,t=60,b=20))
            st.plotly_chart(fig, use_container_width=True)

            # Quick insights
            total_6 = int(round(mean.sum()))
            st.markdown(f"""
            **Insights**
            - Best model: ARIMA{best['order']} × Seasonal{best['seasonal']} (AIC={best['aic']:.0f})
            - Next 6-month total forecast: **{total_6:,} defects** (95% range: {int(hi.clip(lower=0).sum()):,} upper / {int(lo.clip(lower=0).sum()):,} lower)
            - Recommendation: Use the **upper bound** during peak periods, set targets with the central forecast.
            """)

# ------------------------------
# Footer
# ------------------------------
st.write("")
st.markdown("<span class='small'>Built for EM Lyon — Final Project (Group 14). Streamlit dashboard with academic + consulting flavor.</span>", unsafe_allow_html=True)
