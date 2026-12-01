"""Executive BI Dashboard - Streamlit + Plotly."""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Executive BI Dashboard", page_icon="📊", layout="wide")

DATA_PATH = Path(__file__).parent / "data" / "superstore.csv"
PROFIT_MARGIN_TARGET = 0.15  # business target used for the margin KPI


# ----------------------------------------------------------------------------
# Data
# ----------------------------------------------------------------------------
@st.cache_data
def load_data() -> pd.DataFrame:
    try:
        df = pd.read_csv(DATA_PATH)
    except UnicodeDecodeError:  # the original Kaggle Superstore file is latin-1
        df = pd.read_csv(DATA_PATH, encoding="latin-1")
    df["Order Date"] = pd.to_datetime(df["Order Date"], format="mixed", errors="coerce")
    df = df.dropna(subset=["Order Date", "Sales", "Profit"])
    df["Month"] = df["Order Date"].dt.to_period("M").dt.to_timestamp()
    return df


def kpis(frame: pd.DataFrame) -> dict:
    sales, profit = frame["Sales"].sum(), frame["Profit"].sum()
    orders = frame["Order ID"].nunique()
    return {
        "sales": sales,
        "profit": profit,
        "margin": profit / sales if sales else 0.0,
        "orders": orders,
        "aov": sales / orders if orders else 0.0,
    }


def pct_delta(now: float, before: float):
    return None if not before else f"{(now - before) / abs(before):+.1%}"


try:
    df = load_data()
except FileNotFoundError:
    st.error(f"Dataset not found at `{DATA_PATH}`. Put your CSV in the `data/` folder.")
    st.stop()

# ----------------------------------------------------------------------------
# Sidebar filters
# ----------------------------------------------------------------------------
st.sidebar.header("🔎 Filters")
min_d, max_d = df["Order Date"].min().date(), df["Order Date"].max().date()
date_range = st.sidebar.date_input("Order date range", (min_d, max_d), min_value=min_d, max_value=max_d)
regions = st.sidebar.multiselect("Region", sorted(df["Region"].unique()), default=sorted(df["Region"].unique()))
categories = st.sidebar.multiselect("Category", sorted(df["Category"].unique()), default=sorted(df["Category"].unique()))
segments = st.sidebar.multiselect("Segment", sorted(df["Segment"].unique()), default=sorted(df["Segment"].unique()))

if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
    st.info("Select both a start and an end date in the sidebar to continue.")
    st.stop()
start, end = (pd.Timestamp(d) for d in date_range)

base = df[df["Region"].isin(regions) & df["Category"].isin(categories) & df["Segment"].isin(segments)]
filtered = base[(base["Order Date"] >= start) & (base["Order Date"] <= end)]

st.title("📊 Executive BI Dashboard")
st.caption(f"{start:%d %b %Y} → {end:%d %b %Y} · {len(filtered):,} order lines")

# Empty-state handling
if filtered.empty:
    st.warning("No data matches the current filters. Widen the date range or select more regions, categories or segments.")
    st.stop()

# ----------------------------------------------------------------------------
# KPI cards (delta vs the previous period of the same length)
# ----------------------------------------------------------------------------
span = end - start
prev = base[(base["Order Date"] >= start - span - pd.Timedelta(days=1)) & (base["Order Date"] < start)]
cur, old = kpis(filtered), kpis(prev)
has_prev = not prev.empty

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Revenue", f"${cur['sales']:,.0f}", pct_delta(cur["sales"], old["sales"]) if has_prev else None)
c2.metric("Profit", f"${cur['profit']:,.0f}", pct_delta(cur["profit"], old["profit"]) if has_prev else None)
c3.metric("Profit margin", f"{cur['margin']:.1%}", f"{(cur['margin'] - PROFIT_MARGIN_TARGET) * 100:+.1f} pts vs {PROFIT_MARGIN_TARGET:.0%} target")
c4.metric("Orders", f"{cur['orders']:,}", pct_delta(cur["orders"], old["orders"]) if has_prev else None)
c5.metric("Avg order value", f"${cur['aov']:,.0f}", pct_delta(cur["aov"], old["aov"]) if has_prev else None)
if not has_prev:
    st.caption("Deltas on Revenue, Profit, Orders and AOV need a prior period of equal length in the data.")

