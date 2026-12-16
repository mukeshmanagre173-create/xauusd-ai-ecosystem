import os
import time
import json
import wave
import asyncio
import edge_tts
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.patches import Rectangle
from moviepy.editor import VideoFileClip, AudioFileClip, CompositeAudioClip
from google import genai

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Noto Sans Devanagari", "DejaVu Sans"]
import matplotlib.font_manager as fm
fm._load_fontmanager(try_read_cache=False)


GEMINI_KEY = os.getenv("GEMINI_API_KEY")
VOICE = "hi-IN-MadhurNeural"
SHORTS_STATE_FILE = "shorts_progress.json"

QUIZ_PATTERNS = [
    {"name": "Double Bottom + Trendline Liquidity Trap", "direction": "BUY"},
    {"name": "3-Touch Trendline Breakout & Retest", "direction": "BUY"},
    {"name": "Double Top + Stop-Loss Hunting", "direction": "SELL"},
    {"name": "Head & Shoulders Liquidity Grab", "direction": "SELL"},
    {"name": "Falling Wedge Bullish Reversal", "direction": "BUY"},
    {"name": "Rising Wedge Retail Trap", "direction": "SELL"}
]

def get_next_pattern():
    idx = 0
    if os.path.exists(SHORTS_STATE_FILE):
        with open(SHORTS_STATE_FILE, "r") as f:
            idx = json.load(f).get("next_idx", 0)
    return idx, QUIZ_PATTERNS[idx % len(QUIZ_PATTERNS)]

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
    raise RuntimeError("Gemini servers temporarily busy.")

def generate_quiz_script(pattern):
    prompt = f"""
    Write a viral 48-second YouTube Shorts script in Devanagari Hinglish matching the exact style of 'Buy or Sell? Chart Patterns' for XAUUSD pattern: "{pattern['name']}" (Answer: {pattern['direction']}).
    Return ONLY valid JSON:
    {{
        "title": "Buy or Sell? {pattern['name']} #candlestickpatterns #Shorts",
        "narration": "Start with: 'आपके पास 5 सेकंड हैं, जल्दी बताओ यहाँ बाय करोगे या सेल? चलिए साथ में एनालिसिस करते हैं।' Then explain in Devanagari Hinglish: 1) Price lower lows/higher highs structure and support/resistance, 2) Trendline with 3 touches and stop-loss liquidity above/below, 3) Confirmation candle entry with strict SL and 1:3 target hit! Keep it 95-105 words, fast-paced and engaging, with a brief educational disclaimer at the end.",
        "description": "Buy or Sell? {pattern['name']} XAUUSD Price Action Strategy #XAUUSD #Trading #PriceAction #Shorts",
        "tags": ["Buy or Sell", "Chart Patterns", "XAUUSD", "Candlestick Patterns", "Shorts"]
    }}
    """
    raw = call_gemini_with_retry(prompt)
    if raw.startswith("```json"):
        raw = raw[7:-3].strip()
    elif raw.startswith("```"):
        raw = raw[3:-3].strip()
    return json.loads(raw)
