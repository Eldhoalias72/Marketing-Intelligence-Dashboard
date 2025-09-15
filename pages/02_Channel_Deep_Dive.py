import streamlit as st
import pandas as pd
import plotly.express as px
from helpers import load_data
from datetime import timedelta

# --- Page Configuration ---
st.set_page_config(layout="wide")

# --- Data Loading ---
marketing_df, _ = load_data()

# --- Page Title ---
st.title("🔶 Channel Performance Deep Dive")

# --- Sidebar Filters ---
st.sidebar.header("Filters")
min_date = marketing_df['date'].min()
max_date = marketing_df['date'].max()
date_range = st.sidebar.date_input("Select Date Range", value=(min_date, max_date), min_value=min_date, max_value=max_date)

# --- Date Range Validation ---
if len(date_range) == 1:
    st.warning("Only one date selected. Please select the other date to create a date range.")
    st.stop()
elif len(date_range) == 2:
    start_date, end_date = date_range
    start_date, end_date = pd.to_datetime(start_date), pd.to_datetime(end_date)
    
    if start_date == end_date:
        st.warning("You've selected a single day. Please select a date range of at least two days to view the dashboard.")
        st.stop()
else:
    st.warning("Please select a date range to view the dashboard.")
    st.stop()

st.sidebar.subheader("Channel Page Filters")
selected_platforms = st.sidebar.multiselect("Select Platform(s)", options=marketing_df['platform'].unique(), default=marketing_df['platform'].unique())
selected_states = st.sidebar.multiselect("Select State(s)", options=marketing_df['state'].unique(), default=marketing_df['state'].unique())

# --- Data Filtering ---
filtered_df = marketing_df[
    (marketing_df['date'] >= start_date) &
    (marketing_df['date'] <= end_date) &
    (marketing_df['platform'].isin(selected_platforms)) &
    (marketing_df['state'].isin(selected_states))
]

if filtered_df.empty:
    st.warning("No data available for the selected filters. Please adjust your selections.")
else:
    # --- Metric Calculations ---
    filtered_df['roas'] = filtered_df.apply(lambda row: row['attributed revenue'] / row['spend'] if row['spend'] > 0 else 0, axis=1)
    filtered_df['ctr'] = filtered_df.apply(lambda row: row['clicks'] / row['impression'] if row['impression'] > 0 else 0, axis=1)
    filtered_df['cpc'] = filtered_df.apply(lambda row: row['spend'] / row['clicks'] if row['clicks'] > 0 else 0, axis=1)

    # --- High-Level KPIs ---
    total_spend = filtered_df['spend'].sum()
    total_revenue = filtered_df['attributed revenue'].sum()
    total_impressions = filtered_df['impression'].sum()
    total_clicks = filtered_df['clicks'].sum()
    agg_roas = total_revenue / total_spend if total_spend > 0 else 0
    agg_ctr = total_clicks / total_impressions if total_impressions > 0 else 0

    st.subheader("Filtered Performance Summary")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Spend", f"${total_spend:,.0f}")
    col2.metric("Attributed Revenue", f"${total_revenue:,.0f}")
    col3.metric("Overall ROAS", f"{agg_roas:.2f}x")
    col4.metric("Overall CTR", f"{agg_ctr:.2%}")
    st.markdown("---")

    # --- Visualizations ---
    platform_agg = filtered_df.groupby('platform').agg({'spend': 'sum', 'attributed revenue': 'sum'}).reset_index()
    platform_agg['roas'] = platform_agg.apply(lambda row: row['attributed revenue'] / row['spend'] if row['spend'] > 0 else 0, axis=1)

    chart_col1, chart_col2 = st.columns(2)
    with chart_col1:
        st.subheader("Spend vs. Revenue", help="Compares the total ad spend to the directly attributed revenue for each selected platform.")
        fig_platform_spend_rev = px.bar(platform_agg, x='platform', y=['spend', 'attributed revenue'], barmode='group', template="plotly_white")
        st.plotly_chart(fig_platform_spend_rev, use_container_width=True)
    with chart_col2:
        st.subheader("ROAS by Platform", help="Compares the Return On Ad Spend (Attributed Revenue / Spend) for each platform. Higher is better.")
        fig_platform_roas = px.bar(platform_agg, x='platform', y='roas', template="plotly_white")
        fig_platform_roas.update_traces(marker_color='#2ca02c')
        st.plotly_chart(fig_platform_roas, use_container_width=True)

    st.subheader(
        "Campaign Efficiency (CPC vs. CTR)",
        help="""
        Each bubble is a campaign. **Ideal campaigns are in the top-left** (low cost per click, high click-through rate). **Inefficient campaigns are in the bottom-right**. Bubble size indicates total spend.
        """
    )
    fig_efficiency_scatter = px.scatter(
        filtered_df, x='cpc', y='ctr', size='spend', color='platform',
        hover_name='campaign', size_max=50, template="plotly_white",
        labels={'cpc': 'Cost Per Click ($)', 'ctr': 'Click-Through Rate (%)'}
    )
    fig_efficiency_scatter.update_layout(xaxis=dict(tickformat='$.2f'), yaxis=dict(tickformat='.2%'))
    st.plotly_chart(fig_efficiency_scatter, use_container_width=True)
    st.markdown("---")

    # --- Detailed Data View ---
    st.subheader("Detailed Campaign Data")
    display_cols = ['date', 'platform', 'campaign', 'state', 'tactic', 'spend', 'attributed revenue', 'roas', 'clicks', 'ctr', 'cpc', 'impression']
    formatted_df = filtered_df[display_cols].copy()
    for col in ['spend', 'attributed revenue', 'cpc']:
        formatted_df[col] = formatted_df[col].map('${:,.2f}'.format)
    formatted_df['roas'] = formatted_df['roas'].map('{:.2f}x'.format)
    formatted_df['ctr'] = formatted_df['ctr'].map('{:.2%}'.format)
    st.dataframe(formatted_df, use_container_width=True, height=350)

    # --- Metric Definitions Expander ---
    with st.expander("ℹ️ What do these metrics mean?"):
        st.markdown("""
        - **ROAS (Return On Ad Spend)**: Calculated as `Attributed Revenue / Spend`. It measures the revenue generated for every dollar spent on advertising.
        - **CTR (Click-Through Rate)**: Calculated as `Clicks / Impressions`. It's the percentage of people who saw your ad (impressions) and then clicked on it. A higher CTR often indicates a compelling ad.
        - **CPC (Cost Per Click)**: Calculated as `Spend / Clicks`. It's the average amount you pay for each click on your ad. Lower is generally better.
        """)