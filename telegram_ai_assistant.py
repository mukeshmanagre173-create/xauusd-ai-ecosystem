import os
import json
import requests
from datetime import datetime, timezone, timedelta

# आपके मौजूदा मॉड्यूल्स (अगर उपलब्ध हों तो लाइव डेटा के लिए)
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
PROGRESS_FILE = "course_progress.json"


def get_last_offset() -> int:
    if os.path.exists(OFFSET_FILE):
        try:
            with open(OFFSET_FILE, "r") as f:
                return int(f.read().strip())
        except Exception:
            return 0
    return 0


def save_last_offset(offset: int):
    with open(OFFSET_FILE, "w") as f:
        f.write(str(offset))


def send_telegram_reply(chat_id: str, text: str):
    url = f"https://telegram.org{BOT_TOKEN}/sendMessage"
    # Telegram की 4096 कैरेक्टर लिमिट का ध्यान रखें
    for i in range(0, len(text), 4000):
        chunk = text[i : i + 4000]
        payload = {
            "chat_id": chat_id,
            "text": chunk,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        try:
            requests.post(url, json=payload, timeout=15)
        except Exception as e:
            print(f"Telegram send error: {e}")


def get_ecosystem_context() -> str:
    """Engine 1 (Live Market) और Engine 2 (YouTube Progress) का ताज़ा डेटा इकट्ठा करता है।"""
    context_parts = []

    # 1. Live XAUUSD & SMC डेटा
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
            context_parts.append(f"Live Market Data: XAUUSD = {xau}, DXY = {dxy}")

            if smc_analyzer and data:
                sig = (
                    smc_analyzer.analyze_smc(data)
                    if hasattr(smc_analyzer, "analyze_smc")
                    else smc_analyzer.analyze(data)
                )
                context_parts.append(f"SMC Analyzer Status: {sig}")
        except Exception as e:
            context_parts.append(f"Live Market Fetch Note: {e}")

    # 2. YouTube Course Progress डेटा
    if os.path.exists(PROGRESS_FILE):
        try:
            with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
                progress = json.load(f)
            context_parts.append(f"YouTube Academy Progress: {json.dumps(progress, ensure_ascii=False)}")
        except Exception as e:
            context_parts.append(f"YouTube Progress Note: {e}")

    return "\n".join(context_parts) if context_parts else "No extra local state available."


def ask_gemini_hinglish(user_query: str, live_context: str) -> str:
    if not GEMINI_API_KEY:
        return "⚠️ GEMINI_API_KEY सेट नहीं है।"

    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist).strftime("%d %b %Y, %I:%M %p IST")

    system_prompt = (
        "तुम 'XAUUSD AI Ecosystem' के स्मार्ट असिस्टेंट हो। "
        "तुम्हें यूज़र के हर सवाल का जवाब प्राकृतिक Hinglish (देवनागरी हिंदी + ज़रूरी English ट्रेडिंग/टेक्निकल शब्द) में देना है। "
        "जवाब साफ, छोटा, पॉइंट-टू-पॉइंट और मददगार रखो। HTML टैग्स में केवल <b> और <code> का ही इस्तेमाल करो।\n\n"
        f"वर्तमान समय: {now_ist}\n"
        f"सिस्टम का ताज़ा डेटा:\n{live_context}\n\n"
        f"यूज़र का सवाल: {user_query}"
    )

    models = ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"]
    for model in models:
        url = f"https://googleapis.com{model}:generateContent?key={GEMINI_API_KEY}"
        payload = {"contents": [{"parts": [{"text": system_prompt}]}]}
        try:
            res = requests.post(url, json=payload, timeout=25)
            if res.status_code == 200:
                data = res.json()
                return data["candidates"][0]["content"]["parts"][0]["text"]
            else:
                print(f"Model {model} returned {res.status_code}: {res.text[:200]}")
        except Exception as e:
            print(f"Gemini error ({model}): {e}")

    return "⚠️ अभी AI सर्वर व्यस्त है, कृपया 1 मिनट बाद दोबारा पूछें।"


def process_messages():
    if not BOT_TOKEN or not ADMIN_CHAT_ID:
        print("Missing TELEGRAM_BOT_TOKEN or TELEGRAM_ADMIN_CHAT_ID")
        return

    last_offset = get_last_offset()
    url = f"https://telegram.org{BOT_TOKEN}/getUpdates"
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
    new_offset = last_offset

    for item in updates:
        update_id = item["update_id"]
        new_offset = max(new_offset, update_id)

        message = item.get("message")
        if not message or "text" not in message:
            continue

        chat_id = str(message["chat"]["id"]).strip()
        user_text = message["text"].strip()

        # केवल Admin के मैसेज का ही जवाब दें
        if chat_id != ADMIN_CHAT_ID:
            print(f"Ignored message from unauthorized chat_id: {chat_id}")
            continue

        print(f"Processing Admin query: {user_text}")
        if live_context is None:
            live_context = get_ecosystem_context()

        reply = ask_gemini_hinglish(user_text, live_context)
        send_telegram_reply(chat_id, reply)

    save_last_offset(new_offset)


if __name__ == "__main__":
    process_messages()
