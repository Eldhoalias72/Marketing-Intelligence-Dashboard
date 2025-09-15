import streamlit as st
import pandas as pd
import os

@st.cache_data # This decorator caches the data so it's not reloaded on every interaction.
def load_data():
    """
    Loads all data from the /data directory, preprocesses it, and returns
    a dictionary of dataframes.
    """
    # --- Load Marketing Data ---
    platforms = {
        'Facebook': 'Facebook.csv',
        'Google': 'Google.csv',
        'TikTok': 'TikTok.csv'
    }
    marketing_dfs = []
    for platform, filename in platforms.items():
        path = os.path.join('data', filename)
        df = pd.read_csv(path)
        df['platform'] = platform # Add a platform column
        marketing_dfs.append(df)

    # Combine all marketing data into one DataFrame
    marketing_df = pd.concat(marketing_dfs, ignore_index=True)

    # --- Load Business Data ---
    business_path = os.path.join('data', 'business.csv')
    business_df = pd.read_csv(business_path)

    # --- Data Cleaning & Preprocessing ---
    # Clean column names in business_df
    business_df.columns = [
        'date', 'orders', 'new_orders', 'new_customers',
        'total_revenue', 'gross_profit', 'cogs'
    ]

    # Convert date columns to datetime objects
    marketing_df['date'] = pd.to_datetime(marketing_df['date'])
    business_df['date'] = pd.to_datetime(business_df['date'])
    
    # Ensure numeric columns are numeric, handling potential errors
    numeric_cols_marketing = ['impression', 'clicks', 'spend', 'attributed revenue']
    for col in numeric_cols_marketing:
        marketing_df[col] = pd.to_numeric(marketing_df[col], errors='coerce').fillna(0)
    
    return marketing_df, business_df