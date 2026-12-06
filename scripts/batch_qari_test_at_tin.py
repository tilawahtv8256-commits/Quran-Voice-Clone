import os
import sys
import json

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, "data", "jobs")
sys.path.insert(0, os.path.join(ROOT_DIR, "scripts"))

from render_video_engine import render_video_engine, QARI_REGISTRY
from youtube_uploader import get_authenticated_service, upload_video_file, upload_thumbnail_file

TEST_QARIS = [
    "ar.yasseraldossari",
    "ar.nasseralqatami",
    "ar.hanirifai",
    "ar.minshawi",
]

service, err = get_authenticated_service()
if err or not service:
    print(f"YouTube Auth error: {err}")
    sys.exit(1)

results = []

for qari_key in TEST_QARIS:
    q_info = QARI_REGISTRY.get(qari_key, {"name": qari_key, "short": qari_key})
    q_name = q_info["name"]
    q_slug = qari_key.replace(".", "_")
    job_dir = os.path.join(DATA_DIR, f"job_test_at_tin_{q_slug}")
    os.makedirs(job_dir, exist_ok=True)

    output_video = os.path.join(job_dir, "video.mp4")
    if os.path.exists(output_video):
        try:
            os.remove(output_video)
        except Exception:
            pass

    dummy_audio = os.path.join(job_dir, "audio.wav")
    if not os.path.exists(dummy_audio):
        with open(dummy_audio, "wb") as f:
            f.write(b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00D\xac\x00\x00\x88X\x01\x00\x02\x00\x10\x00data\x00\x00\x00\x00")

    print("\n" + "=" * 70)
    print(f"🎙️ RENDERING SURAH AT-TIN (95) — {q_name} ({qari_key})")
    print("=" * 70)

    ok = render_video_engine(
        audio_path=dummy_audio,
        output_path=output_video,
        title="Surah At-Tin (95)",
        text="Recitation of Surah At-Tin",
        template="nature_particles",
        slot_idx=None,
        qari=qari_key,
        short_video=True,
    )

    if not ok or not os.path.exists(output_video):
        print(f"❌ Render failed for {qari_key}")
        results.append({"qari": qari_key, "name": q_name, "status": "render_failed"})
        continue

    audit_path = os.path.join(job_dir, "video_sync_audit.json")
    sync_score = None
    if os.path.exists(audit_path):
        with open(audit_path, "r", encoding="utf-8") as af:
            sync_score = json.load(af).get("syncScore")

    title = f"Surah At-Tin | سُورَةُ التِّينِ | {q_name} | Tilawah TV"
    description = (
        f"Surah At-Tin (95) — {q_name} ({qari_key}) Voice & Content ID Test.\n"
        f"Tilawah TV Acoustic Sanctuary Mastering.\n\n"
        f"#SurahAtTin #Quran #{q_slug} #TilawahTV"
    )
    tags = ["Surah At-Tin", q_name, "Quran recitation", "Tilawah TV", "Surah 95"]

    vid = upload_video_file(
        service=service,
        video_path=output_video,
        title=title,
        description=description,
        tags=tags,
        category_id="22",
        privacy="unlisted",
    )

    thumb_path = os.path.join(job_dir, "thumbnail.png")
    if vid and os.path.exists(thumb_path) and os.path.getsize(thumb_path) > 1000:
        upload_thumbnail_file(service, vid, thumb_path)

    results.append({
        "qari": qari_key,
        "name": q_name,
        "status": "uploaded" if vid else "upload_failed",
        "syncScore": sync_score,
        "videoPath": output_video,
        "videoId": vid,
        "watchUrl": f"https://youtu.be/{vid}" if vid else None,
        "studioUrl": f"https://studio.youtube.com/video/{vid}/edit" if vid else None,
    })

summary_path = os.path.join(DATA_DIR, "batch_qari_test_at_tin_summary.json")
with open(summary_path, "w", encoding="utf-8") as sf:
    json.dump(results, sf, indent=2)

print("\n" + "=" * 70)
print("📊 BATCH QARI TEST SUMMARY:")
for r in results:
    print(f"- {r['name']} ({r['qari']}): {r['status']} | sync={r.get('syncScore')} | {r.get('watchUrl')} | Studio: {r.get('studioUrl')}")
print("Saved summary:", summary_path)
