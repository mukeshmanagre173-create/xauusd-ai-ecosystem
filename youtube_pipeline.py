import os
import sys
import glob
import json
import requests
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from curriculum_manager import get_today_topic, advance_day_index, generate_lesson_content
from cinematic_studio import build_audio, build_thumbnail, build_cinematic_video
from shorts_generator import build_9_16_short, save_next_strategy

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ADMIN_CHAT_ID = os.getenv("TELEGRAM_ADMIN_CHAT_ID")
QUEUE_FILE = "approval_queue.json"

def tg_url(method):
    host = "api." + "telegram.org"
    return f"https://{host}/bot{BOT_TOKEN}/{method}"

def load_queue():
    if os.path.exists(QUEUE_FILE):
        with open(QUEUE_FILE, "r") as f:
            return json.load(f)
    return {}

def save_queue(q):
    with open(QUEUE_FILE, "w") as f:
        json.dump(q, f, indent=2)

def cleanup_media_files(item):
    """अपलोड या रिजेक्ट होने के बाद पुरानी वीडियो, ऑडियो और थंबनेल फ़ाइलें हटाता है"""
    files_to_remove = [
        item.get("video_path"),
        item.get("thumb_path"),
        "raw_chart.mp4",
        "voiceover.mp3"
    ]
    if item.get("type") == "short":
        slot = item.get("slot", "")
        files_to_remove.extend([
            f"raw_short_{slot}.mp4",
            f"short_{slot}_voice.mp3",
            f"tick_{slot}.wav"
        ])

    for fpath in files_to_remove:
        if fpath and os.path.exists(fpath):
            try:
                os.remove(fpath)
                print(f"Cleaned up temporary file: {fpath}")
            except Exception as e:
                print(f"Cleanup skip for {fpath}: {e}")

def generate_long():
    day_idx, topic = get_today_topic()
    print(f"Generating 16:9 Masterclass: {topic}")
    lesson = generate_lesson_content(topic)
    audio_path = build_audio(lesson["narration_script"])
    thumb_path = build_thumbnail(lesson["thumbnail_headline"], topic)
    video_path = build_cinematic_video(lesson, audio_path)

    q = load_queue()
    q["long"] = {
        "type": "long",
        "day_idx": day_idx,
        "topic": topic,
        "lesson": lesson,
        "video_path": video_path,
        "thumb_path": thumb_path
    }
    save_queue(q)
    send_for_approval("long", f"🎬 **16:9 Masterclass Ready!**\n📌 **Topic:** {topic}\n📝 **Title:** {lesson['title']}", video_path)

def generate_short(slot):
    item = build_9_16_short(slot)
    q = load_queue()
    q[f"short_{slot}"] = item
    save_queue(q)
    
    time_label = "12:30 PM IST" if slot == "morning" else "5:30 PM IST"
    caption = (
        f"📱 **9:16 Buy/Sell Quiz Short ({time_label} Slot)**\n\n"
        f"🎯 **Pattern:** {item['topic']}\n"
        f"📝 **Title:** {item['lesson']['title']}\n"
        f"🎙️ **Voice:** Madhur + Tick-Tock Timer"
    )
    send_for_approval(f"short_{slot}", caption, item["video_path"])
def send_for_approval(item_key, caption, video_path):
    if not ADMIN_CHAT_ID or not BOT_TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN ya TELEGRAM_ADMIN_CHAT_ID Secret missing hai!")

    keyboard = {
        "inline_keyboard": [[
            {"text": "✅ Approve & Upload", "callback_data": f"approve:{item_key}"},
            {"text": "❌ Reject", "callback_data": f"reject:{item_key}"}
        ]]
    }
    with open(video_path, "rb") as vf:
        res = requests.post(
            tg_url("sendVideo"),
            data={
                "chat_id": str(ADMIN_CHAT_ID).strip(),
                "caption": caption,
                "parse_mode": "Markdown",
                "reply_markup": json.dumps(keyboard)
            },
            files={"video": vf},
            timeout=120
        )
        print("Telegram Response:", res.status_code)
        res.raise_for_status()

