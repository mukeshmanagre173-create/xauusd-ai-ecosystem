import os
import time
import json
from google import genai

GEMINI_KEY = os.getenv("GEMINI_API_KEY")
PROGRESS_FILE = "course_progress.json"

SYLLABUS = [
    "Day 1: What is Forex Trading & How XAUUSD (Gold) Moves",
    "Day 2: Understanding Pips, Lots, Spread & Leverage in Gold",
    "Day 3: Japanese Candlestick Psychology & Price Rejection",
    "Day 4: Market Structure - Higher Highs, Higher Lows & Trend Shifts",
    "Day 5: Support & Resistance Zones vs Dynamic Trendlines",
    "Day 6: Liquidity Pools - Why Retail Stop Losses Get Hunted",
    "Day 7: Institutional Order Blocks & Fair Value Gaps (FVG)",
    "Day 8: DXY (Dollar Index) Correlation with XAUUSD",
    "Day 9: Trading High-Impact USD News (CPI, NFP, FOMC) Safely",
    "Day 10: Complete Risk Management & Position Sizing Blueprint"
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
    raise RuntimeError("Gemini servers are temporarily overloaded after 4 retries.")

def generate_lesson_content(topic):
    prompt = f"""
    You are 'Mukesh', a calm, expert XAUUSD trading mentor. Create a structured 16:9 YouTube tutorial package for: "{topic}".
    Return ONLY valid JSON with these exact keys:
    {{
        "title": "Catchy SEO YouTube Title in English/Hinglish (under 70 chars)",
        "thumbnail_headline": "Short 3-4 word bold hook for thumbnail in English (e.g. GOLD LIQUIDITY TRAP)",
        "narration_script": "A clear, engaging 180-word educational script in Devanagari Hinglish (Hindi + English trading words) explaining the concept step-by-step for Madhur voiceover. Include a brief educational disclaimer at the end.",
        "chart_points": ["Point 1: Concept Intro", "Point 2: Chart Structure", "Point 3: Liquidity / Key Zone", "Point 4: Risk Rule"],
        "description": "Detailed YouTube description in Hinglish with timestamps, key takeaways, and educational disclaimer.",
        "tags": ["XAUUSD", "Forex Trading Hindi", "Gold Trading", "SMC Trading", "Price Action"]
    }}
    """
    raw = call_gemini_with_retry(prompt)
    if raw.startswith("```json"):
        raw = raw[7:-3].strip()
    elif raw.startswith("```"):
        raw = raw[3:-3].strip()
    return json.loads(raw)
