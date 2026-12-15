import os
import sys
import json
import requests
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from curriculum_manager import get_today_topic, advance_day_index, generate_lesson_content
from cinematic_studio import build_audio, build_thumbnail, build_cinematic_video

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ADMIN_CHAT_ID = os.getenv("TELEGRAM_ADMIN_CHAT_ID")
PENDING_FILE = "pending_upload.json"

def tg_url(method):
    host = "api." + "telegram.org"
    return f"https://{host}/bot{BOT_TOKEN}/{method}"

def prepare_and_request_approval():
    day_idx, topic = get_today_topic()
    print(f"Generating lesson for {topic}...")
    lesson = generate_lesson_content(topic)

    audio_path = build_audio(lesson["narration_script"])
    thumb_path = build_thumbnail(lesson["thumbnail_headline"], topic)
    video_path = build_cinematic_video(lesson, audio_path)

    # पेंडिंग मेटाडेटा सेव करें
    pending_data = {
        "day_idx": day_idx,
        "topic": topic,
        "lesson": lesson,
        "video_path": video_path,
        "thumb_path": thumb_path
    }
    with open(PENDING_FILE, "w") as f:
        json.dump(pending_data, f)

    # टेलीग्राम पर थंबनेल + वीडियो + Approve/Reject बटन भेजें
    caption = (
        f"🎬 **Daily XAUUSD Tutorial Ready for Approval!**\n\n"
        f"📌 **Topic:** {topic}\n"
        f"📝 **Title:** {lesson['title']}\n"
        f"🎙️ **Voice:** Madhur (Hindi/Hinglish)\n\n"
        f"YouTube पर अपलोड करने के लिए नीचे **Approve** दबाएं:"
    )
    keyboard = {
        "inline_keyboard": [[
            {"text": "✅ Approve & Upload", "callback_data": "yt_approve"},
            {"text": "❌ Reject", "callback_data": "yt_reject"}
        ]]
    }

    with open(video_path, "rb") as vf:
        res = requests.post(
            tg_url("sendVideo"),
            data={
                "chat_id": ADMIN_CHAT_ID,
                "caption": caption,
                "parse_mode": "Markdown",
                "reply_markup": json.dumps(keyboard)
            },
            files={"video": vf},
            timeout=60
        )
        res.raise_for_status()
    print("Video sent to Telegram for approval!")

def check_approval_and_upload():
    if not os.path.exists(PENDING_FILE):
        print("No pending video waiting for approval.")
        return

    # टेलीग्राम से लेटेस्ट बटन क्लिक (Callback Query) चेक करें
    updates = requests.get(tg_url("getUpdates"), params={"limit": 15}, timeout=15).json()
    decision = None
    callback_id = None

    for upd in reversed(updates.get("result", [])):
        cb = upd.get("callback_query")
        if cb and str(cb["from"]["id"]) == str(ADMIN_CHAT_ID):
            if cb.get("data") in ["yt_approve", "yt_reject"]:
                decision = cb["data"]
                callback_id = cb["id"]
                break

    if not decision:
        print("Still waiting for user approval click on Telegram...")
        return

    # टेलीग्राम बटन का लोडिंग बंद करें
    requests.post(tg_url("answerCallbackQuery"), json={"callback_query_id": callback_id})

    if decision == "yt_reject":
        os.remove(PENDING_FILE)
        requests.post(tg_url("sendMessage"), json={"chat_id": ADMIN_CHAT_ID, "text": "❌ वीडियो Reject कर दिया गया है।"})
        return

    # Approve मिलने पर YouTube पर अपलोड करें
    with open(PENDING_FILE, "r") as f:
        pending = json.load(f)

    lesson = pending["lesson"]
    creds = Credentials(
        token=None,
        refresh_token=os.getenv("YOUTUBE_REFRESH_TOKEN"),
        token_uri="https://oauth2." + "https://googleapis.com",
        client_id=os.getenv("YOUTUBE_CLIENT_ID"),
        client_secret=os.getenv("YOUTUBE_CLIENT_SECRET")
    )

    youtube = build("youtube", "v3", credentials=creds)
    body = {
        "snippet": {
            "title": lesson["title"],
            "description": lesson["description"],
            "tags": lesson["tags"],
            "categoryId": "27"  # Education Category
        },
        "status": {
            "privacyStatus": "private",  # Unverified API प्रोजेक्ट के लिए सुरक्षित डिफ़ॉल्ट
            "selfDeclaredMadeForKids": False  # Not for Kids ऑटो-टिक
        }
    }

    media = MediaFileUpload(pending["video_path"], chunksize=-1, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = request.execute()
    video_id = response["id"]

    # कस्टम थंबनेल अपलोड करें
    youtube.thumbnails().set(
        videoId=video_id,
        media_body=MediaFileUpload(pending["thumb_path"], mimetype="image/jpeg")
    ).execute()

    advance_day_index(pending["day_idx"])
    os.remove(PENDING_FILE)

    studio_host = "studio." + "youtube.com"
    msg = (
        f"🚀 **Video Successfully Uploaded to YouTube!**\n\n"
        f"✅ **Not for Kids:** Auto-Checked\n"
        f"🖼️ **Thumbnail, Title, Tags:** Applied\n\n"
        f"👉 **अंतिम 1-क्लिक स्टेप:** नीचे दिए लिंक से Studio खोलें, **Altered/Synthetic Content (AI)** लेबल ऑन करें और वीडियो को **Public** कर दें:\n"
        f"https://{studio_host}/video/{video_id}/edit"
    )
    requests.post(tg_url("sendMessage"), json={"chat_id": ADMIN_CHAT_ID, "text": msg, "parse_mode": "Markdown"})
    print(f"Uploaded Video ID: {video_id}")

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "generate"
    if mode == "generate":
        prepare_and_request_approval()
    elif mode == "check_upload":
        check_approval_and_upload()
