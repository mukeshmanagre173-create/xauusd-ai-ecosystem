import os
import time
import json
from google import genai

GEMINI_KEY = os.getenv("GEMINI_API_KEY")
PROGRESS_FILE = "course_progress.json"

CORE_SYLLABUS = [
    "Day 1: What is Forex Trading & How XAUUSD (Gold) Moves",
    "Day 2: Understanding Pips, Lot Size, Spread & Leverage in Gold",
    "Day 3: Japanese Candlestick Psychology & Rejection Wicks",
    "Day 4: Master Support & Resistance Levels (4 Secret Rules)",
    "Day 5: Trendlines, Market Structure & Break of Structure (BOS)",
    "Day 6: 20 EMA + Price Action 3-Confirmation Strategy",
    "Day 7: Institutional Liquidity Traps & Stop-Loss Hunting",
    "Day 8: Smart Money Order Blocks & Fair Value Gaps (FVG)",
    "Day 9: DXY Correlation & Trading High-Impact USD News Safely",
    "Day 10: Complete Risk Management & 1:3 Risk-Reward Blueprint"
]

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

def get_today_topic():
    day_index = 0
    covered = []
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, "r") as f:
            data = json.load(f)
            day_index = data.get("next_day_index", 0)
            covered = data.get("covered_topics", [])

    # पहले 10 दिन फिक्स्ड फाउंडेशन कोर्स चलेगा
    if day_index < len(CORE_SYLLABUS):
        topic = CORE_SYLLABUS[day_index]
    else:
        # Day 11 के बाद बॉट खुद अगला एडवांस/प्रो टॉपिक चुनेगा जो पहले कभी न बना हो
        day_num = day_index + 1
        level = "Intermediate Price Action" if day_num <= 25 else ("Advanced Smart Money Concepts (SMC)" if day_num <= 50 else "Pro Institutional XAUUSD & Psychology")
        recent_history = ", ".join(covered[-20:])
        prompt = f"""
        You are designing an infinite 0-to-Advanced Forex & XAUUSD YouTube Academy.
        Today is Day {day_num} (Level: {level}).
        Already covered topics: [{recent_history}].
        Generate ONE brand-new, high-demand, specific YouTube tutorial topic title in English starting with 'Day {day_num}: '.
        Return ONLY the topic title string, nothing else.
        """
        topic = call_gemini_with_retry(prompt).replace('"', '').strip()

    return day_index, topic

def advance_day_index(current_index, completed_topic=""):
    covered = []
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, "r") as f:
            covered = json.load(f).get("covered_topics", [])
    if completed_topic:
        covered.append(completed_topic)
    with open(PROGRESS_FILE, "w") as f:
        json.dump({
            "next_day_index": current_index + 1,
            "covered_topics": covered[-100:]  # आखिरी 100 टॉपिक्स याद रखेगा
        }, f, indent=2)

def generate_lesson_content(topic):
    prompt = f"""
    You are an elite Hindi/Hinglish Price Action & XAUUSD trading educator (like 'Pricelesson Hindi').
    Create a structured, high-retention 16:9 YouTube Masterclass script for: "{topic}".
    Follow this exact 5-part teaching structure:
    1. Hook & Mistake: Explain why 90% beginners fail by drawing messy multiple lines on charts.
    2. Secret Rules (Rule 1 to 4): Explain Multiple Rejections, Strong Swing High/Low, Role Reversal (Break & Retest), and Near-Price Zones.
    3. 3-Confirmation High-Win Strategy: Combine Key Zone + Reversal Candlestick + 20 EMA Crossover.
    4. Exact SL & Target Placement: Place SL safely beyond the zone and target the next key level.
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
        "description": "Master {topic} in Hindi/Hinglish! Learn the secret rules, avoid common beginner mistakes, and apply the 3-confirmation trading strategy on XAUUSD. Educational purpose only.",
        "tags": ["XAUUSD", "Price Action Trading Hindi", "Forex Trading", "SMC Strategy", "TradingView Tutorial"]
    }}
    """
    raw = call_gemini_with_retry(prompt)
    if raw.startswith("```json"):
        raw = raw[7:-3].strip()
    elif raw.startswith("```"):
        raw = raw[3:-3].strip()
    return json.loads(raw)

