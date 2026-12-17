from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

DB_PATH = Path("data/warehouse.duckdb")

st.set_page_config(
    page_title="Macro-Fiscal & FX Risk Tracker",
    page_icon="📊",
    layout="wide",
)


@st.cache_data(ttl=300)
def load_mart_data() -> pd.DataFrame:
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        df = con.execute("""
            SELECT
                record_date,
                base,
                quote,
                rate,
                daily_return,
                rolling_30d_volatility,
                tot_pub_debt_out_amt,
                debt_change_1d,
                avg_treasury_interest_rate
            FROM mart_macro_fx_volatility
            ORDER BY record_date ASC, quote ASC
        """).df()
    df["record_date"] = pd.to_datetime(df["record_date"]).dt.date
    return df


@st.cache_data(ttl=300)
def load_pipeline_runs() -> pd.DataFrame | None:
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        try:
            return con.execute("""
                SELECT
                    run_id,
                    started_at,
                    rows_extracted,
                    rows_loaded,
                    dbt_tests_passed,
                    duration_ms,
                    status
                FROM ops.pipeline_runs
                ORDER BY started_at DESC
                LIMIT 20
            """).df()
        except duckdb.CatalogException:
            return None


def render_dual_axis_chart(
    df: pd.DataFrame,
    left_col: str,
    left_title: str,
    left_color: str,
    right_col: str = "rolling_30d_volatility",
    right_title: str = "30D Rolling Volatility",
    right_color: str = "#d62728",
) -> None:
    chart_df = df[["record_date", left_col, right_col]].copy()
    chart_df["record_date"] = pd.to_datetime(chart_df["record_date"])

    spec = {
        "layer": [
            {
                "mark": {"type": "line", "color": left_color, "strokeWidth": 2},
                "encoding": {
                    "x": {"field": "record_date", "type": "temporal", "title": "Date"},
                    "y": {
                        "field": left_col,
                        "type": "quantitative",
                        "title": left_title,
                        "scale": {"zero": False},
                        "axis": {"titleColor": left_color},
                    },
                    "tooltip": [
                        {"field": "record_date", "type": "temporal", "title": "Date"},
                        {"field": left_col, "type": "quantitative", "title": left_title, "format": ",.2f"},
                    ],
                },
            },
            {
                "mark": {"type": "line", "color": right_color, "strokeWidth": 2, "strokeDash": [4, 2]},
                "encoding": {
                    "x": {"field": "record_date", "type": "temporal"},
                    "y": {
                        "field": right_col,
                        "type": "quantitative",
                        "title": right_title,
                        "scale": {"zero": False},
                        "axis": {"titleColor": right_color, "orient": "right"},
                    },
                    "tooltip": [
                        {"field": "record_date", "type": "temporal", "title": "Date"},
                        {"field": right_col, "type": "quantitative", "title": right_title, "format": ".6f"},
                    ],
                },
            },
        ],
        "resolve": {"scale": {"y": "independent"}},
        "height": 340,
    }
    st.vega_lite_chart(chart_df, spec, use_container_width=True)


def main() -> None:
    st.title("📊 Macro-Fiscal & FX Risk Tracker")
    st.caption(
        "Tracking U.S. Treasury public debt & average interest rates against "
        "USD FX 30-day rolling volatility."
    )

    if not DB_PATH.exists():
        st.error(
            f"Warehouse database not found at `{DB_PATH}`. "
            "Run `make extract && make transform` first."
        )
        st.stop()

    try:
        df = load_mart_data()
    except duckdb.CatalogException:
        st.error(
            "Table `mart_macro_fx_volatility` was not found in DuckDB. "
            "Run `make transform` to build the dbt models."
        )
        st.stop()

    if df.empty:
        st.warning("No data available in `mart_macro_fx_volatility`.")
        st.stop()

    # Sidebar filters
    st.sidebar.header("Filters")
    quotes = sorted(df["quote"].dropna().unique().tolist())
    selected_quote = st.sidebar.selectbox("Quote Currency (Base: USD)", quotes)

    min_date = df["record_date"].min()
    max_date = df["record_date"].max()
    date_range = st.sidebar.date_input(
        "Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_date, end_date = date_range
    else:
        start_date, end_date = min_date, max_date

    filtered_df = df[
        (df["quote"] == selected_quote)
        & (df["record_date"] >= start_date)
        & (df["record_date"] <= end_date)
    ].sort_values("record_date")

    if filtered_df.empty:
        st.warning("No records match the selected currency and date range.")
        st.stop()

    latest = filtered_df.iloc[-1]

    # KPI Cards
    col1, col2, col3, col4 = st.columns(4)

    debt_val = (
        f"${latest['tot_pub_debt_out_amt'] / 1e12:,.2f}T"
        if pd.notna(latest["tot_pub_debt_out_amt"])
        else "N/A"
    )
    debt_delta = (
        f"{latest['debt_change_1d'] / 1e9:+,.2f}B (1D)"
        if pd.notna(latest["debt_change_1d"])
        else None
    )
    col1.metric("U.S. Public Debt", debt_val, delta=debt_delta)

    interest_val = (
        f"{latest['avg_treasury_interest_rate']:.3f}%"
        if pd.notna(latest["avg_treasury_interest_rate"])
        else "N/A"
    )
    col2.metric("Avg Treasury Interest Rate", interest_val)

    fx_val = f"{latest['rate']:,.4f}" if pd.notna(latest["rate"]) else "N/A"
    fx_delta = (
        f"{latest['daily_return'] * 100:+.3f}% (1D)"
        if pd.notna(latest["daily_return"])
        else None
    )
    col3.metric(f"USD / {selected_quote}", fx_val, delta=fx_delta)

    vol_val = (
        f"{latest['rolling_30d_volatility'] * 100:.4f}%"
        if pd.notna(latest["rolling_30d_volatility"])
        else "N/A"
    )
    col4.metric("30D Rolling Volatility", vol_val)

    st.divider()

    # Charts
    left_chart_col, right_chart_col = st.columns(2)
    with left_chart_col:
        st.subheader(f"Public Debt vs. USD/{selected_quote} 30D Volatility")
        render_dual_axis_chart(
            filtered_df,
            left_col="tot_pub_debt_out_amt",
            left_title="Total Public Debt (USD)",
            left_color="#1f77b4",
        )

    with right_chart_col:
        st.subheader(f"Avg Interest Rate vs. USD/{selected_quote} 30D Volatility")
        render_dual_axis_chart(
            filtered_df,
            left_col="avg_treasury_interest_rate",
            left_title="Avg Interest Rate (%)",
            left_color="#2ca02c",
        )

    st.subheader(f"USD / {selected_quote} Exchange Rate")
    fx_chart_df = filtered_df.set_index("record_date")[["rate"]]
    st.line_chart(fx_chart_df)

    st.divider()

    # Pipeline Observability
    st.subheader("Pipeline Run History (`ops.pipeline_runs`)")
    ops_df = load_pipeline_runs()
    if ops_df is None or ops_df.empty:
        st.info(
            "No pipeline run records found in `ops.pipeline_runs`. "
            "Run `uv run python -m src.ops.pipeline_runs` after a dbt build to record metrics."
        )
    else:
        st.dataframe(ops_df, use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
