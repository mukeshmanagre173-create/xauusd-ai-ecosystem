import asyncio
import edge_tts
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import VideoFileClip, AudioFileClip

VOICE = "hi-IN-MadhurNeural"

async def _create_voiceover(text, output_audio):
    communicate = edge_tts.Communicate(text, VOICE, rate="-5%")
    await communicate.save(output_audio)

def build_audio(script_text, audio_path="voiceover.mp3"):
    asyncio.run(_create_voiceover(script_text, audio_path))
    return audio_path

def build_thumbnail(headline, topic, thumb_path="thumbnail.jpg"):
    img = Image.new("RGB", (1280, 720), color=(12, 16, 24))
    draw = ImageDraw.Draw(img)
    
    # गोल्डन बॉर्डर और एक्सेंट
    draw.rectangle([20, 20, 1260, 700], outline=(212, 175, 55), width=6)
    draw.rectangle([60, 80, 420, 135], fill=(212, 175, 55))
    
    font_small = ImageFont.load_default()
    draw.text((80, 98), "XAUUSD AI ACADEMY | 0 TO PRO", fill=(12, 16, 24))
    
    # मुख्य हेडलाइन और टॉपिक (बड़े आकार में)
    draw.text((70, 220), headline.upper(), fill=(255, 255, 255))
    draw.text((70, 340), topic, fill=(212, 175, 55))
    draw.text((70, 580), "SMC • LIQUIDITY • PRICE ACTION • RISK MANAGEMENT", fill=(160, 175, 195))
    
    img.save(thumb_path, quality=95)
    return thumb_path

def build_cinematic_video(lesson_data, audio_path, video_path="final_tutorial.mp4"):
    audio_clip = AudioFileClip(audio_path)
    duration = audio_clip.duration + 1.5
    fps = 15
    total_frames = int(duration * fps)

    # सिंथेटिक प्राइस एक्शन चार्ट डेटा (शैक्षिक उदाहरण के लिए)
    np.random.seed(42)
    prices = [2650.0]
    for _ in range(59):
        prices.append(prices[-1] + np.random.uniform(-4.5, 5.2))

    fig, ax = plt.subplots(figsize=(16, 9), dpi=120)
    fig.patch.set_facecolor("#0B0F19")
    ax.set_facecolor("#0B0F19")

    def update(frame):
        ax.clear()
        ax.set_facecolor("#0B0F19")
        progress = min(int((frame / total_frames) * len(prices)) + 2, len(prices))
        x = np.arange(progress)
        y = prices[:progress]

        ax.plot(x, y, color="#F5B041", linewidth=3, label="XAUUSD Structure")
        ax.fill_between(x, y, min(prices) - 5, color="#F5B041", alpha=0.12)
        ax.grid(color="#1E293B", linestyle="--", linewidth=0.8)
        ax.tick_params(colors="#94A3B8")
        
        # हेडर और बुलेट पॉइंट्स
        ax.set_title(lesson_data["title"], color="#FFFFFF", fontsize=18, fontweight="bold", pad=20)
        points = lesson_data.get("chart_points", [])
        active_idx = min(int((frame / total_frames) * len(points)), len(points) - 1) if points else 0
        if points:
            ax.text(0.03, 0.88, f"KEY CONCEPT: {points[active_idx]}", transform=ax.transAxes,
                    color="#38BDF8", fontsize=14, fontweight="bold",
                    bbox=dict(facecolor="#1E293B", edgecolor="#38BDF8", boxstyle="round,pad=0.5"))

        # शैक्षिक डिस्क्लेमर टिकर
        ax.text(0.5, 0.03, "Educational Purpose Only | Not Financial Advice | XAUUSD AI Academy",
                transform=ax.transAxes, color="#94A3B8", fontsize=11, ha="center")

    ani = animation.FuncAnimation(fig, update, frames=total_frames, interval=1000/fps)
    raw_video = "raw_chart.mp4"
    ani.save(raw_video, writer="ffmpeg", fps=fps)
    plt.close(fig)

    video_clip = VideoFileClip(raw_video).set_audio(audio_clip)
    video_clip.write_videofile(video_path, codec="libx264", audio_codec="aac", fps=fps, logger=None)
    return video_path
