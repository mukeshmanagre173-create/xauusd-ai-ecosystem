import os
import traceback
import requests
from datetime import datetime, timezone, timedelta

# आपके मौजूदा मॉड्यूल्स इम्पोर्ट करें
import twelve_data_client
import smc_analyzer

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
SIGNAL_CHAT_ID = os.getenv("TELEGRAM_SIGNAL_CHAT_ID", "").strip()
ADMIN_CHAT_ID = os.getenv("TELEGRAM_ADMIN_CHAT_ID", "").strip()
EVENT_NAME = os.getenv("GITHUB_EVENT_NAME", "schedule")


def send_telegram_message(chat_id: str, text: str) -> bool:
    if not BOT_TOKEN or not chat_id:
        print(f"⚠️ Missing BOT_TOKEN or CHAT_ID (chat_id={chat_id})")
        return False

    url = f"https://telegram.org{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": str(chat_id),
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    try:
        res = requests.post(url, json=payload, timeout=15)
        print(f"Telegram status ({chat_id}): {res.status_code} | {res.text}")
        return res.status_code == 200
    except Exception as e:
        print(f"❌ Telegram request error: {e}")
        return False


def send_admin_status_ping(xau_price, dxy_price, setup_found: bool, note: str = ""):
    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist).strftime("%d %b %Y, %I:%M %p IST")

    status_label = "✅ SETUP FOUND & SENT" if setup_found else "⏳ NO SETUP (Scanning Active)"
    msg = (
        f"🤖 <b>XAUUSD Scanner Heartbeat</b>\n"
        f"🕒 <b>Time:</b> {now_ist}\n"
        f"⚙️ <b>Trigger:</b> <code>{EVENT_NAME}</code>\n"
        f"🟡 <b>XAUUSD:</b> {xau_price} | 💵 <b>DXY:</b> {dxy_price}\n"
        f"📊 <b>Status:</b> {status_label}\n"
    )
    if note:
        msg += f"📝 <b>Note:</b> {note}"

    send_telegram_message(ADMIN_CHAT_ID, msg)


def format_signal_message(signal: dict, xau_price, dxy_price) -> str:
    direction = str(signal.get("direction", signal.get("type", "BUY"))).upper()
    emoji = "🟢" if "BUY" in direction else "🔴"

    entry = signal.get("entry", xau_price)
    sl = signal.get("sl", "N/A")
    tp1 = signal.get("tp1", "N/A")
    tp2 = signal.get("tp2", "N/A")
    tp3 = signal.get("tp3", "N/A")
    reason = signal.get("reason", "SMC Structure + Liquidity Sweep + DXY Confirmation")

    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist).strftime("%d %b %Y, %I:%M %p IST")

    return (
        f"{emoji} <b>XAUUSD (GOLD) SMC SIGNAL — {direction}</b> {emoji}\n\n"
        f"💰 <b>Entry:</b> <code>{entry}</code>\n"
        f"🛑 <b>Stop Loss (SL):</b> <code>{sl}</code>\n"
        f"🎯 <b>TP 1:</b> <code>{tp1}</code>\n"
        f"🎯 <b>TP 2:</b> <code>{tp2}</code>\n"
        f"🎯 <b>TP 3:</b> <code>{tp3}</code>\n\n"
        f"📊 <b>Market Context:</b> XAUUSD: {xau_price} | DXY: {dxy_price}\n"
        f"🧠 <b>Reason (Hinglish):</b> {reason}\n\n"
        f"🕒 <i>{now_ist} | Educational Purpose Only</i>"
    )


def run_scanner():
    ist = timezone(timedelta(hours=5, minutes=30))
    ist_minute = datetime.now(ist).minute

    try:
        # 1. मार्केट डेटा फ़ेच करें (आपके twelve_data_client के फंक्शन के अनुसार)
        if hasattr(twelve_data_client, "fetch_market_data"):
            market_data = twelve_data_client.fetch_market_data()
        elif hasattr(twelve_data_client, "get_market_data"):
            market_data = twelve_data_client.get_market_data()
        else:
            raise AttributeError("twelve_data_client में fetch_market_data या get_market_data नहीं मिला")

        xau_price = market_data.get("xau_price", "N/A")
        dxy_price = market_data.get("dxy_price", "N/A")

        # 2. SMC एनालिसिस चलाएं (आपके smc_analyzer के फंक्शन के अनुसार)
        if hasattr(smc_analyzer, "analyze_smc"):
            signal = smc_analyzer.analyze_smc(market_data)
        elif hasattr(smc_analyzer, "analyze"):
            signal = smc_analyzer.analyze(market_data)
        else:
            raise AttributeError("smc_analyzer में analyze_smc या analyze नहीं मिला")

        # 3. सिग्नल या हार्टबीट भेजें
        if signal and signal.get("valid", True):
            signal_text = format_signal_message(signal, xau_price, dxy_price)
            sent = send_telegram_message(SIGNAL_CHAT_ID, signal_text)
            note = "Signal delivered to channel!" if sent else "Signal found, but Telegram send failed!"
            send_admin_status_ping(xau_price, dxy_price, True, note)
        else:
            reason_note = signal.get("reason", "No valid SMC setup matched.") if isinstance(signal, dict) else "No valid SMC setup matched."
            # मैन्युअल रन पर तुरंत पिंग, या हर घंटे के पहले 15 मिनट में एक बार हेल्थ पिंग
            if EVENT_NAME == "workflow_dispatch" or ist_minute < 15:
                send_admin_status_ping(xau_price, dxy_price, False, reason_note)
            else:
                print(f"⏳ No setup at {ist_minute}m. Skipping admin ping to avoid spam.")

    except Exception as e:
        err_trace = traceback.format_exc()[-600:]
        print(f"❌ Scanner Error: {e}\n{err_trace}")
        send_telegram_message(
            ADMIN_CHAT_ID,
            f"🚨 <b>XAUUSD Scanner Error</b>\n<pre>{err_trace}</pre>"
        )
        raise


if __name__ == "__main__":
    run_scanner()
