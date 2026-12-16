import os
import numpy as np
from google import genai

GEMINI_KEY = os.getenv("GEMINI_API_KEY")

def calculate_atr(df, period=14):
    high_low = df["high"] - df["low"]
    high_close = np.abs(df["high"] - df["close"].shift())
    low_close = np.abs(df["low"] - df["close"].shift())
    tr = high_low.combine(high_close, max).combine(low_close, max)
    return tr.rolling(period).mean().iloc[-1]

def analyze_setup(gold_1h, gold_15m, dxy_1h, news_list):
    """SMC Liquidity Sweep + DXY Correlation चेक करता है"""
    gold_1h["ema50"] = gold_1h["close"].ewm(span=50).mean()
    h1_trend = "BULLISH" if gold_1h["close"].iloc[-1] > gold_1h["ema50"].iloc[-1] else "BEARISH"

    dxy_change = dxy_1h["close"].iloc[-1] - dxy_1h["close"].iloc[-4]
    dxy_bias = "BULLISH (Gold Negative)" if dxy_change > 0 else "BEARISH (Gold Positive)"

    recent_15m = gold_15m.iloc[-14:-2]
    prev_candle = gold_15m.iloc[-2]
    curr_price = gold_15m["close"].iloc[-1]
    atr = calculate_atr(gold_15m)

    swing_high = recent_15m["high"].max()
    swing_low = recent_15m["low"].min()

    signal = None

    if prev_candle["high"] > swing_high and prev_candle["close"] < swing_high:
        signal = "SELL"
        entry = round(curr_price, 2)
        sl = round(prev_candle["high"] + (atr * 0.5), 2)
        risk = max(sl - entry, 2.0)
        tp1 = round(entry - (risk * 1.5), 2)
        tp2 = round(entry - (risk * 2.5), 2)
        tp3 = round(entry - (risk * 4.0), 2)

    elif prev_candle["low"] < swing_low and prev_candle["close"] > swing_low:
        signal = "BUY"
        entry = round(curr_price, 2)
        sl = round(prev_candle["low"] - (atr * 0.5), 2)
        risk = max(entry - sl, 2.0)
        tp1 = round(entry + (risk * 1.5), 2)
        tp2 = round(entry + (risk * 2.5), 2)
        tp3 = round(entry + (risk * 4.0), 2)

    if not signal:
        return None

    ai_rationale = generate_ai_commentary(signal, entry, sl, tp1, tp2, tp3, h1_trend, dxy_bias, news_list)

    return {
        "signal": signal,
        "entry": entry,
        "sl": sl,
        "tp1": tp1,
        "tp2": tp2,
        "tp3": tp3,
        "h1_trend": h1_trend,
        "dxy_bias": dxy_bias,
        "news": news_list,
        "rationale": ai_rationale
    }

def generate_ai_commentary(signal, entry, sl, tp1, tp2, tp3, h1_trend, dxy_bias, news_list):
    try:
        client = genai.Client(api_key=GEMINI_KEY)
        prompt = f"""
        You are an expert XAUUSD SMC & Price Action trader. Write a crisp, confident 3-4 bullet point trading reason in Devanagari script (Hindi + English trading words written in Devanagari like लिक्विडिटी स्वीप, स्ट्रक्चर, ट्रेंड, ज़ोन) for Telegram.
        Setup: {signal} XAUUSD @ {entry} | SL: {sl} | TP1: {tp1}, TP2: {tp2}, TP3: {tp3}
        1H Trend: {h1_trend} | DXY Bias: {dxy_bias}
        Today's USD News: {', '.join(news_list)}
        Explain clearly in Devanagari:
        1) 15m लिक्विडिटी स्वीप (Stop-Hunt) कैसे हुआ,
        2) 1H ट्रेंड और DXY कोरिलेशन क्या कह रहा है,
        3) आज की USD न्यूज़ को लेकर क्या सावधानी रखनी है।
        Keep it short, direct, and easy to read on mobile.
        """
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )
        return response.text.strip()
    except Exception:
        return f"• 15m टाइमफ्रेम पर लिक्विडिटी स्वीप कन्फर्म हुआ है।\n• 1H स्ट्रक्चर {h1_trend} है और DXY का रुख {dxy_bias} बना हुआ है।"
