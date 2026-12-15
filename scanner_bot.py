import os
import json
import requests
from datetime import datetime, timezone
from twelve_data_client import fetch_candles, get_usd_high_impact_news
from smc_analyzer import analyze_setup

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_SIGNAL_CHAT_ID")
STATE_FILE = "last_signal_state.json"

def load_last_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    return {}

def save_last_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f)

def send_telegram_alert(setup):
    emoji = "🟢" if setup["signal"] == "BUY" else "🔴"
    news_text = "\n• ".join(setup["news"])
    
    message = (
        f"{emoji} **XAUUSD LIVE SMC SETUP: {setup['signal']}** {emoji}\n\n"
        f"🎯 **Entry Zone:** `{setup['entry']}`\n"
        f"🛑 **Stop Loss (SL):** `{setup['sl']}`\n\n"
        f"✅ **TP 1:** `{setup['tp1']}`\n"
        f"✅ **TP 2:** `{setup['tp2']}`\n"
        f"🚀 **TP 3 (Runner):** `{setup['tp3']}`\n\n"
        f"📊 **Market Context:**\n"
        f"• **1H Structure:** {setup['h1_trend']}\n"
        f"• **DXY Correlation:** {setup['dxy_bias']}\n\n"
        f"🧠 **SMC & News Analysis:**\n{setup['rationale']}\n\n"
        f"⚠️ **USD High-Impact News:**\n• {news_text}"
    )

    host = "api." + "telegram.org"
    url = f"https://{host}/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "Markdown"
    }
    res = requests.post(url, json=payload, timeout=15)
    res.raise_for_status()

def main():
    print("Scanning XAUUSD & DXY...")
    gold_1h = fetch_candles("XAU/USD", interval="1h", outputsize=80)
    gold_15m = fetch_candles("XAU/USD", interval="15min", outputsize=60)
    
    try:
        dxy_1h = fetch_candles("DXY", interval="1h", outputsize=50)
    except Exception:
        # यदि फ्री API प्लान में DXY न मिले, तो EUR/USD का डेटा लेकर उल्टा ट्रेंड निकालें
        eur_1h = fetch_candles("EUR/USD", interval="1h", outputsize=50)
        eur_1h["close"] = 1 / eur_1h["close"]
        dxy_1h = eur_1h

    news = get_usd_high_impact_news()

    setup = analyze_setup(gold_1h, gold_15m, dxy_1h, news)
    if not setup:
        print("No valid SMC liquidity sweep setup right now.")
        return

    # डुप्लीकेट अलर्ट रोकना (2 घंटे के भीतर एक ही दिशा में दोबारा अलर्ट नहीं जाएगा)
    last_state = load_last_state()
    now_ts = datetime.now(timezone.utc).timestamp()
    if last_state.get("signal") == setup["signal"] and (now_ts - last_state.get("timestamp", 0)) < 7200:
        print("Duplicate signal suppressed.")
        return

    send_telegram_alert(setup)
    save_last_state({"signal": setup["signal"], "entry": setup["entry"], "timestamp": now_ts})
    print(f"Alert sent for {setup['signal']} @ {setup['entry']}")

if __name__ == "__main__":
    main()