def upload_to_youtube(item):
    lesson = item["lesson"]
    
    if not os.path.exists(item["video_path"]):
        print("Rebuilding missing video file before upload...")
        if item["type"] == "long":
            audio_path = build_audio(lesson["narration_script"])
            item["thumb_path"] = build_thumbnail(lesson["thumbnail_headline"], item["topic"])
            item["video_path"] = build_cinematic_video(lesson, audio_path)
        else:
            rebuilt = build_9_16_short(item["slot"])
            item["video_path"] = rebuilt["video_path"]

    token_host = "oauth2." + "googleapis.com"
    creds = Credentials(
        token=None,
        refresh_token=os.getenv("YOUTUBE_REFRESH_TOKEN"),
        token_uri=f"https://{token_host}/token",
        client_id=os.getenv("YOUTUBE_CLIENT_ID"),
        client_secret=os.getenv("YOUTUBE_CLIENT_SECRET")
    )
    youtube = build("youtube", "v3", credentials=creds)

    body = {
        "snippet": {
            "title": lesson["title"],
            "description": lesson["description"],
            "tags": lesson["tags"],
            "categoryId": "27"
        },
        "status": {
            "privacyStatus": "private",
            "selfDeclaredMadeForKids": False
        }
    }

    media = MediaFileUpload(item["video_path"], chunksize=-1, resumable=True, mimetype="video/mp4")
    res = youtube.videos().insert(part="snippet,status", body=body, media_body=media).execute()
    video_id = res["id"]

    if item["type"] == "long" and item.get("thumb_path") and os.path.exists(item["thumb_path"]):
        youtube.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(item["thumb_path"], mimetype="image/jpeg")
        ).execute()
        advance_day_index(item["day_idx"], item["topic"])
    elif item["type"] == "short":
        save_next_strategy(item["idx"])

    return video_id

def process_approvals():
    q = load_queue()
    print("Current Approval Queue keys:", list(q.keys()))
    if not q:
        print("Approval queue is empty.")
        return

    updates = requests.get(tg_url("getUpdates"), params={"limit": 30}, timeout=15).json()
    processed_any = False

    for upd in updates.get("result", []):
        cb = upd.get("callback_query")
        if not cb or str(cb["from"]["id"]) != str(ADMIN_CHAT_ID).strip():
            continue

        data = cb.get("data", "")
        if ":" not in data:
            continue

        action, item_key = data.split(":", 1)
        if item_key not in q:
            continue

        requests.post(tg_url("answerCallbackQuery"), json={"callback_query_id": cb["id"]})

        if action == "reject":
            cleanup_media_files(q[item_key])
            del q[item_key]
            processed_any = True
            requests.post(tg_url("sendMessage"), json={"chat_id": ADMIN_CHAT_ID, "text": f"❌ `{item_key}` Reject कर दिया गया है और फ़ाइलें साफ कर दी गई हैं।", "parse_mode": "Markdown"})

        elif action == "approve":
            print(f"Uploading {item_key} to YouTube...")
            video_id = upload_to_youtube(q[item_key])
            cleanup_media_files(q[item_key])
            del q[item_key]
            processed_any = True
            studio_host = "studio." + "youtube.com"
            msg = (
                f"🚀 **Uploaded ({item_key}) to YouTube!**\n\n"
                f"✅ **Not for Kids:** Auto-Ticked\n"
                f"🧹 **Repo Cleanup:** Done\n"
                f"👉 **1-Click Final Check:** Studio खोलकर **AI Synthetic Content** ऑन करें और **Public** कर दें:\n"
                f"https://{studio_host}/video/{video_id}/edit"
            )
            requests.post(tg_url("sendMessage"), json={"chat_id": ADMIN_CHAT_ID, "text": msg, "parse_mode": "Markdown"})

    if processed_any:
        save_queue(q)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "long"
    if cmd in ["long", "generate"]:
        generate_long()
    elif cmd == "short_morning":
        generate_short("morning")
    elif cmd == "short_evening":
        generate_short("evening")
    elif cmd == "check_upload":
        process_approvals()
