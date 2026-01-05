import pandas as pd

def parse_date(date_str: str) -> pd.Timestamp:
    ms = int(date_str.replace('/Date(', '').replace(')/', ''))
    return pd.to_datetime(ms, unit='ms', utc=True)
