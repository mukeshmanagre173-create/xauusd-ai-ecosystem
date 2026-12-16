import os
import time
import json
import asyncio
import requests
import edge_tts
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from moviepy.editor import VideoFileClip, AudioFileClip
from google import genai

GEMINI_KEY = os.getenv("GEMINI_API_KEY")
TWELVEDATA_KEY = os.getenv("TWELVEDATA_API_KEY")
VOICE = "hi-IN-MadhurNeural"
SHORTS_STATE_FILE = "shorts_progress.json"

SHORTS_STRATEGIES = [
    "London Session Open Breakout Strategy in XAUUSD",
    "Asian Range Liquidity Sweep Trap in Gold",
    "Fair Value Gap (FVG) Sniper Entry Setup",
    "50 EMA + Market Structure Shift (MSS) Scalping",
    "DXY Divergence Secret for XAUUSD Reversals",
    "Order Block + Fibonacci 61.8% Golden Zone",
    "NY Session Killzone Stop-Hunt Strategy",
    "Double Top Liquidity Grab vs Real Breakout",
    "1:3 Risk-Reward Rule to Save Your Gold Account",
    "How to Avoid Fake Breakouts Before USD News"
]

def get_real_xauusd_candles(interval="15min", outputsize=32):
    try:
        host = "api." + "twelvedata.com"
        url = f"https://{host}/time_series"
        params = {
            "symbol": "XAU/USD",
            "interval": interval,
            "outputsize": outputsize,
            "apikey": TWELVEDATA_KEY
        }
        res = requests.get(url, params=params, timeout=15).json()
        if "values" in res:
            df = pd.DataFrame(res["values"]).iloc[::-1].reset_index(drop=True)
            for col in ["open", "high", "low", "close"]:
                df[col] = df[col].astype(float)
            return df
    except Exception as e:
        print("Using fallback candle data:", e)

    np.random.seed(99)
    rows = []
    price = 2645.0
    for _ in range(outputsize):
        o = price
        c = o + np.random.uniform(-4.5, 5.0)
        h = max(o, c) + np.random.uniform(0.8, 3.0)
        l = min(o, c) - np.random.uniform(0.8, 3.0)
        rows.append({"open": o, "high": h, "low": l, "close": c})
        price = c
    return pd.DataFrame(rows)

def plot_candlesticks(ax, df_slice):
    for idx, row in df_slice.iterrows():
        is_bull = row["close"] >= row["open"]
        color = "#22C55E" if is_bull else "#EF4444"
        ax.plot([idx, idx], [row["low"], row["high"]], color=color, linewidth=1.8, zorder=2)
        lower = min(row["open"], row["close"])
        height = max(abs(row["close"] - row["open"]), 0.2)
        ax.bar(idx, height, bottom=lower, width=0.65, color=color, edgecolor=color, zorder=3)

def get_next_strategy():
    idx = 0
    if os.path.exists(SHORTS_STATE_FILE):
        with open(SHORTS_STATE_FILE, "r") as f:
            idx = json.load(f).get("next_idx", 0)
    strategy = SHORTS_STRATEGIES[idx % len(SHORTS_STRATEGIES)]
    return idx, strategy

def save_next_strategy(idx):
    with open(SHORTS_STATE_FILE, "w") as f:
        json.dump({"next_idx": idx + 1}, f)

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

def generate_short_script(strategy):
    prompt = f"""
    Create a high-retention 45-second YouTube Shorts script in Devanagari Hinglish (Hindi + English trading terms) on: "{strategy}".
    Return ONLY valid JSON:
    {{
        "title": "Catchy YouTube Shorts Title with #Shorts (under 65 chars)",
        "hook_text": "3-4 WORD BOLD HOOK (e.g. GOLD TRAP SECRET)",
        "narration": "Crisp 95-word energetic educational script in Devanagari Hinglish for Madhur voiceover. Start with a strong hook, explain the 3-step strategy clearly, and end with a brief educational disclaimer.",
        "steps": ["STEP 1: Mark Key Level", "STEP 2: Wait for Liquidity Sweep", "STEP 3: Enter with Strict SL"],
        "description": "Short Hinglish description with hashtags #XAUUSD #ForexTrading #SMC #Shorts and educational disclaimer.",
        "tags": ["XAUUSD", "Shorts", "Forex Strategy", "Gold Trading", "SMC Hindi"]
    }}
    """
    raw = call_gemini_with_retry(prompt)
    if raw.startswith("```json"):
        raw = raw[7:-3].strip()
    elif raw.startswith("```"):
        raw = raw[3:-3].strip()
    return json.loads(raw)

