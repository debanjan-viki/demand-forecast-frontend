import os
import requests
import pandas as pd
import streamlit as st
from typing import Optional, Tuple
from .config import Product

FORECAST_URL = os.getenv('FORECAST_URL')

@st.cache_data(ttl=3600, show_spinner="Fetching forecast data...")
def fetch_forecast_data(product: Product, h: Optional[int] = None) -> pd.DataFrame:
    url = f"{FORECAST_URL}/{product.lower()}/forecast"
    if h is not None:
        url += f"?h={h}"
    response = requests.get(url)
    response.raise_for_status()
    data = response.json()
    forecasts = data['forecasts']

    df = pd.DataFrame(
        forecasts.items(),
        columns=['Date', 'Quantity']
    )
    df['Date'] = pd.to_datetime(df['Date'])
    df['Date'] = df['Date'].apply(lambda x: x.date())
    df['Module'] = product.capitalize()

    return df

@st.cache_data(ttl=24*3600, show_spinner="Fetching forecast metrics...")
def fetch_forecast_metrics(product: Product) -> Tuple[str, str, str]:
    url = f"{FORECAST_URL}/{product.lower()}/metrics?n=2"
    response = requests.get(url)
    response.raise_for_status()
    data = response.json()
    date = data.keys()
    latest_date = max(date)
    last_date = min(date)
    model_mape = data[latest_date]['mape']
    last_mape = data[last_date]['mape']
    model_accuracy = f'{(1 - model_mape) * 100:.2f}%'
    accuracy_change = f'{(last_mape - model_mape) * 100:.2f}%'
    return latest_date, model_accuracy, accuracy_change

@st.cache_data(ttl=24*3600, show_spinner="Refreshing forecast model...")
def refresh_forecast_model(product: Product) -> None:
    url = f"{FORECAST_URL}/refresh?product={product.lower()}"
    response = requests.get(url)
    response.raise_for_status()
    return
