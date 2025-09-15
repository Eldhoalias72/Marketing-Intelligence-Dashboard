import streamlit as st
import pandas as pd
import plotly.express as px
from helpers import load_data
from datetime import timedelta

# --- Page Configuration ---
st.set_page_config(layout="wide")

# --- Data Loading ---
marketing_df, business_df = load_data()

# --- Page Title ---
st.title("🔶 Customer Acquisition Analysis")

# --- Sidebar Filters ---
st.sidebar.header("Filters")
min_date = business_df['date'].min()
max_date = business_df['date'].max()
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

# --- Data Aggregation and Filtering ---
daily_marketing_agg = marketing_df.groupby('date').agg({'spend': 'sum'}).reset_index()
df_merged = pd.merge(business_df, daily_marketing_agg, on='date', how='left').fillna(0)
period_length = (end_date - start_date).days + 1
prev_period_start = start_date - timedelta(days=period_length)
prev_period_end = start_date - timedelta(days=1)
current_period_df = df_merged[(df_merged['date'] >= start_date) & (df_merged['date'] <= end_date)]
prev_period_df = df_merged[(df_merged['date'] >= prev_period_start) & (df_merged['date'] <= prev_period_end)]

# --- KPI Calculations ---
# Current Period
new_customers_current = current_period_df['new_customers'].sum()
spend_current = current_period_df['spend'].sum()
cac_current = spend_current / new_customers_current if new_customers_current > 0 else 0
new_orders_current = current_period_df['new_orders'].sum()
total_orders_current = current_period_df['orders'].sum()
new_cust_order_ratio_current = new_orders_current / total_orders_current if total_orders_current > 0 else 0

# Previous Period
new_customers_prev = prev_period_df['new_customers'].sum()
spend_prev = prev_period_df['spend'].sum()
cac_prev = spend_prev / new_customers_prev if new_customers_prev > 0 else 0
new_orders_prev = prev_period_df['new_orders'].sum()
total_orders_prev = prev_period_df['orders'].sum()
new_cust_order_ratio_prev = new_orders_prev / total_orders_prev if total_orders_prev > 0 else 0

# Deltas
def calculate_delta(current, previous):
    if previous == 0: return None
    return ((current - previous) / previous) * 100

delta_new_customers = calculate_delta(new_customers_current, new_customers_prev)
delta_cac = calculate_delta(cac_current, cac_prev)
delta_ratio = calculate_delta(new_cust_order_ratio_current, new_cust_order_ratio_prev)

# --- Display KPIs ---
st.subheader("High-Level Acquisition Metrics")
col1, col2, col3 = st.columns(3)
col1.metric("Total New Customers", f"{new_customers_current:,}", f"{delta_new_customers:.1f}%" if delta_new_customers is not None else "N/A")
col2.metric("Blended CAC", f"${cac_current:.2f}", f"{delta_cac:.1f}%" if delta_cac is not None else "N/A", delta_color="inverse")
col3.metric("New Customer Order Ratio", f"{new_cust_order_ratio_current:.1%}", f"{delta_ratio:.1f}%" if delta_ratio is not None else "N/A")
st.markdown("---")

# --- Chart Calculations ---
current_period_df['daily_cac'] = current_period_df.apply(lambda row: row['spend'] / row['new_customers'] if row['new_customers'] > 0 else 0, axis=1)
current_period_df['cac_7day_ma'] = current_period_df['daily_cac'].rolling(window=7).mean()
current_period_df['gp_per_new_customer'] = current_period_df.apply(lambda row: row['gross_profit'] / row['new_customers'] if row['new_customers'] > 0 else 0, axis=1)
current_period_df['gp_per_new_customer_7day_ma'] = current_period_df['gp_per_new_customer'].rolling(window=7).mean()

# --- Visualizations ---
st.subheader(
    "Blended CAC Trend",
    help="Shows the daily cost to acquire a new customer. The orange line (7-day moving average) helps visualize the trend more clearly. A downward trend is ideal."
)
fig_cac = px.line(current_period_df, x='date', y=['daily_cac', 'cac_7day_ma'], labels={'value': 'CAC ($)', 'date': 'Date', 'variable': 'Metric'}, template="plotly_white")
fig_cac.for_each_trace(lambda t: t.update(name='Daily CAC' if t.name == 'daily_cac' else 'CAC 7 day MA'))
fig_cac.update_layout(legend=dict(x=0.01, y=0.98, bordercolor='lightgray', borderwidth=1))
st.plotly_chart(fig_cac, use_container_width=True)

col_chart1, col_chart2 = st.columns(2)
with col_chart1:
    st.subheader("New Customer Volume", help="Shows the number of new customers acquired each day.")
    fig_new_customers = px.bar(current_period_df, x='date', y='new_customers', template="plotly_white")
    st.plotly_chart(fig_new_customers, use_container_width=True)
with col_chart2:
    st.subheader("Profitability per New Customer", help="Shows the gross profit generated per new customer. Ideally, this should be consistently higher than your CAC.")
    fig_gp_per_customer = px.line(current_period_df, x='date', y=['gp_per_new_customer', 'gp_per_new_customer_7day_ma'], labels={'value': 'Gross Profit ($)', 'date': 'Date', 'variable': 'Metric'}, template="plotly_white")
    fig_gp_per_customer.for_each_trace(lambda t: t.update(name='GP' if t.name == 'gp_per_new_customer' else 'GP 7 day MA'))
    st.plotly_chart(fig_gp_per_customer, use_container_width=True)

# --- Metric Definitions Expander ---
with st.expander("ℹ️ What do these metrics mean?"):
    st.markdown("""
    - **Total New Customers**: The total count of first-time customers acquired within the selected date range.
    - **Blended CAC (Customer Acquisition Cost)**: Calculated as `Total Marketing Spend / Total New Customers`. This is the average cost to acquire one new customer across all channels, including organic effects.
    - **New Customer Order Ratio**: Calculated as `New Orders / Total Orders`. This shows the percentage of all transactions that are coming from brand-new customers, indicating business growth.
    - **Profitability per New Customer**: Calculated as `Gross Profit / New Customers`. This metric shows the immediate profit generated from a new customer, which is essential for understanding the sustainability of the acquisition strategy.
    """)