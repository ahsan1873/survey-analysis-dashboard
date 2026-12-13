from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Survey Dashboard", layout="wide")


DATA_FILE = Path(__file__).parent / "clean_data.csv"


@st.cache_data
def load(source):
    data = pd.read_csv(source)
    text_cols = data.select_dtypes(exclude=["number"]).columns
    data[text_cols] = data[text_cols].fillna("Missing")
    return data


if DATA_FILE.exists():
    df = load(DATA_FILE)
else:
    uploaded = st.file_uploader("Upload your survey CSV", type="csv")
    if uploaded is None:
        st.info("Upload a CSV file to see the dashboard.")
        st.stop()
    df = load(uploaded)

num_cols = df.select_dtypes("number").columns.tolist()
cat_cols = [c for c in df.select_dtypes(exclude=["number"]).columns if df[c].nunique() <= 20]

# Top-left menu button with all filters
f = df.copy()
with st.popover("☰ Filters"):
    for c in cat_cols:
        opts = sorted(df[c].astype(str).unique())
        sel = st.multiselect(c.replace("_", " ").title(), opts, default=opts, key=f"f_{c}")
        f = f[f[c].astype(str).isin(sel)]

st.title("📊 Survey Analytics Dashboard")

# Filter tags
active = [c for c in cat_cols if f[c].nunique() < df[c].nunique()]
st.caption(
    "Filters: " + (", ".join(f"{c}: {', '.join(sorted(f[c].astype(str).unique()))}" for c in active)
                   if active else "All responses (open ☰ Filters to narrow down)")
)

# Key numbers
k1, k2, k3 = st.columns(3)
k1.metric("Responses", len(f))
if num_cols:
    k2.metric(f"Avg {num_cols[0]}", round(f[num_cols[0]].mean(), 2) if len(f) else "-")
if cat_cols:
    k3.metric(f"Top {cat_cols[0]}", f[cat_cols[0]].mode()[0] if len(f) else "-")

tab1, tab2, tab3, tab4 = st.tabs(["Overview", "Distributions", "Relationships", "Survey data"])

with tab1:
    if cat_cols and len(f):
        c = st.selectbox("Category", cat_cols, key="c1")
        vc = f[c].value_counts().reset_index()
        vc.columns = [c, "count"]
        a, b = st.columns(2)
        a.plotly_chart(px.bar(vc, x=c, y="count", color=c), width="stretch")
        b.plotly_chart(px.pie(vc, names=c, values="count", hole=0.4), width="stretch")
    st.subheader("Survey responses")
    st.dataframe(f.head(10), width="stretch")

with tab2:
    if num_cols and len(f):
        n = st.selectbox("Numeric column", num_cols, key="n1")
        g = st.selectbox("Group by (optional)", [None] + cat_cols, key="g1")
        st.plotly_chart(px.histogram(f, x=n, color=g, marginal="box", nbins=30), width="stretch")

with tab3:
    if len(num_cols) >= 2 and len(f):
        x = st.selectbox("X", num_cols, index=0)
        y = st.selectbox("Y", num_cols, index=1)
        col = st.selectbox("Color by", [None] + cat_cols, key="col")
        st.plotly_chart(px.scatter(f, x=x, y=y, color=col), width="stretch")
        st.plotly_chart(px.imshow(f[num_cols].corr(), text_auto=".2f",
                                  color_continuous_scale="RdBu_r"), width="stretch")

with tab4:
    st.dataframe(f, width="stretch")
    st.download_button("Download filtered CSV", f.to_csv(index=False), "filtered.csv")

