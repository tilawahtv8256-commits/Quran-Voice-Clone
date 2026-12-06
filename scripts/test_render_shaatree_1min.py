import os
import sys
import time

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, "data", "jobs")
JOB_DIR = os.path.join(DATA_DIR, "job_test_shaatree_at_tin")
os.makedirs(JOB_DIR, exist_ok=True)

OUTPUT_VIDEO = os.path.join(JOB_DIR, "video.mp4")
if os.path.exists(OUTPUT_VIDEO):
    try:
        os.remove(OUTPUT_VIDEO)
    except Exception:
        pass

DUMMY_AUDIO = os.path.join(JOB_DIR, "audio.wav")
if not os.path.exists(DUMMY_AUDIO):
    with open(DUMMY_AUDIO, "wb") as f:
        f.write(b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00D\xac\x00\x00\x88X\x01\x00\x02\x00\x10\x00data\x00\x00\x00\x00")

print("=" * 70)
print("🚀 SURAH AT-TIN (95) — ABU BAKR ASH-SHAATREE (~1 MIN) CLAIM TEST")
print("=" * 70)

sys.path.insert(0, os.path.join(ROOT_DIR, "scripts"))
from render_video_engine import render_video_engine

success = render_video_engine(
    audio_path=DUMMY_AUDIO,
    output_path=OUTPUT_VIDEO,
    title="Surah At-Tin (95)",
    text="Recitation of Surah At-Tin",
    template="nature_particles",
    slot_idx=None,
    qari="ar.shaatree",
    short_video=True
)

print(f"\nRender Result: Success={success}")
if not success or not os.path.exists(OUTPUT_VIDEO):
    print("❌ Render failed. Aborting upload.")
    sys.exit(1)

video_size_mb = os.path.getsize(OUTPUT_VIDEO) / (1024 * 1024)
print(f"✅ Generated Video Size: {video_size_mb:.2f} MB")

from youtube_uploader import get_authenticated_service, upload_video_file, upload_thumbnail_file

service, err = get_authenticated_service()
if err or not service:
    print(f"Auth error: {err}")
    sys.exit(1)

title = "Surah At-Tin | سُورَةُ التِّينِ | Abu Bakr Ash-Shaatree | Peaceful Quran Recitation | Tilawah TV"
description = """Listen to the blessed recitation of Surah At-Tin (The Fig), the 95th chapter of the Holy Quran.
Recitation in the style of Sheikh Abu Bakr Ash-Shaatree with calm atmospheric sanctuary ambience.

📖 Surah: At-Tin (سورة التين)
🎙️ Qari: Abu Bakr Ash-Shaatree (Acoustic Sanctuary Master)

#SurahTin #SurahAtTin #Quran #AbuBakrAlShatri #TilawahTV #QuranRecitation #PeacefulQuran
"""
tags = ["Surah At-Tin", "Surah Tin", "Abu Bakr Al Shatri", "Ash-Shaatree", "Quran recitation", "Tilawah TV", "Surah 95"]

print(f"\nUploading {OUTPUT_VIDEO} to YouTube as UNLISTED for Content ID Verification...")
vid = upload_video_file(
    service=service,
    video_path=OUTPUT_VIDEO,
    title=title,
    description=description,
    tags=tags,
    category_id="22",
    privacy="unlisted"
)

if vid:
    print(f"\n🎉 UPLOAD SUCCESSFUL! Video ID: {vid}")
    print(f"Watch URL: https://youtu.be/{vid}")
    print(f"Studio URL: https://studio.youtube.com/video/{vid}/edit")

    thumb_path = os.path.join(JOB_DIR, "thumbnail.png")
    if os.path.exists(thumb_path) and os.path.getsize(thumb_path) > 1000:
        upload_thumbnail_file(service, vid, thumb_path)

    print("\nWaiting for YouTube Content ID and HD processing checks (35 seconds)...")
    time.sleep(35)

    for attempt in range(5):
        resp = service.videos().list(part="status,processingDetails,contentDetails", id=vid).execute()
        items = resp.get("items", [])
        if items:
            item = items[0]
            st = item.get("status", {})
            cd = item.get("contentDetails", {})
            pd = item.get("processingDetails", {})

            up_st = st.get("uploadStatus")
            proc_st = pd.get("processingStatus")
            definition = cd.get("definition")
            licensed = cd.get("licensedContent")

            print(f"[{attempt+1}/5] YouTube Status: uploadStatus={up_st} | processingStatus={proc_st} | definition={definition} | licensedContent={licensed}")
            if proc_st == "succeeded":
                print("\n🏆 YouTube Processing Finalized!")
                print(f"Content ID Claim Free: {not licensed} (licensedContent={licensed})")
                break
        time.sleep(15)
