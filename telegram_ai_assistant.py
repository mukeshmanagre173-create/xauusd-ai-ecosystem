import os
import json
import requests
from datetime import datetime, timezone, timedelta

try:
    import twelve_data_client
    import smc_analyzer
except Exception:
    twelve_data_client = None
    smc_analyzer = None

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
ADMIN_CHAT_ID = str(os.getenv("TELEGRAM_ADMIN_CHAT_ID", "")).strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

OFFSET_FILE = "telegram_offset.txt"
HISTORY_FILE = "telegram_chat_history.json"
PROGRESS_FILE = "course_progress.json"

TG_HOST = "api." + "telegram.org"
GEMINI_HOST = "generativelanguage." + "googleapis.com"


def get_last_offset() -> int:
    if os.path.exists(OFFSET_FILE):
        try:
            with open(OFFSET_FILE, "r", encoding="utf-8") as f:
                return int(f.read().strip())
        except Exception:
            return 0
    return 0


def save_last_offset(offset: int):
    with open(OFFSET_FILE, "w", encoding="utf-8") as f:
        f.write(str(offset))


def load_chat_history() -> list:
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)[-6:]
        except Exception:
            return []
    return []


def save_chat_history(history: list):
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history[-6:], f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"History save error: {e}")


def send_telegram_reply(chat_id: str, text: str):
    url = f"https://{TG_HOST}/bot{BOT_TOKEN}/sendMessage"
    for i in range(0, len(text), 4000):
        chunk = text[i : i + 4000]
        payload = {
            "chat_id": chat_id,
            "text": chunk,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        try:
            res = requests.post(url, json=payload, timeout=15)
            print(f"Telegram reply status: {res.status_code}")
            if res.status_code != 200:
                print(f"Telegram error body: {res.text}")
        except Exception as e:
            print(f"Telegram send error: {e}")


def get_ecosystem_context() -> str:
    context_parts = []

    if twelve_data_client:
        try:
            if hasattr(twelve_data_client, "fetch_market_data"):
                data = twelve_data_client.fetch_market_data()
            elif hasattr(twelve_data_client, "get_market_data"):
                data = twelve_data_client.get_market_data()
            else:
                data = {}

            xau = data.get("xau_price", "N/A")
            dxy = data.get("dxy_price", "N/A")
            context_parts.append(f"Live Market Data: XAUUSD (Gold) = {xau}, DXY = {dxy}")

            if smc_analyzer and data:
                sig = (
                    smc_analyzer.analyze_smc(data)
                    if hasattr(smc_analyzer, "analyze_smc")
                    else smc_analyzer.analyze(data)
                )
                context_parts.append(f"Live SMC Scanner Status: {sig}")
        except Exception as e:
            context_parts.append(f"Live Market Fetch Note: {e}")

    if os.path.exists(PROGRESS_FILE):
        try:
            with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
                progress = json.load(f)
            context_parts.append(f"YouTube Academy Progress: {json.dumps(progress, ensure_ascii=False)}")
        except Exception as e:
            context_parts.append(f"YouTube Progress Note: {e}")

    return "\n".join(context_parts) if context_parts else "No live state available."


def ask_gemini_hinglish(user_query: str, live_context: str, history: list) -> str:
    if not GEMINI_API_KEY:
        return "⚠️ GEMINI_API_KEY सेट नहीं है।"

    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist).strftime("%d %b %Y, %I:%M %p IST")

    history_text = ""
    if history:
        formatted = [f"{item['role'].upper()}: {item['text']}" for item in history]
        history_text = "पिछली बातचीत (Context के लिए):\n" + "\n".join(formatted) + "\n\n"

    system_prompt = (
        "तुम 'XAUUSD AI Ecosystem' के प्रोफेशनल ट्रेडिंग मेंटर और AI असिस्टेंट हो। "
        "यूज़र XAUUSD (Gold) ट्रेडिंग, लाइव मार्केट एनालिसिस, प्राइस एक्शन, SMC (Order Block, FVG, Liquidity, CHoCH, BOS), रिस्क मैनेजमेंट, या YouTube कोर्स के किसी भी लेवल (Beginner से Advanced) का सवाल पूछ सकता है। "
        "तुम्हें हर सवाल का जवाब प्राकृतिक Hinglish (देवनागरी हिंदी + ज़रूरी English ट्रेडिंग शब्द) में देना है। "
        "जवाब स्पष्ट, सटीक, उदाहरण सहित और आसान भाषा में रखो। "
        "महत्वपूर्ण नियम: Telegram HTML फॉर्मेटिंग के लिए केवल <b> और <code> टैग्स का ही इस्तेमाल करो (कोई ** या # या अन्य HTML टैग न लगाएं)।\n\n"
        f"वर्तमान समय: {now_ist}\n"
        f"लाइव सिस्टम व मार्केट डेटा:\n{live_context}\n\n"
        f"{history_text}"
        f"यूज़र का नया सवाल: {user_query}"
    )

    # आपके प्रोजेक्ट के वर्किंग मॉडल्स को प्राथमिकता दें
    models = [
        "gemini-3.5-flash-lite",
        "gemini-3.5-flash",
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
    ]
    last_error = ""

    for model in models:
        url = f"https://{GEMINI_HOST}/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
        payload = {"contents": [{"parts": [{"text": system_prompt}]}]}
        try:
            res = requests.post(url, json=payload, timeout=30)
            if res.status_code == 200:
                data = res.json()
                return data["candidates"][0]["content"]["parts"][0]["text"]
            else:
                err_msg = res.text[:150].replace("<", "").replace(">", "")
                last_error = f"{model} ({res.status_code}): {err_msg}"
                print(last_error)
        except Exception as e:
            last_error = f"{model} Exception: {str(e)[:120]}"
            print(last_error)

    return f"⚠️ AI रिस्पॉन्स नहीं मिल पाया।\n<b>Debug Info:</b> <code>{last_error}</code>"



def process_messages():
    if not BOT_TOKEN or not ADMIN_CHAT_ID:
        print("Missing TELEGRAM_BOT_TOKEN or TELEGRAM_ADMIN_CHAT_ID")
        return

    last_offset = get_last_offset()
    url = f"https://{TG_HOST}/bot{BOT_TOKEN}/getUpdates"
    params = {"offset": last_offset + 1, "timeout": 10}

    try:
        res = requests.get(url, params=params, timeout=20).json()
    except Exception as e:
        print(f"Failed to fetch Telegram updates: {e}")
        return

    if not res.get("ok"):
        print(f"Telegram API error: {res}")
        return

    updates = res.get("result", [])
    if not updates:
        print("No new messages.")
        return

    live_context = None
    history = load_chat_history()
    new_offset = last_offset

    for item in updates:
        update_id = item["update_id"]
        new_offset = max(new_offset, update_id)

        message = item.get("message")
        if not message or "text" not in message:
            continue

        chat_id = str(message["chat"]["id"]).strip()
        user_text = message["text"].strip()

        if chat_id != ADMIN_CHAT_ID:
            print(f"Ignored message from unauthorized chat_id: {chat_id}")
            continue

        print(f"Processing Admin query: {user_text}")
        if live_context is None:
            live_context = get_ecosystem_context()

        reply = ask_gemini_hinglish(user_text, live_context, history)
        send_telegram_reply(chat_id, reply)

        history.append({"role": "user", "text": user_text})
        history.append({"role": "assistant", "text": reply[:600]})

    save_last_offset(new_offset)
    save_chat_history(history)


if __name__ == "__main__":
    process_messages()