async def _tts(text, out_file):
    comm = edge_tts.Communicate(text, VOICE, rate="+2%")
    await comm.save(out_file)

def build_9_16_short(slot="morning"):
    idx, strategy = get_next_strategy()
    print(f"Building 9:16 Real Candlestick Short ({slot}): {strategy}")
    data = generate_short_script(strategy)

    audio_file = f"short_{slot}_voice.mp3"
    asyncio.run(_tts(data["narration"], audio_file))

    audio_clip = AudioFileClip(audio_file)
    safe_duration = min(max(audio_clip.duration - 0.15, 5.0), 58.0)
    audio_clip = audio_clip.subclip(0, safe_duration)

    fps = 15
    total_frames = int(safe_duration * fps) + 2
    df = get_real_xauusd_candles(interval="15min", outputsize=32)

    fig, ax = plt.subplots(figsize=(9, 16), dpi=120)
    fig.patch.set_facecolor("#090D16")

    def update(frame):
        ax.clear()
        ax.set_facecolor("#090D16")
        prog = min(int((frame / total_frames) * len(df)) + 3, len(df))
        sub_df = df.iloc[:prog]

        plot_candlesticks(ax, sub_df)

        # लिक्विडिटी लेवल्स
        res_lvl = sub_df["high"].max()
        sup_lvl = sub_df["low"].min()
        ax.axhline(res_lvl, color="#FACC15", linestyle="--", linewidth=1.5, alpha=0.85)
        ax.axhline(sup_lvl, color="#38BDF8", linestyle="--", linewidth=1.5, alpha=0.85)

        ax.set_xlim(-1, len(df) + 1)
        ax.set_ylim(df["low"].min() - 5, df["high"].max() + 7)
        ax.grid(color="#1E293B", linestyle=":", linewidth=0.8)
        ax.tick_params(colors="#64748B", labelsize=11)

        ax.text(0.5, 0.93, data["hook_text"].upper(), transform=ax.transAxes,
                color="#090D16", fontsize=21, fontweight="bold", ha="center",
                bbox=dict(facecolor="#FACC15", edgecolor="none", boxstyle="round,pad=0.6"))

        ax.text(0.5, 0.86, f"XAUUSD 15M | {strategy}", transform=ax.transAxes,
                color="#FFFFFF", fontsize=13, fontweight="bold", ha="center", wrap=True)

        steps = data.get("steps", [])
        if steps:
            s_idx = min(int((frame / total_frames) * len(steps)), len(steps) - 1)
            ax.text(0.5, 0.13, steps[s_idx], transform=ax.transAxes,
                    color="#38BDF8", fontsize=17, fontweight="bold", ha="center",
                    bbox=dict(facecolor="#1E293B", edgecolor="#38BDF8", linewidth=2, boxstyle="round,pad=0.6"))

        ax.text(0.5, 0.04, "Educational Only | Not Financial Advice",
                transform=ax.transAxes, color="#94A3B8", fontsize=12, ha="center")

    ani = animation.FuncAnimation(fig, update, frames=total_frames, interval=1000/fps)
    raw_vid = f"raw_short_{slot}.mp4"
    ani.save(raw_vid, writer="ffmpeg", fps=fps)
    plt.close(fig)

    final_vid = f"short_{slot}.mp4"
    video_clip = VideoFileClip(raw_vid).subclip(0, safe_duration).set_audio(audio_clip)
    video_clip.write_videofile(final_vid, codec="libx264", audio_codec="aac", fps=fps, logger=None)

    video_clip.close()
    audio_clip.close()

    return {
        "type": "short",
        "slot": slot,
        "idx": idx,
        "topic": strategy,
        "lesson": data,
        "video_path": final_vid
    }
