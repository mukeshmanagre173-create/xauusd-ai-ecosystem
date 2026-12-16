import os
import asyncio
import edge_tts
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import matplotlib.animation as animation
from matplotlib.patches import Rectangle
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import VideoFileClip, AudioFileClip

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Noto Sans Devanagari", "DejaVu Sans"]
fm._load_fontmanager(try_read_cache=False)

VOICE = "hi-IN-MadhurNeural"

def build_masterclass_candles():
    """45 कैंडल्स का परफेक्ट प्राइस एक्शन चार्ट: रिजेक्शन -> ब्रेकआउट -> रीटेस्ट -> 20 EMA क्रॉसओवर टारगेट"""
    closes = [
        2665, 2660, 2655, 2651, 2656, 2662, 2666, 2661,  # 0-7: पहला रिजेक्शन
        2655, 2650.5, 2655, 2661, 2665.5, 2660, 2654,    # 8-14: दूसरा रिजेक्शन (Support 2650, Res 2666)
        2650.2, 2656, 2662, 2666.2, 2660, 2654, 2649.8,  # 15-21: तीसरा रिजेक्शन (Multiple Rejections)
        2645, 2641, 2638, 2642, 2646, 2649.5,            # 22-27: सपोर्ट ब्रेक और रीटेस्ट (Role Reversal!)
        2645, 2641, 2637, 2634, 2631, 2628, 2626,        # 28-34: गिरावट और बेस
        2630, 2635, 2639, 2643, 2646, 2648, 2650, 2653, 2656, 2660 # 35-44: बुलिश रिवर्सल + EMA क्रॉस
    ]
    rows = []
    prev_c = 2668.0
    for i, c in enumerate(closes):
        o = prev_c
        h = max(o, c) + (1.8 if i in [6, 12, 18, 27] else 0.9)
        l = min(o, c) - (1.8 if i in [3, 9, 15, 21] else 0.9)
        rows.append({"open": o, "high": h, "low": l, "close": c})
        prev_c = c
    df = pd.DataFrame(rows)
    df["ema20"] = df["close"].ewm(span=10).mean()
    return df

def plot_tv_candles(ax, df_slice):
    for idx, row in df_slice.iterrows():
        is_bull = row["close"] >= row["open"]
        color = "#089981" if is_bull else "#F23645"
        ax.plot([idx, idx], [row["low"], row["high"]], color=color, linewidth=1.6, zorder=3)
        lower = min(row["open"], row["close"])
        height = max(abs(row["close"] - row["open"]), 0.3)
        ax.bar(idx, height, bottom=lower, width=0.64, color=color, edgecolor=color, zorder=4)

async def _create_voiceover(text, output_audio):
    communicate = edge_tts.Communicate(text, VOICE, rate="-3%")
    await communicate.save(output_audio)

def build_audio(script_text, audio_path="voiceover.mp3"):
    asyncio.run(_create_voiceover(script_text, audio_path))
    return audio_path

def build_thumbnail(headline, topic, thumb_path="thumbnail.jpg"):
    img = Image.new("RGB", (1280, 720), color=(19, 23, 34))
    draw = ImageDraw.Draw(img)
    draw.rectangle([18, 18, 1262, 702], outline=(41, 98, 255), width=8)
    draw.rectangle([60, 65, 580, 125], fill=(242, 54, 69))
    
    try:
        font_badge = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
        font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 72)
        font_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
    except Exception:
        font_badge = font_title = font_sub = ImageFont.load_default()

    draw.text((80, 80), "STOP DRAWING WRONG LINES!", fill=(255, 255, 255), font=font_badge)
    draw.text((65, 200), headline.upper(), fill=(250, 204, 21), font=font_title)
    draw.text((65, 330), topic[:46], fill=(255, 255, 255), font=font_sub)
    draw.text((65, 585), "GOOD vs BAD CHART • 3 CONFIRMATION STRATEGY", fill=(8, 153, 129), font=font_badge)
    img.save(thumb_path, quality=95)
    return thumb_path
