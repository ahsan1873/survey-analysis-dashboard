import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Survey Dashboard", layout="wide")


@st.cache_data
def load():
    return pd.read_csv("clean_data.csv")


df = load()

# Keep the original dataset schema, while ensuring the manual form has
# the two requested first fields.
def find_column(frame, wanted):
    return next((c for c in frame.columns if c.strip().lower() == wanted.lower()), None)


gender_col = find_column(df, "gender")
group_col = find_column(df, "group")

if gender_col is None:
    gender_col = "Gender"
    df[gender_col] = ""
if group_col is None:
    group_col = "Group"
    df[group_col] = ""

dashboard_tab, manual_tab = st.tabs(["📊 Dashboard", "➕ Add Data Manually"])

with manual_tab:
    st.header("Add a Survey Response")
    st.write("Enter the respondent's details in order. Gender and Group come first.")

    # Fields are shown vertically, one after another, in the same order as
    # the dataset, excluding Gender and Group which are always first.
    other_columns = [c for c in df.columns if c not in (gender_col, group_col)]
    values = {}

    with st.form("manual_response_form", clear_on_submit=True):
        gender_options = ["Male", "Female", "Other", "Prefer not to say"]
        existing_genders = [
            str(v) for v in df[gender_col].dropna().unique()
            if str(v).strip() and str(v) not in gender_options
        ]
        gender_options += existing_genders
        values[gender_col] = st.selectbox("1. Gender", gender_options)

        existing_groups = sorted(
            str(v) for v in df[group_col].dropna().unique() if str(v).strip()
        )
        if existing_groups:
            selected_group = st.selectbox("2. Group", existing_groups)
            new_group = st.text_input("Or enter a new group (optional)")
            values[group_col] = new_group.strip() if new_group.strip() else selected_group
        else:
            values[group_col] = st.text_input("2. Group")

        st.divider()
        st.subheader("Additional details")

        for index, column in enumerate(other_columns, start=3):
            label = column.replace("_", " ").strip().title()
            series = df[column]
            if pd.api.types.is_bool_dtype(series):
                values[column] = st.selectbox(
                    f"{index}. {label}", [True, False], format_func=lambda x: "Yes" if x else "No"
                )
            elif pd.api.types.is_numeric_dtype(series):
                if pd.api.types.is_integer_dtype(series):
                    values[column] = st.number_input(
                        f"{index}. {label}", value=0, step=1, format="%d"
                    )
                else:
                    values[column] = st.number_input(
                        f"{index}. {label}", value=0.0, step=0.1, format="%.2f"
                    )
            else:
                options = sorted(
                    str(v) for v in series.dropna().unique() if str(v).strip()
                )
                if 0 < len(options) <= 20:
                    selected = st.selectbox(f"{index}. {label}", options)
                    custom_value = st.text_input(f"Or enter a different {label.lower()} (optional)")
                    values[column] = custom_value.strip() if custom_value.strip() else selected
                else:
                    values[column] = st.text_input(f"{index}. {label}")

        submitted = st.form_submit_button("Save Response", type="primary")

    if submitted:
        if not str(values.get(group_col, "")).strip():
            st.error("Please enter or select a group before saving.")
        else:
            new_row = {}
            for column in df.columns:
                value = values.get(column, "")
                # Preserve numeric column types when adding the new response.
                if column in df.columns and pd.api.types.is_numeric_dtype(df[column]):
                    value = pd.to_numeric(value, errors="coerce")
                new_row[column] = value

            updated_df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
            updated_df.to_csv("clean_data.csv", index=False)
            load.clear()
            st.success("Response saved successfully. The dashboard data has been updated.")
            st.rerun()

with dashboard_tab:
    df = load()
    num_cols = df.select_dtypes("number").columns.tolist()
    cat_cols = [
        c for c in df.select_dtypes(exclude=["number"]).columns
        if df[c].nunique() <= 20
    ]

    # Filters
    f = df.copy()
    with st.popover("☰ Filters"):
        for c in cat_cols:
            opts = sorted(df[c].astype(str).unique())
            sel = st.multiselect(
                c.replace("_", " ").title(), opts, default=opts, key=f"f_{c}"
            )
            f = f[f[c].astype(str).isin(sel)]

    st.title("📊 Survey Analytics Dashboard")

    active = [c for c in cat_cols if f[c].nunique() < df[c].nunique()]
    st.caption(
        "Filters: " + (
            ", ".join(
                f"{c}: {', '.join(sorted(f[c].astype(str).unique()))}"
                for c in active
            ) if active else "All responses (open ☰ Filters to narrow down)"
        )
    )

    k1, k2, k3 = st.columns(3)
    k1.metric("Responses", len(f))
    if num_cols:
        k2.metric(
            f"Avg {num_cols[0]}",
            round(f[num_cols[0]].mean(), 2) if len(f) else "-"
        )
    if cat_cols:
        k3.metric(
            f"Top {cat_cols[0]}",
            f[cat_cols[0]].mode()[0] if len(f) else "-"
        )

    tab1, tab2, tab3, tab4 = st.tabs(
        ["Overview", "Distributions", "Relationships", "Survey data"]
    )

    with tab1:
        if cat_cols and len(f):
            c = st.selectbox("Category", cat_cols, key="c1")
            vc = f[c].value_counts().reset_index()
            vc.columns = [c, "count"]
            a, b = st.columns(2)
            a.plotly_chart(px.bar(vc, x=c, y="count", color=c), use_container_width=True)
            b.plotly_chart(
                px.pie(vc, names=c, values="count", hole=0.4),
                use_container_width=True
            )
        st.subheader("Survey responses")
        st.dataframe(f.head(10), use_container_width=True)

    with tab2:
        if num_cols and len(f):
            n = st.selectbox("Numeric column", num_cols, key="n1")
            g = st.selectbox("Group by (optional)", [None] + cat_cols, key="g1")
            st.plotly_chart(
                px.histogram(f, x=n, color=g, marginal="box", nbins=30),
                use_container_width=True
            )

    with tab3:
        if len(num_cols) >= 2 and len(f):
            x = st.selectbox("X", num_cols, index=0)
            y = st.selectbox("Y", num_cols, index=1)
            col = st.selectbox("Color by", [None] + cat_cols, key="col")
            st.plotly_chart(px.scatter(f, x=x, y=y, color=col), use_container_width=True)
            st.plotly_chart(
                px.imshow(
                    f[num_cols].corr(), text_auto=".2f",
                    color_continuous_scale="RdBu_r"
                ),
                use_container_width=True
            )

    with tab4:
        st.dataframe(f, use_container_width=True)
        st.download_button(
            "Download filtered CSV", f.to_csv(index=False), "filtered.csv"
        )
