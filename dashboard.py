"""
========================================================
 📊 Price Tracker — Streamlit Dashboard
 Run with: streamlit run dashboard.py
========================================================
"""

import sqlite3
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

DB_PATH = Path("output/prices.db")

# ── Page Config ────────────────────────────────────────
st.set_page_config(
    page_title = "📊 Price Tracker Dashboard",
    page_icon  = "📊",
    layout     = "wide",
)

# ── Load Data ──────────────────────────────────────────
@st.cache_data(ttl=60)
def load_data():
    if not DB_PATH.exists():
        return pd.DataFrame()
    conn = sqlite3.connect(DB_PATH)
    df   = pd.read_sql_query(
        "SELECT * FROM prices ORDER BY scraped_at DESC", conn
    )
    conn.close()
    df["scraped_at"] = pd.to_datetime(df["scraped_at"])
    return df


df = load_data()

# ── Header ─────────────────────────────────────────────
st.title("📊 Product Price Tracker")
st.caption("Tracks price changes over time • Auto-refreshes every 60 seconds")

if df.empty:
    st.warning("⚠️ No data yet. Run `python scraper.py` first.")
    st.stop()

# ── KPI Cards ──────────────────────────────────────────
latest = df.sort_values("scraped_at").groupby("title").last().reset_index()

col1, col2, col3, col4 = st.columns(4)
col1.metric("📚 Total Books Tracked", len(latest))
col2.metric("💰 Avg Price",           f"£{latest['price'].mean():.2f}")
col3.metric("💸 Cheapest",            f"£{latest['price'].min():.2f}")
col4.metric("💎 Most Expensive",      f"£{latest['price'].max():.2f}")

st.divider()

# ── Price Distribution ─────────────────────────────────
col_a, col_b = st.columns(2)

with col_a:
    st.subheader("📈 Price Distribution")
    fig = px.histogram(
        latest, x="price", nbins=20,
        color_discrete_sequence=["#2E75B6"],
        labels={"price": "Price (£)", "count": "Number of Books"},
    )
    fig.update_layout(showlegend=False, height=350)
    st.plotly_chart(fig, use_container_width=True)

with col_b:
    st.subheader("⭐ Ratings Breakdown")
    rating_counts = latest["rating"].value_counts().sort_index()
    fig2 = px.bar(
        x=rating_counts.index,
        y=rating_counts.values,
        labels={"x": "Star Rating", "y": "Number of Books"},
        color=rating_counts.values,
        color_continuous_scale="Blues",
    )
    fig2.update_layout(showlegend=False, height=350, coloraxis_showscale=False)
    st.plotly_chart(fig2, use_container_width=True)

st.divider()

# ── Price History (if multiple runs) ───────────────────
runs = df["scraped_at"].dt.date.nunique()
if runs > 1:
    st.subheader("📉 Price History — Top 10 Books")
    top_titles = latest.nlargest(10, "price")["title"].tolist()
    history_df = df[df["title"].isin(top_titles)]
    fig3 = px.line(
        history_df, x="scraped_at", y="price",
        color="title", markers=True,
        labels={"scraped_at": "Date", "price": "Price (£)", "title": "Book"},
    )
    fig3.update_layout(height=400, legend=dict(orientation="h", y=-0.3))
    st.plotly_chart(fig3, use_container_width=True)
    st.divider()

# ── Price Drop Alerts ──────────────────────────────────
st.subheader("🔔 Price Drop Alerts")

conn = sqlite3.connect(DB_PATH)
drops_query = """
    WITH ranked AS (
        SELECT title, price, scraped_at,
               ROW_NUMBER() OVER (PARTITION BY title ORDER BY scraped_at DESC) AS rn
        FROM prices
    ),
    latest   AS (SELECT title, price FROM ranked WHERE rn = 1),
    previous AS (SELECT title, price FROM ranked WHERE rn = 2)
    SELECT l.title,
           ROUND(p.price, 2) AS old_price,
           ROUND(l.price, 2) AS new_price,
           ROUND(p.price - l.price, 2)              AS drop_amount,
           ROUND((p.price - l.price)/p.price*100, 1) AS drop_pct
    FROM latest l
    JOIN previous p ON l.title = p.title
    WHERE l.price < p.price
    ORDER BY drop_pct DESC
"""
drops = pd.read_sql_query(drops_query, conn)
conn.close()

if drops.empty:
    st.info("ℹ️ No price drops detected yet. Run the scraper again tomorrow to compare.")
else:
    st.success(f"🎉 {len(drops)} price drop(s) detected!")
    st.dataframe(
        drops.rename(columns={
            "title"      : "Book Title",
            "old_price"  : "Old Price (£)",
            "new_price"  : "New Price (£)",
            "drop_amount": "Drop (£)",
            "drop_pct"   : "Drop (%)",
        }),
        use_container_width=True, hide_index=True,
    )

st.divider()

# ── Full Data Table ─────────────────────────────────────
st.subheader("📋 All Books — Latest Prices")
search = st.text_input("🔍 Search by title", "")
display_df = latest.copy()
if search:
    display_df = display_df[
        display_df["title"].str.contains(search, case=False, na=False)
    ]

st.dataframe(
    display_df[["title", "price", "rating", "availability", "scraped_at"]]
    .rename(columns={
        "title"       : "Title",
        "price"       : "Price (£)",
        "rating"      : "Rating ⭐",
        "availability": "Availability",
        "scraped_at"  : "Last Checked",
    })
    .sort_values("Price (£)"),
    use_container_width=True, hide_index=True,
)

st.caption(f"Data from {DB_PATH} • {len(df)} total records across {runs} scrape run(s)")
