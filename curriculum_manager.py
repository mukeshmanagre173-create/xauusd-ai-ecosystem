import os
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

def generate_lesson_content(topic):
    client = genai.Client(api_key=GEMINI_KEY)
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
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )
    raw = response.text.strip()
    if raw.startswith("```json"):
        raw = raw[7:-3].strip()
    elif raw.startswith("```"):
        raw = raw[3:-3].strip()
    return json.loads(raw)
