import os
import pandas as pd
import streamlit as st
import requests
from .lib import parse_date

SAP_DATA_URL = os.getenv('SAP_DATA_URL')
SAP_USER = os.getenv('SAP_USER')
SAP_PASSWORD = os.getenv('SAP_PASSWORD')

@st.cache_data(ttl=3600, show_spinner="Fetching sales data from SAP...")
def fetch_sales_data() -> pd.DataFrame:
    if not SAP_DATA_URL or not SAP_USER or not SAP_PASSWORD:
        raise ValueError("SAP_DATA_URL, SAP_USER, and SAP_PASSWORD must be set in environment variables.")

    response = requests.get(SAP_DATA_URL, auth=(SAP_USER, SAP_PASSWORD))
    response.raise_for_status()
    data = response.json()
    records = data['d']['results']
    df = pd.DataFrame(records)

    df['DocumentDate'] = df['DocumentDate'].apply(parse_date).apply(lambda x: x.date())
    df['MaterialDescription'] = df['MaterialDescription'].str.upper()
    df['Module'] = df['MaterialDescription'].str.extract(r'(SOMERA|HYPERSOL|PARADEA)')
    df.dropna(inplace=True)
    df.drop(columns=['MaterialDescription', '__metadata', 'MaterialCode', 'SalesOrder', 'SalesOrderItem', 'CustomerCode', 'OrderUoM'], inplace=True)
    df.rename(columns={'DocumentDate': 'Date', 'OrderQuantity': 'Quantity', 'CustomerName': 'Customer'}, inplace=True)
    df['Quantity'] = df['Quantity'].astype(float)
    df['Module'] = df['Module'].str.capitalize()

    return df