def create_tick_tock_wav(filename="tick_tock.wav", seconds=5.5):
    sr = 44100
    t = np.linspace(0, seconds, int(sr * seconds), endpoint=False)
    audio = np.zeros_like(t)
    for sec in range(int(seconds * 2)):
        start_idx = int(sec * 0.5 * sr)
        pulse_len = int(0.04 * sr)
        if start_idx + pulse_len < len(audio):
            freq = 950 if sec % 2 == 0 else 750
            pt = np.linspace(0, 0.04, pulse_len, endpoint=False)
            envelope = np.exp(-pt * 80)
            audio[start_idx:start_idx + pulse_len] = 0.35 * np.sin(2 * np.pi * freq * pt) * envelope

    audio_int16 = np.int16(audio * 32767)
    with wave.open(filename, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(audio_int16.tobytes())
    return filename

def generate_pattern_candles(direction="BUY"):
    if direction == "BUY":
        closes = [
            2676, 2672, 2668, 2671, 2665, 2660, 2656, 2652,
            2656, 2661, 2664, 2660, 2656, 2653, 2650,
            2654, 2658, 2655, 2651, 2648.5,
            2653, 2657, 2661, 2664,
            2667, 2671, 2669, 2674, 2677, 2680, 2678, 2683, 2686, 2689, 2692, 2695
        ]
    else:
        closes = [
            2630, 2634, 2638, 2635, 2641, 2646, 2650, 2654,
            2650, 2645, 2642, 2646, 2650, 2653, 2656,
            2652, 2648, 2651, 2655, 2657.5,
            2653, 2649, 2645, 2642,
            2639, 2635, 2637, 2632, 2629, 2626, 2628, 2623, 2620, 2617, 2614, 2611
        ]

    rows = []
    prev_c = closes[0] + (2 if direction == "BUY" else -2)
    for i, c in enumerate(closes):
        o = prev_c
        wick_up = 2.4 if (direction == "SELL" and i == 19) else 1.1
        wick_dn = 2.6 if (direction == "BUY" and i == 19) else 1.1
        h = max(o, c) + wick_up
        l = min(o, c) - wick_dn
        rows.append({"open": o, "high": h, "low": l, "close": c})
        prev_c = c
    return pd.DataFrame(rows)

def plot_tv_candles(ax, df_slice):
    for idx, row in df_slice.iterrows():
        is_bull = row["close"] >= row["open"]
        color = "#089981" if is_bull else "#F23645"
        ax.plot([idx, idx], [row["low"], row["high"]], color=color, linewidth=1.8, zorder=2)
        lower = min(row["open"], row["close"])
        height = max(abs(row["close"] - row["open"]), 0.35)
        ax.bar(idx, height, bottom=lower, width=0.68, color=color, edgecolor=color, zorder=3)

async def _tts(text, out_file):
    comm = edge_tts.Communicate(text, VOICE, rate="+4%")
    await comm.save(out_file)
def build_9_16_short(slot="morning"):
    idx, pattern = get_next_pattern()
    direction = pattern["direction"]
    print(f"Building TradingView-Style Viral Short ({slot}): {pattern['name']}")
    data = generate_quiz_script(pattern)

    voice_file = f"short_{slot}_voice.mp3"
    asyncio.run(_tts(data["narration"], voice_file))
    tick_file = create_tick_tock_wav(f"tick_{slot}.wav", seconds=5.5)

    voice_clip = AudioFileClip(voice_file)
    tick_clip = AudioFileClip(tick_file)
    safe_duration = min(max(voice_clip.duration - 0.15, 10.0), 58.0)
    voice_clip = voice_clip.subclip(0, safe_duration)
    mixed_audio = CompositeAudioClip([voice_clip, tick_clip.set_start(0)])

    words = data["narration"].split()
    caption_chunks = [" ".join(words[i:i+4]) for i in range(0, len(words), 4)]

    fps = 18
    total_frames = int(safe_duration * fps) + 2
    df = generate_pattern_candles(direction)

    fig = plt.figure(figsize=(9, 16), dpi=120, facecolor="#131722")
    ax = fig.add_axes([0, 0, 1, 1], facecolor="#131722")

    def update(frame):
        ax.clear()
        ax.set_facecolor("#131722")
        ax.axis("off")
        ratio = frame / total_frames

        for gy in np.linspace(df["low"].min() - 4, df["high"].max() + 6, 10):
            ax.axhline(gy, color="#1E222D", linewidth=0.8, zorder=1)
        for gx in range(0, 38, 5):
            ax.axvline(gx, color="#1E222D", linewidth=0.8, zorder=1)

        ax.text(0.04, 0.96, "XAUUSD • 15m • OANDA", transform=ax.transAxes,
                color="#787B86", fontsize=13, fontweight="bold")
        ax.text(0.5, 0.5, "XAUUSD, 15", transform=ax.transAxes,
                color="#2A2E39", fontsize=42, fontweight="bold", ha="center", va="center", alpha=0.45, zorder=0)

        if ratio < 0.18:
            visible_candles = 23
            countdown = max(1, 5 - int((ratio / 0.18) * 5))
            ax.text(0.5, 0.89, "BUY OR SELL ?", transform=ax.transAxes,
                    color="#FFFFFF", fontsize=28, fontweight="bold", ha="center",
                    bbox=dict(facecolor="#2962FF", edgecolor="none", boxstyle="round,pad=0.5"))
            ax.text(0.5, 0.81, f"TIME: {countdown}s", transform=ax.transAxes,
                    color="#FACC15", fontsize=32, fontweight="bold", ha="center")
            ax.text(0.28, 0.15, "BUY", transform=ax.transAxes, color="#FFFFFF", fontsize=22, fontweight="bold",
                    ha="center", bbox=dict(facecolor="#089981", edgecolor="none", boxstyle="round,pad=0.55"))
            ax.text(0.72, 0.15, "SELL", transform=ax.transAxes, color="#FFFFFF", fontsize=22, fontweight="bold",
                    ha="center", bbox=dict(facecolor="#F23645", edgecolor="none", boxstyle="round,pad=0.55"))

        elif ratio < 0.66:
            visible_candles = 24
            sub_r = (ratio - 0.18) / 0.48
            if direction == "BUY":
                wx = [0, 7, 10, 14, 17, 19]
                wy = [2676, 2652, 2664, 2650, 2658, 2648.5]
                ax.plot(wx, wy, color="#38BDF8", linewidth=2.5, alpha=0.85, zorder=4)
                ax.axhspan(2648.5, 2652.0, xmin=0.15, xmax=0.72, color="#089981", alpha=0.22)
                ax.text(14, 2646.5, "SUPPORT + DOUBLE BOTTOM", color="#089981", fontsize=12, fontweight="bold", ha="center")

                if sub_r > 0.25:
                    tx_list = [2, 10, 17, 23]
                    ty_list = [2673, 2665.5, 2659.5, 2654.5]
                    ax.plot(tx_list, ty_list, color="#FACC15", linewidth=3, zorder=5)
                    ax.scatter([2, 10, 17], [2673, 2665.5, 2659.5], s=180, facecolors="none", edgecolors="#FACC15", linewidths=2.5, zorder=6)
                    ax.text(10, 2668.5, "3 TOUCHES VALID TRENDLINE", color="#FACC15", fontsize=12, fontweight="bold", ha="center")

                if sub_r > 0.55:
                    ax.text(16, 2665, "$$$ SELLERS SL", color="#F23645", fontsize=14, fontweight="bold")
                    ax.annotate("SL HUNTED", xy=(19, 2646), xytext=(11, 2641),
                                arrowprops=dict(facecolor="#FACC15", edgecolor="none", width=2, headwidth=8),
                                color="#FACC15", fontsize=12, fontweight="bold")
            else:
                wx = [0, 7, 10, 14, 17, 19]
                wy = [2630, 2654, 2642, 2656, 2648, 2657.5]
                ax.plot(wx, wy, color="#38BDF8", linewidth=2.5, alpha=0.85, zorder=4)
                ax.axhspan(2654.0, 2657.5, xmin=0.15, xmax=0.72, color="#F23645", alpha=0.22)
                ax.text(14, 2659.0, "RESISTANCE + DOUBLE TOP", color="#F23645", fontsize=12, fontweight="bold", ha="center")

                if sub_r > 0.25:
                    tx_list = [2, 10, 17, 23]
                    ty_list = [2632, 2641.5, 2647.5, 2652.5]
                    ax.plot(tx_list, ty_list, color="#FACC15", linewidth=3, zorder=5)
                    ax.scatter([2, 10, 17], [2632, 2641.5, 2647.5], s=180, facecolors="none", edgecolors="#FACC15", linewidths=2.5, zorder=6)
                    ax.text(10, 2638.0, "3 TOUCHES VALID TRENDLINE", color="#FACC15", fontsize=12, fontweight="bold", ha="center")

                if sub_r > 0.55:
                    ax.text(16, 2641, "$$$ BUYERS SL", color="#089981", fontsize=14, fontweight="bold")
                    ax.annotate("SL HUNTED", xy=(19, 2660), xytext=(11, 2665),
                                arrowprops=dict(facecolor="#FACC15", edgecolor="none", width=2, headwidth=8),
                                color="#FACC15", fontsize=12, fontweight="bold")

        else:
            reveal_prog = (ratio - 0.66) / 0.34
            visible_candles = min(24 + int(reveal_prog * 12), len(df))
            entry_p = float(df.iloc[23]["close"])

            if direction == "BUY":
                sl_p, tp_p = 2645.5, 2695.0
                ax.add_patch(Rectangle((23, sl_p), 12, entry_p - sl_p, facecolor="#F23645", alpha=0.32, zorder=1))
                ax.add_patch(Rectangle((23, entry_p), 12, tp_p - entry_p, facecolor="#089981", alpha=0.32, zorder=1))
            else:
                sl_p, tp_p = 2660.5, 2611.0
                ax.add_patch(Rectangle((23, entry_p), 12, sl_p - entry_p, facecolor="#F23645", alpha=0.32, zorder=1))
                ax.add_patch(Rectangle((23, tp_p), 12, entry_p - tp_p, facecolor="#089981", alpha=0.32, zorder=1))

            ax.plot([23, 35], [entry_p, entry_p], color="#787B86", linewidth=1.2)
            ax.text(29, (entry_p + tp_p) / 2, "Target: 1:3\nRisk/Reward: 3.00",
                    color="#FFFFFF", fontsize=12, fontweight="bold", ha="center", va="center",
                    bbox=dict(facecolor="#089981", edgecolor="none", boxstyle="round,pad=0.3"))

            if visible_candles >= 34:
                ax.text(0.5, 0.87, "TARGET HIT!", transform=ax.transAxes,
                        color="#FFFFFF", fontsize=26, fontweight="bold", ha="center",
                        bbox=dict(facecolor="#089981", edgecolor="none", boxstyle="round,pad=0.5"))

        plot_tv_candles(ax, df.iloc[:visible_candles])

        if caption_chunks:
            c_idx = min(int(ratio * len(caption_chunks)), len(caption_chunks) - 1)
            ax.text(0.5, 0.24, caption_chunks[c_idx], transform=ax.transAxes,
                    color="#FACC15", fontsize=19, fontweight="bold", ha="center",
                    bbox=dict(facecolor="#000000", edgecolor="none", alpha=0.78, boxstyle="round,pad=0.45"), zorder=10)

        ax.set_xlim(-1, 37)
        ax.set_ylim(df["low"].min() - 8, df["high"].max() + 10)
        ax.text(0.5, 0.03, "Educational Purpose Only | Not Financial Advice",
                transform=ax.transAxes, color="#787B86", fontsize=11, ha="center")

    ani = animation.FuncAnimation(fig, update, frames=total_frames, interval=1000/fps)
    raw_vid = f"raw_short_{slot}.mp4"
    ani.save(raw_vid, writer="ffmpeg", fps=fps)
    plt.close(fig)

    final_vid = f"short_{slot}.mp4"
    video_clip = VideoFileClip(raw_vid).subclip(0, safe_duration).set_audio(mixed_audio)
    video_clip.write_videofile(final_vid, codec="libx264", audio_codec="aac", fps=fps, logger=None)

    video_clip.close()
    mixed_audio.close()

    return {
        "type": "short",
        "slot": slot,
        "idx": idx,
        "topic": pattern["name"],
        "lesson": data,
        "video_path": final_vid
    }
