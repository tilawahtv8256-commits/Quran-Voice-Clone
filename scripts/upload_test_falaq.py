import os
import sys
import json
import time

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, "data", "jobs")
JOB_DIR = os.path.join(DATA_DIR, "job_test_falaq_anti_claim")
VIDEO_FILE = os.path.join(JOB_DIR, "video.mp4")
THUMB_FILE = os.path.join(JOB_DIR, "thumbnail.png")

sys.path.insert(0, os.path.join(ROOT_DIR, "scripts"))
from youtube_uploader import get_authenticated_service, upload_video_file, upload_thumbnail_file

print(f"Waiting for video render to finalize...")
while True:
    if os.path.exists(VIDEO_FILE):
        s1 = os.path.getsize(VIDEO_FILE)
        time.sleep(3)
        s2 = os.path.getsize(VIDEO_FILE)
        if s1 > 1000000 and s1 == s2:
            print(f"Video file stabilized at {s2 / (1024*1024):.2f} MB!")
            break
    time.sleep(2)

print("Authenticating with YouTube API...")
service, err = get_authenticated_service()
if err or not service:
    print(f"Auth error: {err}")
    sys.exit(1)

title = "Surah Al-Falaq | سُورَةُ الفَلَقِ | Deep Sleep & Anti-Stress Recitation | Tilawah TV"
description = """Listen to the blessed recitation of Surah Al-Falaq (The Daybreak), the 113th chapter of the Holy Quran. 
Recitation with calm atmospheric sanctuary drone and gentle nature ambience for deep peaceful sleep, stress relief, and heart tranquility.

📖 Surah: Al-Falaq (سورة الفلق)
🎙️ Recitation: Tilawah TV Sanctuary Broadcast (Acapella + Nature Bed)
🌙 Benefits: Protection from negative energy, envy (Hasad), and evil whisperings.

Timestamps:
00:00 - Bismillah
00:12 - Ayah 1
00:20 - Ayah 2
00:28 - Ayah 3
00:36 - Ayah 4
00:44 - Ayah 5

#SurahFalaq #Quran #TilawahTV #QuranRecitation #RelaxingQuran #SleepQuran #Islamic
"""

tags = ["Surah Falaq", "Surah Al-Falaq", "Quran recitation", "Quran for sleep", "Tilawah TV", "Peaceful Quran", "Heart Touching Quran", "Relaxing recitation", "Surah 113"]

print(f"Uploading {VIDEO_FILE} as UNLISTED for Copyright Checks & Visual Verification...")
vid = upload_video_file(
    service=service,
    video_path=VIDEO_FILE,
    title=title,
    description=description,
    tags=tags,
    category_id="22",
    privacy="unlisted"
)

if vid:
    print(f"\n🎉 UPLOAD SUCCESSFUL!")
    print(f"Watch URL: https://youtu.be/{vid}")
    print(f"Studio URL: https://studio.youtube.com/video/{vid}/edit")

    # Upload thumbnail if available
    if os.path.exists(THUMB_FILE) and os.path.getsize(THUMB_FILE) > 1000:
        print(f"Uploading custom 1080p thumbnail: {THUMB_FILE}")
        thumb_res = upload_thumbnail_file(service, vid, THUMB_FILE)
        print("Thumbnail upload result:", thumb_res)
