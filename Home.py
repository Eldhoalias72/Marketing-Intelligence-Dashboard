import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from helpers import load_data
from datetime import timedelta

# --- Page Configuration ---
st.set_page_config(
    page_title="Marketing Intelligence Dashboard",
    page_icon="🔶",
    layout="wide"
)


# --- Data Loading ---
marketing_df, business_df = load_data()

# --- Page Title ---
st.title("🔶 Marketing Intelligence Dashboard")
st.markdown("### Executive Overview")

# --- Sidebar Filters ---
st.sidebar.header("Filters")
min_date = business_df['date'].min()
max_date = business_df['date'].max()

date_range = st.sidebar.date_input(
    "Select Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

# --- Date Range Validation ---
if len(date_range) == 1:
    st.warning("Only one date selected. Please select the other date to create a date range.")
    st.stop()
elif len(date_range) == 2:
    start_date, end_date = date_range
    start_date = pd.to_datetime(start_date)
    end_date = pd.to_datetime(end_date)
    
    if start_date == end_date:
        st.warning("You've selected a single day. Please select a date range of at least two days to view the dashboard.")
        st.stop()
else:
    st.warning("Please select a date range to view the dashboard.")
    st.stop()

# --- Data Filtering and Aggregation ---
daily_marketing_agg = marketing_df.groupby('date').agg({
    'spend': 'sum',
    'attributed revenue': 'sum'
}).reset_index()

df_merged = pd.merge(
    business_df,
    daily_marketing_agg,
    on='date',
    how='left'
).fillna(0)

# --- Previous Period Calculation ---
period_length = (end_date - start_date).days + 1
prev_period_start = start_date - timedelta(days=period_length)
prev_period_end = start_date - timedelta(days=1)

current_period_df = df_merged[(df_merged['date'] >= start_date) & (df_merged['date'] <= end_date)]
prev_period_df = df_merged[(df_merged['date'] >= prev_period_start) & (df_merged['date'] <= prev_period_end)]

# --- KPI Calculations ---
total_revenue_current = current_period_df['total_revenue'].sum()
gross_profit_current = current_period_df['gross_profit'].sum()
marketing_spend_current = current_period_df['spend'].sum()
mer_current = total_revenue_current / marketing_spend_current if marketing_spend_current > 0 else 0

total_revenue_prev = prev_period_df['total_revenue'].sum()
gross_profit_prev = prev_period_df['gross_profit'].sum()
marketing_spend_prev = prev_period_df['spend'].sum()
mer_prev = total_revenue_prev / marketing_spend_prev if marketing_spend_prev > 0 else 0

def calculate_delta(current, previous):
    if previous == 0: return None
    return ((current - previous) / previous) * 100

delta_revenue = calculate_delta(total_revenue_current, total_revenue_prev)
delta_profit = calculate_delta(gross_profit_current, gross_profit_prev)
delta_spend = calculate_delta(marketing_spend_current, marketing_spend_prev)
delta_mer = calculate_delta(mer_current, mer_prev)

# --- Display KPIs ---
st.subheader(f"Performance for {start_date.strftime('%d %b, %Y')} to {end_date.strftime('%d %b, %Y')}")
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Revenue", f"${total_revenue_current:,.0f}", f"{delta_revenue:.1f}% vs. prior period" if delta_revenue is not None else "N/A")
col2.metric("Gross Profit", f"${gross_profit_current:,.0f}", f"{delta_profit:.1f}% vs. prior period" if delta_profit is not None else "N/A")
col3.metric("Marketing Spend", f"${marketing_spend_current:,.0f}", f"{delta_spend:.1f}% vs. prior period" if delta_spend is not None else "N/A")
col4.metric("Blended ROAS (MER)", f"{mer_current:.2f}x", f"{delta_mer:.1f}% vs. prior period" if delta_mer is not None else "N/A")
st.markdown("---")

# --- Visualizations ---
st.subheader(
    "Revenue & Spend Over Time",
    help="This chart shows the daily total revenue (blue bars) against the daily marketing spend (orange line). Use this to spot correlations between spending and revenue."
)
fig_revenue_spend = go.Figure()
fig_revenue_spend.add_trace(go.Bar(x=current_period_df['date'], y=current_period_df['total_revenue'], name='Total Revenue', marker_color='#1f77b4'))
fig_revenue_spend.add_trace(go.Scatter(x=current_period_df['date'], y=current_period_df['spend'], name='Marketing Spend', mode='lines+markers', yaxis='y2', line=dict(color='#ff7f0e', width=3)))
fig_revenue_spend.update_layout(
    yaxis=dict(title='Total Revenue ($)'),
    yaxis2=dict(title='Marketing Spend ($)', overlaying='y', side='right'),
    legend=dict(x=0.01, y=0.98, bordercolor='lightgray', borderwidth=1),
    template="plotly_white"
)
st.plotly_chart(fig_revenue_spend, use_container_width=True)

col_chart1, col_chart2 = st.columns(2)
with col_chart1:
    st.subheader(
        "Blended ROAS (MER) Trend",
        help="Blended ROAS, or Marketing Efficiency Ratio (MER), is the total revenue divided by the total marketing spend. The orange line is a 7-day moving average to show the underlying trend."
    )
    current_period_df['blended_roas'] = current_period_df['total_revenue'] / current_period_df['spend'].replace(0, pd.NA)
    current_period_df['roas_7day_ma'] = current_period_df['blended_roas'].rolling(window=7).mean()
    fig_roas = px.line(current_period_df, x='date', y=['blended_roas', 'roas_7day_ma'], labels={'value': 'Blended ROAS', 'date': 'Date', 'variable': 'Metric'}, template="plotly_white")
    fig_roas.for_each_trace(lambda t: t.update(name='Blended ROAS' if t.name == 'blended_roas' else 'ROAS 7 day MA'))
    fig_roas.update_layout(legend=dict(x=0.01, y=0.98, bordercolor='lightgray', borderwidth=1))
    st.plotly_chart(fig_roas, use_container_width=True)

with col_chart2:
    st.subheader(
        "Customer Order Mix",
        help="This chart shows the daily volume of orders from new customers versus returning customers. A growing base of returning customers is a sign of a healthy, sustainable business."
    )
    current_period_df['returning_orders'] = current_period_df['orders'] - current_period_df['new_orders']
    fig_customer_mix = px.area(current_period_df, x='date', y=['new_orders', 'returning_orders'], labels={'value': 'Number of Orders', 'date': 'Date', 'variable': 'Customer Type'}, template="plotly_white")
    fig_customer_mix.for_each_trace(lambda t: t.update(name='New Order' if t.name == 'new_orders' else 'Returning Order'))
    fig_customer_mix.update_layout(legend=dict(x=0.01, y=0.98, bordercolor='lightgray', borderwidth=1))
    st.plotly_chart(fig_customer_mix, use_container_width=True)

# --- Metric Explanations ---
with st.expander("ℹ️ What do these metrics mean?"):
    st.markdown("""
    - **Total Revenue**: The total amount of income generated from sales of goods or services.
    - **Gross Profit**: The profit a company makes after deducting the costs associated with making and selling its products (Cost of Goods Sold - COGS). It is calculated as `Total Revenue - COGS`.
    - **Marketing Spend**: The total amount of money spent on advertising across all platforms.
    - **Blended ROAS (MER)**: Stands for Marketing Efficiency Ratio. It's a crucial top-level metric calculated as `Total Revenue / Total Marketing Spend`. It shows the overall return generated by marketing, including organic and unattributed sales.
    """)