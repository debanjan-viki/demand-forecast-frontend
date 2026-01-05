import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from api import fetch_sales_data, fetch_forecast_data, fetch_forecast_metrics, refresh_forecast_model

st.set_page_config(page_title='Demand Forecasting', page_icon=':bar-chart:', layout='wide', initial_sidebar_state='collapsed')

sales_raw_df = fetch_sales_data()

title, model = st.columns([0.9, 0.1], vertical_alignment='bottom')
with title:
    st.title('Demand Forecasting')
with model:
    if st.button(':arrows_counterclockwise:', help='Reload Model'):
        refresh_forecast_model(product=st.session_state.product_selectbox)
        st.rerun()

header, refresh = st.sidebar.columns([0.8, 0.2], vertical_alignment='bottom')
with header:
    st.header('Chat Assistant')
with refresh:
    if st.button(':arrows_counterclockwise:', help='Refresh Chat'):
        st.session_state.messages = []

if 'messages' not in st.session_state:
    st.session_state.messages = []

if prompt := st.sidebar.chat_input('Got a question? Ask away!'):
    user_message = {'role': 'human', 'content': prompt}
    st.session_state.messages.append(user_message)
    prompt = ''

for message in st.session_state.messages:
    with st.sidebar.chat_message(message['role']):
        st.markdown(message['content'])

_, col1, col2, col3 = st.columns([0.5, 0.2, 0.2, 0.1])
with col1:
    st.selectbox('Product', options=sorted(sales_raw_df['Module'].unique()), key='product_selectbox')
with col2:
    st.date_input('Start Date', value='2025-04-01', max_value=sales_raw_df['Date'].max(), min_value=sales_raw_df['Date'].min(), key='start_date_input')
with col3:
    st.slider('Forecast Horizon (weeks)', min_value=1, max_value=52, value=5, key='horizon_slider')

sales_raw_df = sales_raw_df[sales_raw_df['Date'] >= st.session_state.start_date_input].reset_index(drop=True)
sales_df = sales_raw_df[sales_raw_df['Module'] == st.session_state.product_selectbox].reset_index(drop=True)
forecasts_df = fetch_forecast_data(product=st.session_state.product_selectbox, h=st.session_state.horizon_slider)
forecasts_qa_df = fetch_forecast_data(product=st.session_state.product_selectbox, h=15)
forecasts_qa_df.rename(columns={'Quantity': 'Forecast'}, inplace=True)
overview_df = sales_df.groupby('Date')['Quantity'].sum().reset_index()
overview_df['Date'] = pd.to_datetime(overview_df['Date'])
overview_df.set_index('Date', inplace=True)
df = overview_df.resample('W').sum().reset_index()
df.rename(columns={'Quantity': 'Sales'}, inplace=True)
forecasts_df.rename(columns={'Quantity': 'Forecast'}, inplace=True)
forecasts_df['Date'] = pd.to_datetime(forecasts_df['Date'])
df = pd.merge(df, forecasts_df, on='Date', how='outer')

kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)
with kpi1:
    last_days = 15 + st.session_state.horizon_slider
    prev_days = 30 + st.session_state.horizon_slider
    total_sales = df[-last_days:]['Sales'].sum()
    prev_total_sales = df[-prev_days:-last_days]['Sales'].sum()
    with st.container(border=True):
        st.metric(label='Total Sales', value=f"{total_sales:,.0f}", delta=f"{total_sales - prev_total_sales:,.0f}")
        st.caption('Last Quarter')
with kpi2:
    total_forecast = forecasts_qa_df['Forecast'].sum()
    with st.container(border=True):
        st.metric(label='Total Demand', value=f"{total_forecast:,.0f}", delta=f"{total_forecast - total_sales:,.0f}")
        st.caption('Next Quarter')
with kpi3:
    model_date, model_accuracy, accuracy_change = fetch_forecast_metrics(product=st.session_state.product_selectbox)
    with st.container(border=True):
        st.metric(label=f'Model Accuracy', value=f'{model_accuracy}', delta=f'{accuracy_change}')
        st.caption(f'{model_date} vs Previous')
with kpi4:
    with st.container(border=True):
        st.metric(label='Inventory Turnover', value='', delta='')
        st.caption('Percentage (%)')
with kpi5:
    with st.container(border=True):
        st.metric(label='Revenue Impact', value='', delta='')
        st.caption('Percentage (%)')

fig1, fig2, fig3 = st.columns(3)
with fig1:
    st.subheader('Sales by Customer')
    sales_cust_df = sales_df.groupby('Customer')['Quantity'].sum().reset_index()
    fig = px.bar(sales_cust_df, x='Customer', y='Quantity')
    st.plotly_chart(fig, width='stretch')
with fig2:
    st.subheader('Sales by Products')
    sales_mod_df = sales_raw_df.groupby('Module')['Quantity'].sum().reset_index()
    fig = px.pie(sales_mod_df, names='Module', values='Quantity')
    st.plotly_chart(fig, width='stretch')
with fig3:
    st.subheader('Monthly Seasonality')
    sales_season_df = sales_df.copy()
    sales_season_df['Date'] = pd.to_datetime(sales_season_df['Date'])
    sales_season_df['Month'] = sales_season_df['Date'].dt.month
    sales_season_df['Year'] = sales_season_df['Date'].dt.year
    latest_year = sales_season_df['Year'].max()
    current = sales_season_df[sales_season_df['Year'] == latest_year].groupby('Month')['Quantity'].sum().reindex(range(1,13))
    hist_avg = sales_season_df.groupby('Month')['Quantity'].mean().reindex(range(1,13))
    months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=current.values,
        theta=months,
        fill='toself',
        name='Monthly Seasonality',
        line=dict(color='orange')
    ))
    fig.add_trace(go.Scatterpolar(
        r=hist_avg.values,
        theta=months,
        fill='toself',
        name='Historical Average',
        line=dict(color='blue')
    ))
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, max(current.values) * 1.5],
                gridcolor='lightgrey',
            )
        )
    )
    st.plotly_chart(fig, width='stretch')


st.subheader('Sales and Forecast Overview')
actual_dates = df.loc[df["Sales"].notna(), "Date"].unique()
if len(actual_dates) > 0:
    last_actual_date = max(actual_dates)
    mask = df['Date'].isin(actual_dates) & (df['Date'] != last_actual_date)
    df.loc[mask, "Forecast"] = None
    df.loc[df['Date'] == last_actual_date, "Forecast"] = df.loc[df['Date'] == last_actual_date, "Sales"]

fig = px.line(df, x='Date', y=['Sales', 'Forecast'], color_discrete_sequence=['blue', 'orange'])
st.plotly_chart(fig, width='stretch')