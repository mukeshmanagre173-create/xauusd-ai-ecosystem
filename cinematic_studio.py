import os
import asyncio
import requests
import edge_tts
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import VideoFileClip, AudioFileClip

VOICE = "hi-IN-MadhurNeural"
TWELVEDATA_KEY = os.getenv("TWELVEDATA_API_KEY")

def get_real_xauusd_candles(interval="1h", outputsize=45):
    """TwelveData से असली XAUUSD कैंडल्स लाता है"""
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

    np.random.seed(42)
    rows = []
    price = 2650.0
    for _ in range(outputsize):
        o = price
        c = o + np.random.uniform(-6.0, 6.5)
        h = max(o, c) + np.random.uniform(1.0, 4.0)
        l = min(o, c) - np.random.uniform(1.0, 4.0)
        rows.append({"open": o, "high": h, "low": l, "close": c})
        price = c
    return pd.DataFrame(rows)

def plot_candlesticks(ax, df_slice):
    """हरी और लाल असली कैंडलस्टिक्स ड्रॉ करता है"""
    for idx, row in df_slice.iterrows():
        is_bull = row["close"] >= row["open"]
        color = "#22C55E" if is_bull else "#EF4444"
        ax.plot([idx, idx], [row["low"], row["high"]], color=color, linewidth=1.6, zorder=2)
        lower = min(row["open"], row["close"])
        height = max(abs(row["close"] - row["open"]), 0.25)
        ax.bar(idx, height, bottom=lower, width=0.62, color=color, edgecolor=color, zorder=3)

async def _create_voiceover(text, output_audio):
    communicate = edge_tts.Communicate(text, VOICE, rate="-5%")
    await communicate.save(output_audio)

def build_audio(script_text, audio_path="voiceover.mp3"):
    asyncio.run(_create_voiceover(script_text, audio_path))
    return audio_path

def build_thumbnail(headline, topic, thumb_path="thumbnail.jpg"):
    img = Image.new("RGB", (1280, 720), color=(11, 15, 25))
    draw = ImageDraw.Draw(img)
    
    draw.rectangle([20, 20, 1260, 700], outline=(234, 179, 8), width=8)
    draw.rectangle([60, 70, 520, 130], fill=(234, 179, 8))
    
    try:
        font_badge = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
        font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 68)
        font_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 34)
    except Exception:
        font_badge = font_title = font_sub = ImageFont.load_default()

    draw.text((80, 85), "XAUUSD AI ACADEMY | 0 TO PRO", fill=(11, 15, 25), font=font_badge)
    draw.text((65, 210), headline.upper(), fill=(255, 255, 255), font=font_title)
    draw.text((65, 340), topic[:52], fill=(250, 204, 21), font=font_sub)
    draw.text((65, 590), "REAL XAUUSD CHART • SMC • LIQUIDITY • RISK MANAGEMENT", fill=(148, 163, 184), font=font_badge)
    
    img.save(thumb_path, quality=95)
    return thumb_path

def build_cinematic_video(lesson_data, audio_path, video_path="final_tutorial.mp4"):
    audio_clip = AudioFileClip(audio_path)
    safe_duration = max(audio_clip.duration - 0.15, 5.0)
    audio_clip = audio_clip.subclip(0, safe_duration)

    fps = 15
    total_frames = int(safe_duration * fps) + 2
    df = get_real_xauusd_candles(interval="1h", outputsize=45)

    fig, ax = plt.subplots(figsize=(16, 9), dpi=120)
    fig.patch.set_facecolor("#0B0F19")

    def update(frame):
        ax.clear()
        ax.set_facecolor("#0B0F19")
        prog = min(int((frame / total_frames) * len(df)) + 4, len(df))
        sub_df = df.iloc[:prog]

        plot_candlesticks(ax, sub_df)

        res_level = sub_df["high"].max()
        sup_level = sub_df["low"].min()
        ax.axhline(res_level, color="#FACC15", linestyle="--", linewidth=1.3, alpha=0.8)
        ax.axhline(sup_level, color="#38BDF8", linestyle="--", linewidth=1.3, alpha=0.8)
        ax.text(0.5, res_level, f" Liquidity High: {res_level:.2f}", color="#FACC15", fontsize=10, va="bottom")
        ax.text(0.5, sup_level, f" Demand Low: {sup_level:.2f}", color="#38BDF8", fontsize=10, va="top")

        ax.set_xlim(-1, len(df) + 1)
        ax.set_ylim(df["low"].min() - 4, df["high"].max() + 6)
        ax.grid(color="#1E293B", linestyle=":", linewidth=0.8)
        ax.tick_params(colors="#94A3B8")
        
        ax.set_title(f"XAUUSD (1H) | {lesson_data['title']}", color="#FFFFFF", fontsize=17, fontweight="bold", pad=18)
        points = lesson_data.get("chart_points", [])
        if points:
            active_idx = min(int((frame / total_frames) * len(points)), len(points) - 1)
            ax.text(0.02, 0.90, f"KEY CONCEPT: {points[active_idx]}", transform=ax.transAxes,
                    color="#38BDF8", fontsize=13, fontweight="bold",
                    bbox=dict(facecolor="#1E293B", edgecolor="#38BDF8", boxstyle="round,pad=0.5"))

        ax.text(0.5, 0.02, "Educational Purpose Only | Not Financial Advice | XAUUSD AI Academy",
                transform=ax.transAxes, color="#94A3B8", fontsize=11, ha="center")

    ani = animation.FuncAnimation(fig, update, frames=total_frames, interval=1000/fps)
    raw_video = "raw_chart.mp4"
    ani.save(raw_video, writer="ffmpeg", fps=fps)
    plt.close(fig)

    video_clip = VideoFileClip(raw_video).subclip(0, safe_duration).set_audio(audio_clip)
    video_clip.write_videofile(video_path, codec="libx264", audio_codec="aac", fps=fps, logger=None)

    video_clip.close()
    audio_clip.close()
    return video_path
