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
    closes = [
        2665, 2660, 2655, 2651, 2656, 2662, 2666, 2661,
        2655, 2650.5, 2655, 2661, 2665.5, 2660, 2654,
        2650.2, 2656, 2662, 2666.2, 2660, 2654, 2649.8,
        2645, 2641, 2638, 2642, 2646, 2649.5,
        2645, 2641, 2637, 2634, 2631, 2628, 2626,
        2630, 2635, 2639, 2643, 2646, 2648, 2650, 2653, 2656, 2660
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

def build_cinematic_video(lesson_data, audio_path, video_path="final_tutorial.mp4"):
    audio_clip = AudioFileClip(audio_path)
    safe_duration = max(audio_clip.duration - 0.15, 10.0)
    audio_clip = audio_clip.subclip(0, safe_duration)

    fps = 16
    total_frames = int(safe_duration * fps) + 2
    df = build_masterclass_candles()
    rules = lesson_data.get("rule_labels", [
        "MISTAKE: Messy Lines", "RULE 1: Multiple Rejections",
        "RULE 3: Role Reversal", "STRATEGY: Zone + Candle + EMA", "SAFE SL & TARGET"
    ])

    words = lesson_data["narration_script"].split()
    caption_chunks = [" ".join(words[i:i+7]) for i in range(0, len(words), 7)]

    fig = plt.figure(figsize=(16, 9), dpi=120, facecolor="#131722")
    ax = fig.add_axes([0.03, 0.06, 0.94, 0.86], facecolor="#131722")

    messy_levels = [2633, 2639, 2644, 2648, 2652, 2656, 2660, 2664, 2668]

    def update(frame):
        ax.clear()
        ax.set_facecolor("#131722")
        ratio = frame / total_frames
        stage = min(int(ratio * 5), 4)

        ax.grid(color="#1E222D", linewidth=0.8, zorder=1)
        ax.tick_params(colors="#787B86", labelsize=10)
        ax.text(0.01, 0.95, "XAUUSD • 15m • TradingView Masterclass", transform=ax.transAxes,
                color="#787B86", fontsize=12, fontweight="bold")

        if stage == 0:
            visible = 24
            for messy_y in messy_levels:
                ax.axhline(messy_y, color="#F23645", linestyle="--", linewidth=1.2, alpha=0.75)
            ax.text(0.5, 0.82, "WRONG! 90% Beginners Draw Too Many Confusing Lines", transform=ax.transAxes,
                    color="#FFFFFF", fontsize=16, fontweight="bold", ha="center",
                    bbox=dict(facecolor="#F23645", edgecolor="none", boxstyle="round,pad=0.5"))

        elif stage == 1:
            visible = 24
            ax.axhspan(2665.0, 2668.0, color="#F23645", alpha=0.22)
            ax.axhspan(2649.0, 2652.0, color="#089981", alpha=0.22)
            ax.text(2, 2668.5, "STRONG RESISTANCE ZONE (3 Rejections)", color="#F23645", fontsize=12, fontweight="bold")
            ax.text(2, 2646.5, "STRONG SUPPORT ZONE (3 Rejections)", color="#089981", fontsize=12, fontweight="bold")
            ax.scatter([6, 12, 18], [2667, 2666.5, 2667.2], s=220, facecolors="none", edgecolors="#FACC15", linewidths=2.5, zorder=6)
            ax.scatter([3, 9, 15], [2650, 2649.5, 2649.2], s=220, facecolors="none", edgecolors="#FACC15", linewidths=2.5, zorder=6)

        elif stage == 2:
            visible = 30
            ax.axhspan(2649.0, 2652.0, color="#38BDF8", alpha=0.25)
            ax.text(2, 2652.8, "SUPPORT BROKEN -> NOW ACTING AS RESISTANCE (RETEST)", color="#38BDF8", fontsize=12, fontweight="bold")
            ax.annotate("RETEST REJECTION!", xy=(27, 2650.5), xytext=(20, 2659),
                        arrowprops=dict(facecolor="#FACC15", edgecolor="none", width=2.5, headwidth=9),
                        color="#FACC15", fontsize=13, fontweight="bold")

        elif stage == 3:
            visible = 38
            ax.axhspan(2625.0, 2628.5, color="#089981", alpha=0.25)
            ax.plot(df.index[:visible], df["ema20"].iloc[:visible], color="#2962FF", linewidth=2.5, zorder=5)
            ax.text(35, 2623.0, "1) Key Zone + 2) Bullish Candle + 3) 20 EMA Crossover",
                    color="#089981", fontsize=12, fontweight="bold", ha="center")

        else:
            visible = len(df)
            ax.axhspan(2625.0, 2628.5, color="#089981", alpha=0.22)
            ax.plot(df.index[:visible], df["ema20"].iloc[:visible], color="#2962FF", linewidth=2.5, zorder=5)
            entry_p, sl_p, tp_p = 2639.0, 2622.5, 2666.0
            ax.add_patch(Rectangle((37, sl_p), 7, entry_p - sl_p, facecolor="#F23645", alpha=0.30, zorder=1))
            ax.add_patch(Rectangle((37, entry_p), 7, tp_p - entry_p, facecolor="#089981", alpha=0.30, zorder=1))
            ax.text(40.5, 2620.0, "Safe SL (Beyond Zone)", color="#F23645", fontsize=11, fontweight="bold", ha="center")
            ax.text(40.5, 2667.0, "Target: Next Key Level", color="#089981", fontsize=11, fontweight="bold", ha="center")

        plot_tv_candles(ax, df.iloc[:visible])

        ax.text(0.5, 0.94, rules[stage], transform=ax.transAxes,
                color="#090D16", fontsize=14, fontweight="bold", ha="center",
                bbox=dict(facecolor="#FACC15", edgecolor="none", boxstyle="round,pad=0.45"), zorder=10)

        if caption_chunks:
            c_idx = min(int(ratio * len(caption_chunks)), len(caption_chunks) - 1)
            ax.text(0.5, 0.08, caption_chunks[c_idx], transform=ax.transAxes,
                    color="#FFFFFF", fontsize=15, fontweight="bold", ha="center",
                    bbox=dict(facecolor="#000000", edgecolor="#2962FF", alpha=0.85, boxstyle="round,pad=0.4"), zorder=10)

        ax.set_xlim(-1, 46)
        ax.set_ylim(2618, 2675)

    ani = animation.FuncAnimation(fig, update, frames=total_frames, interval=1000/fps)
    raw_video = "raw_chart.mp4"
    ani.save(raw_video, writer="ffmpeg", fps=fps)
    plt.close(fig)

    video_clip = VideoFileClip(raw_video).subclip(0, safe_duration).set_audio(audio_clip)
    video_clip.write_videofile(video_path, codec="libx264", audio_codec="aac", fps=fps, logger=None)

    video_clip.close()
    audio_clip.close()
    return video_path
