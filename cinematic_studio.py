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

    def update(frame):
        ax.clear()
        ax.set_facecolor("#131722")
        ratio = frame / total_frames
        stage = min(int(ratio * 5), 4)

        ax.grid(color="#1E222D", linewidth=0.8, zorder=1)
        ax.tick_params(colors="#787B86", labelsize=10)
        ax.text(0.01, 0.95, "XAUUSD • 15m • TradingView Masterclass", transform=ax.transAxes,
                color="#787B86", fontsize=12, fontweight="bold")

        # स्टेज 0 (0-20%): WRONG vs RIGHT (90% बिगिनर्स की गलती - ढेर सारी उलझी लाइनें)
        if stage == 0:
            visible = 24
            for messy_y in:
                ax.axhline(messy_y, color="#F23645", linestyle="--", linewidth=1.2, alpha=0.75)
            ax.text(0.5, 0.82, "WRONG! 90% Beginners Draw Too Many Confusing Lines", transform=ax.transAxes,
                    color="#FFFFFF", fontsize=16, fontweight="bold", ha="center",
                    bbox=dict(facecolor="#F23645", edgecolor="none", boxstyle="round,pad=0.5"))

        # स्टेज 1 (20-40%): RULE 1 & 2 - केवल 2 असली ज़ोन और 3 Multiple Rejections सर्कल्स
        elif stage == 1:
            visible = 24
            ax.axhspan(2665.0, 2668.0, color="#F23645", alpha=0.22)
            ax.axhspan(2649.0, 2652.0, color="#089981", alpha=0.22)
            ax.text(2, 2668.5, "STRONG RESISTANCE ZONE (3 Rejections)", color="#F23645", fontsize=12, fontweight="bold")
            ax.text(2, 2646.5, "STRONG SUPPORT ZONE (3 Rejections)", color="#089981", fontsize=12, fontweight="bold")
            # 3 टच सर्कल्स
            ax.scatter([6, 12, 18], [2667, 2666.5, 2667.2], s=220, facecolors="none", edgecolors="#FACC15", linewidths=2.5, zorder=6)
            ax.scatter([3, 9, 15], [2650, 2649.5, 2649.2], s=220, facecolors="none", edgecolors="#FACC15", linewidths=2.5, zorder=6)

        # स्टेज 2 (40-60%): RULE 3 & 4 - Role Reversal (Support टूटकर Resistance बनना)
        elif stage == 2:
            visible = 30
            ax.axhspan(2649.0, 2652.0, color="#38BDF8", alpha=0.25)
            ax.text(2, 2652.8, "SUPPORT BROKEN -> NOW ACTING AS RESISTANCE (RETEST)", color="#38BDF8", fontsize=12, fontweight="bold")
            ax.annotate("RETEST REJECTION!", xy=(27, 2650.5), xytext=(20, 2659),
                        arrowprops=dict(facecolor="#FACC15", edgecolor="none", width=2.5, headwidth=9),
                        color="#FACC15", fontsize=13, fontweight="bold")

        # स्टेज 3 (60-80%): 3-CONFIRMATION STRATEGY (Zone + Reversal Candle + 20 EMA)
        elif stage == 3:
            visible = 38
            ax.axhspan(2625.0, 2628.5, color="#089981", alpha=0.25)
            ax.plot(df.index[:visible], df["ema20"].iloc[:visible], color="#2962FF", linewidth=2.5, label="20 EMA", zorder=5)
            ax.text(35, 2623.0, "1) Key Zone + 2) Bullish Candle + 3) 20 EMA Crossover",
                    color="#089981", fontsize=12, fontweight="bold", ha="center")

        # स्टेज 4 (80-100%): SAFE SL BEYOND ZONE & TARGET HIT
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

        # ऊपर सक्रिय स्टेज का बैज
        ax.text(0.5, 0.94, rules[stage], transform=ax.transAxes,
                color="#090D16", fontsize=14, fontweight="bold", ha="center",
                bbox=dict(facecolor="#FACC15", edgecolor="none", boxstyle="round,pad=0.45"), zorder=10)

        # नीचे हिंदी सबटाइटल्स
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
