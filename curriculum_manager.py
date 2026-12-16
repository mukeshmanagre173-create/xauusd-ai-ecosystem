import os
import time
import json
from google import genai

GEMINI_KEY = os.getenv("GEMINI_API_KEY")
PROGRESS_FILE = "course_progress.json"

SYLLABUS = [
    "Master Support & Resistance Levels (4 Secret Rules + Strategy)",
    "How to Identify Institutional Liquidity Traps & Stop-Loss Hunting",
    "Smart Money Order Blocks & Fair Value Gaps (FVG) Masterclass",
    "Market Structure Shift (MSS) & Trend Reversal Confirmation",
    "DXY (Dollar Index) Correlation Strategy for XAUUSD Traders",
    "Candlestick Psychology: Engulfing, Pin Bar & Rejection Secrets",
    "London & New York Session Breakout vs Fakeout Strategy",
    "Fibonacci 61.8% Golden Zone + Price Action Confluence",
    "How to Trade High-Impact USD News (CPI & NFP) Without Blowing Account",
    "Complete Risk Management & 1:3 Risk-Reward Blueprint"
]

def get_today_topic():
    day_index = 0
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, "r") as f:
            data = json.load(f)
            day_index = data.get("next_day_index", 0)
    topic = SYLLABUS[day_index % len(SYLLABUS)]
    return day_index, topic

def advance_day_index(current_index):
    with open(PROGRESS_FILE, "w") as f:
        json.dump({"next_day_index": current_index + 1}, f)

def call_gemini_with_retry(prompt):
    client = genai.Client(api_key=GEMINI_KEY)
    models = ["gemini-3.5-flash-lite", "gemini-3.5-flash"]
    for attempt in range(4):
        model_name = models[attempt % len(models)]
        try:
            res = client.models.generate_content(model=model_name, contents=prompt)
            return res.text.strip()
        except Exception as e:
            print(f"Attempt {attempt+1} ({model_name}) busy: {e}. Retrying in 6s...")
            time.sleep(6)
    raise RuntimeError("Gemini servers temporarily busy.")

def generate_lesson_content(topic):
    prompt = f"""
    You are an elite Hindi/Hinglish Price Action & XAUUSD trading educator (like 'Pricelesson Hindi').
    Create a structured, high-retention 16:9 YouTube Masterclass script for: "{topic}".
    Follow this exact 5-part teaching structure:
    1. Hook & Mistake: Explain why 90% beginners fail by drawing messy multiple lines on charts.
    2. Secret Rules (Rule 1 to 4): Explain Multiple Rejections, Strong Swing High/Low, Role Reversal (Break & Retest), and Near-Price Zones (Zones vs thin lines).
    3. 3-Confirmation High-Win Strategy: Combine Key Zone + Reversal Candlestick + 20 EMA Crossover.
    4. Exact SL & Target Placement: Place SL safely beyond the zone (not just candle wick) and target the next key level.
    5. Brief educational disclaimer at the end.

    Return ONLY valid JSON:
    {{
        "title": "{topic} | Price Action Trading Hindi",
        "thumbnail_headline": "4 SECRET RULES",
        "narration_script": "A clear, engaging 260-word educational script in Devanagari Hinglish (Hindi + English trading words) for Madhur voiceover covering all 5 parts smoothly.",
        "rule_labels": [
            "MISTAKE: 90% Beginners Draw Messy Lines",
            "RULE 1 & 2: Multiple Rejections & Swing Zones",
            "RULE 3 & 4: Zone Flip (Break & Retest)",
            "STRATEGY: Zone + Reversal Candle + 20 EMA",
            "EXECUTION: Safe SL Beyond Zone & 1:3 Target"
        ],
        "description": "Master {topic} in Hindi/Hinglish! Learn the 4 secret rules, avoid common beginner mistakes, and apply the 3-confirmation trading strategy on XAUUSD. Educational purpose only.",
        "tags": ["Support and Resistance", "Price Action Trading Hindi", "XAUUSD Strategy", "TradingView Tutorial", "Forex Hindi"]
    }}
    """
    raw = call_gemini_with_retry(prompt)
    if raw.startswith("```json"):
        raw = raw[7:-3].strip()
    elif raw.startswith("```"):
        raw = raw[3:-3].strip()
    return json.loads(raw)
