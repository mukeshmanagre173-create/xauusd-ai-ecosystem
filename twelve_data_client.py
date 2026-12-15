import os
import requests
import pandas as pd
from datetime import datetime, timezone

TWELVEDATA_KEY = os.getenv("TWELVEDATA_API_KEY")

def fetch_candles(symbol, interval="15min", outputsize=100):
    """TwelveData API से लाइव कैंडल्स लाता है"""
    host = "api." + "twelvedata.com"
    endpoint = "/time_series"
    url = f"https://{host}{endpoint}"
    
    params = {
        "symbol": symbol,
        "interval": interval,
        "outputsize": outputsize,
        "apikey": TWELVEDATA_KEY
    }
    response = requests.get(url, params=params, timeout=15)
    response.raise_for_status()
    res = response.json()
    
    if "values" not in res:
        raise ValueError(f"TwelveData Error for {symbol}: {res.get('message', 'Unknown error')}")
    
    df = pd.DataFrame(res["values"])
    df["datetime"] = pd.to_datetime(df["datetime"])
    for col in ["open", "high", "low", "close"]:
        df[col] = df[col].astype(float)
    df = df.sort_values("datetime").reset_index(drop=True)
    return df

def get_usd_high_impact_news():
    """आज की हाई-इम्पैक्ट USD न्यूज़ चेक करता है"""
    host = "nfs." + "faireconomy.media"
    endpoint = "/ff_calendar_thisweek.json"
    url = f"https://{host}{endpoint}"
    try:
        events = requests.get(url, timeout=10).json()
        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        news_list = []
        for ev in events:
            if ev.get("country") == "USD" and ev.get("impact") == "High":
                if ev.get("date", "").startswith(today_str):
                    news_list.append(f"{ev['title']} ({ev['date'][11:16]} UTC)")
        return news_list if news_list else ["No High-Impact USD News Today"]
    except Exception as e:
        return [f"News check skipped: {str(e)}"]
