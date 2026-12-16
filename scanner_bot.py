import os
import requests
from datetime import datetime, timezone, timedelta

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
SIGNAL_CHAT_ID = os.getenv("TELEGRAM_SIGNAL_CHAT_ID")
ADMIN_CHAT_ID = os.getenv("TELEGRAM_ADMIN_CHAT_ID")
EVENT_NAME = os.getenv("GITHUB_EVENT_NAME", "schedule")

def send_telegram_message(chat_id, text):
    if not BOT_TOKEN or not chat_id:
        print("Missing BOT_TOKEN or CHAT_ID")
        return
    url = f"https://telegram.org{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML"
    }
    try:
        res = requests.post(url, json=payload, timeout=15)
        print(f"Telegram status ({chat_id}): {res.status_code}")
    except Exception as e:
        print(f"Telegram error: {e}")

def send_admin_status_ping(xau_price, dxy_price, setup_found, reason=""):
    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist).strftime("%d %b %Y, %I:%M %p IST")
    
    status_emoji = "✅ SETUP FOUND" if setup_found else "⏳ NO SETUP (Scanning)"
    msg = (
        f"🤖 <b>XAUUSD Scanner Heartbeat</b>\n"
        f"🕒 <b>Time:</b> {now_ist}\n"
        f"⚙️ <b>Trigger:</b> {EVENT_NAME}\n"
        f"🟡 <b>XAUUSD:</b> {xau_price} | 💵 <b>DXY:</b> {dxy_price}\n"
        f"📊 <b>Status:</b> {status_emoji}\n"
    )
    if reason:
        msg += f"📝 <b>Note:</b> {reason}"
        
    send_telegram_message(ADMIN_CHAT_ID, msg)
