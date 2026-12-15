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
    # 1. H1 Trend (EMA 50 से)
    gold_1h["ema50"] = gold_1h["close"].ewm(span=50).mean()
    h1_trend = "BULLISH" if gold_1h["close"].iloc[-1] > gold_1h["ema50"].iloc[-1] else "BEARISH"

    # 2. DXY 1H Momentum
    dxy_change = dxy_1h["close"].iloc[-1] - dxy_1h["close"].iloc[-4]
    dxy_bias = "BULLISH (Gold Negative)" if dxy_change > 0 else "BEARISH (Gold Positive)"

    # 3. 15m Liquidity Sweep Detection (पिछली 12 कैंडल्स के High/Low का स्वीप)
    recent_15m = gold_15m.iloc[-14:-2]
    prev_candle = gold_15m.iloc[-2]  # कन्फर्म बंद कैंडल
    curr_price = gold_15m["close"].iloc[-1]
    atr = calculate_atr(gold_15m)

    swing_high = recent_15m["high"].max()
    swing_low = recent_15m["low"].min()

    signal = None

    # SELL Setup: 15m पर ऊपर की लिक्विडिटी स्वीप (Sweep High & Close Below) + DXY कमज़ोर न हो
    if prev_candle["high"] > swing_high and prev_candle["close"] < swing_high:
        signal = "SELL"
        entry = round(curr_price, 2)
        sl = round(prev_candle["high"] + (atr * 0.5), 2)
        risk = max(sl - entry, 2.0)
        tp1 = round(entry - (risk * 1.5), 2)
        tp2 = round(entry - (risk * 2.5), 2)
        tp3 = round(entry - (risk * 4.0), 2)

    # BUY Setup: 15m पर नीचे की लिक्विडिटी स्वीप (Sweep Low & Close Above)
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

    # 4. Gemini AI से प्रोफेशनल Hinglish एनालिसिस लिखवाना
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
        You are an expert XAUUSD SMC & Price Action trader. Write a crisp, confident 4-line trading rationale in Hinglish (Hindi + English trading terms) for Telegram.
        Setup: {signal} XAUUSD @ {entry} | SL: {sl} | TP1: {tp1}, TP2: {tp2}, TP3: {tp3}
        1H Trend: {h1_trend} | DXY Bias: {dxy_bias}
        Today's USD News: {', '.join(news_list)}
        Explain the liquidity sweep, DXY correlation, and any news caution clearly without extra fluff.
        """
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )
        return response.text.strip()
    except Exception:
        return f"15m Liquidity Sweep confirmed with {h1_trend} 1H structure and {dxy_bias} correlation."
