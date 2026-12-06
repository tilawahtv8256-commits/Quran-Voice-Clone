import os
import sys
import json
from datetime import datetime, timezone

sys.path.append(os.path.dirname(__file__))
from youtube_uploader import get_authenticated_service, upload_video_file, upload_thumbnail_file

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
job_dir = os.path.join(ROOT_DIR, "data", "jobs", "job_google_ai_nasr")
video_path = os.path.join(job_dir, "video.mp4")
thumb_path = os.path.join(job_dir, "thumbnail.png")
pkg_path = os.path.join(job_dir, "youtube_package.json")

with open(pkg_path, "r", encoding="utf-8") as f:
    pkg = json.load(f)

title = "Surah An-Nasr (110) AI Neural Recitation | Pure Audio Zero Claim | Tilawah TV"
desc = (
    "Experience the divine recitation of Surah An-Nasr (سُورَةُ النَّصۡرِ), synthetically generated using pure AI Neural Voice Synthesis.\n\n"
    "🎙️ Production: 100% Original AI Recitation Engine\n"
    "✨ Sound Design: Tilawah TV 432Hz Sanctuary Studio Mastering\n\n"
    "#Quran #SurahNasr #TilawahTV #AINeuralQuran #PeacefulTilawat"
)
tags = ["surah an-nasr", "quran", "tilawah tv", "peaceful quran", "surah nasr"]

print("Authenticating YouTube Service...")
service, err = get_authenticated_service()
if not service:
    print("Auth failed:", err)
    sys.exit(1)

print(f"Uploading AI Synthesized Video ({os.path.getsize(video_path)} bytes)...")
vid_id = upload_video_file(service, video_path, title, desc, tags, publish_at=None, privacy="unlisted")
print(f"✅ Video Uploaded! ID: {vid_id}")

if os.path.exists(thumb_path):
    print("Uploading Thumbnail...")
    upload_thumbnail_file(service, vid_id, thumb_path)

print(f"Watch: https://www.youtube.com/watch?v={vid_id}")
print(f"Studio: https://studio.youtube.com/video/{vid_id}/edit")