# ----------------------------------------------------------------------------
# Automated insight callout
# ----------------------------------------------------------------------------
by_region = filtered.groupby("Region")[["Sales", "Profit"]].sum()
by_sub = filtered.groupby("Sub-Category")[["Sales", "Profit"]].sum()
top_region = by_region["Sales"].idxmax()
worst_sub = by_sub["Profit"].idxmin()
best_sub = by_sub["Profit"].idxmax()
heavy = filtered[filtered["Discount"] >= 0.3]
heavy_margin = heavy["Profit"].sum() / heavy["Sales"].sum() if not heavy.empty else None

insight = (
    f"**{top_region}** is the top region with **{by_region.loc[top_region, 'Sales'] / by_region['Sales'].sum():.0%}** of revenue. "
    f"**{best_sub}** is the most profitable sub-category (${by_sub.loc[best_sub, 'Profit']:,.0f}), "
    f"while **{worst_sub}** earns the least (${by_sub.loc[worst_sub, 'Profit']:,.0f})."
)
if heavy_margin is not None:
    insight += f" Orders discounted 30%+ run at a **{heavy_margin:.1%}** margin versus **{cur['margin']:.1%}** overall."
st.info("💡 " + insight)

# ----------------------------------------------------------------------------
# Visuals
# ----------------------------------------------------------------------------
tab_trend, tab_compare, tab_rel, tab_drill = st.tabs(["📈 Trend", "📊 Comparison", "🔗 Relationship", "🧭 Drill-down"])

with tab_trend:
    monthly = filtered.groupby("Month")[["Sales", "Profit"]].sum().reset_index()
    fig = px.line(monthly, x="Month", y=["Sales", "Profit"], markers=True, title="Monthly revenue and profit")
    fig.update_layout(yaxis_title="USD", legend_title_text="", hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)

with tab_compare:
    left, right = st.columns(2)
    reg = by_region.reset_index().sort_values("Sales", ascending=False)
    left.plotly_chart(
        px.bar(reg, x="Region", y=["Sales", "Profit"], barmode="group", title="Revenue and profit by region").update_layout(legend_title_text="", yaxis_title="USD"),
        use_container_width=True,
    )
    sub = by_sub.reset_index().sort_values("Profit")
    sub["Result"] = sub["Profit"].apply(lambda v: "Profit" if v >= 0 else "Loss")
    right.plotly_chart(
        px.bar(sub, x="Profit", y="Sub-Category", orientation="h", color="Result", title="Profit by sub-category",
               color_discrete_map={"Profit": "#2ECC71", "Loss": "#E74C3C"}).update_layout(showlegend=False),
        use_container_width=True,
    )

with tab_rel:
    rel = filtered.groupby("Sub-Category").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"), Discount=("Discount", "mean"), Category=("Category", "first")).reset_index()
    rel["Margin"] = rel["Profit"] / rel["Sales"]
    fig = px.scatter(rel, x="Discount", y="Margin", size="Sales", color="Category", hover_name="Sub-Category",
                     title="Does discounting hurt margin? (bubble size = revenue)")
    fig.update_xaxes(tickformat=".0%", title="Average discount")
    fig.update_yaxes(tickformat=".0%", title="Profit margin")
    fig.add_hline(y=0, line_dash="dot")
    st.plotly_chart(fig, use_container_width=True)

with tab_drill:
    metric = st.radio("Size boxes by", ["Sales", "Profit"], horizontal=True)
    tree = filtered.groupby(["Region", "Category", "Sub-Category"], as_index=False)[metric].sum()
    tree = tree[tree[metric] > 0]  # treemap sizes must be positive
    if tree.empty:
        st.warning("No positive values to display for this selection.")
    else:
        st.plotly_chart(px.treemap(tree, path=["Region", "Category", "Sub-Category"], values=metric, title=f"{metric} by Region > Category > Sub-Category"), use_container_width=True)

# ----------------------------------------------------------------------------
# Download
# ----------------------------------------------------------------------------
st.divider()
with st.expander("View filtered data"):
    st.dataframe(filtered.drop(columns="Month"), use_container_width=True)
st.download_button(
    "⬇️ Download filtered data (CSV)",
    data=filtered.drop(columns="Month").to_csv(index=False).encode("utf-8"),
    file_name="filtered_data.csv",
    mime="text/csv",
)
