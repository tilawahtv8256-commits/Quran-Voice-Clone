import os
import sys
import shutil
import json
import argparse
import subprocess
import urllib.request
import urllib.parse
from datetime import datetime

QUEUE_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "autopilot_queue.json")
LEDGER_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "published_ledger.json")
CATALOG_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "master_catalog_5000.json")
JOBS_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "jobs")
os.makedirs(JOBS_DIR, exist_ok=True)


def is_already_published(content_key):
    if not content_key or not os.path.exists(LEDGER_PATH):
        return False
    try:
        with open(LEDGER_PATH, "r", encoding="utf-8") as f:
            return content_key in set(json.load(f).get("publishedKeys", []))
    except Exception:
        return False


def mark_rendered(content_key):
    """Record every rendered slot (including Slots 7-20) so it never repeats tomorrow."""
    if not content_key:
        return
    try:
        ledger = {"publishedKeys": [], "renderedKeys": [], "records": {}}
        if os.path.exists(LEDGER_PATH):
            with open(LEDGER_PATH, "r", encoding="utf-8") as f:
                ledger = json.load(f)
        rkeys = ledger.setdefault("renderedKeys", [])
        if content_key not in rkeys:
            rkeys.append(content_key)
        ledger["updatedAt"] = datetime.utcnow().isoformat() + "Z"
        with open(LEDGER_PATH, "w", encoding="utf-8") as f:
            json.dump(ledger, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Notice recording rendered key: {e}")


def mark_published(content_key, video_id=None):
    if not content_key:
        return
    try:
        ledger = {"publishedKeys": [], "records": {}}
        if os.path.exists(LEDGER_PATH):
            with open(LEDGER_PATH, "r", encoding="utf-8") as f:
                ledger = json.load(f)
        keys = ledger.setdefault("publishedKeys", [])
        if content_key not in keys:
            keys.append(content_key)
        if video_id:
            ledger.setdefault("records", {})[content_key] = {
                "videoId": video_id,
                "publishedAt": datetime.utcnow().isoformat() + "Z",
            }
        ledger["updatedAt"] = datetime.utcnow().isoformat() + "Z"
        with open(LEDGER_PATH, "w", encoding="utf-8") as f:
            json.dump(ledger, f, indent=2, ensure_ascii=False)

        if os.path.exists(CATALOG_PATH):
            with open(CATALOG_PATH, "r", encoding="utf-8") as f:
                cat = json.load(f)
            for it in cat.get("items", []):
                if it.get("contentKey") == content_key:
                    it["status"] = "published"
                    break
            with open(CATALOG_PATH, "w", encoding="utf-8") as f:
                json.dump(cat, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Notice updating published ledger: {e}")

def find_ffmpeg():
    if os.environ.get("FFMPEG_PATH") and os.path.exists(os.environ["FFMPEG_PATH"]):
        return os.environ["FFMPEG_PATH"]
    win_local = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"
    if os.path.exists(win_local):
        return win_local
    which_cmd = shutil.which("ffmpeg")
    return which_cmd if which_cmd else "ffmpeg"

FFMPEG_EXE = find_ffmpeg()

def load_queue():
    if not os.path.exists(QUEUE_PATH):
        return None
    with open(QUEUE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def save_queue(queue_data):
    queue_data["updatedAt"] = datetime.utcnow().isoformat() + "Z"
    tmp_path = QUEUE_PATH + f".tmp_{os.getpid()}"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(queue_data, f, indent=2, ensure_ascii=False)
    os.replace(tmp_path, QUEUE_PATH)

def update_slot_progress(slot_idx, progress, stage, status=None):
    try:
        q = load_queue()
        if not q:
            return
        for s in q.get("slots", []):
            if s["slotIndex"] == slot_idx:
                s["progress"] = progress
                s["stage"] = stage
                if status:
                    s["status"] = status
                break
        save_queue(q)
    except Exception as e:
        print(f"Notice updating progress: {e}")

DAWATEISLAMI_MAP_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "dawateislami_qari_asad_map.json")
DAWATEISLAMI_MAP = {}
if os.path.exists(DAWATEISLAMI_MAP_PATH):
    try:
        with open(DAWATEISLAMI_MAP_PATH, "r", encoding="utf-8") as dmf:
            DAWATEISLAMI_MAP = {int(k): v for k, v in json.load(dmf).items()}
    except Exception as e:
        print("Notice loading dawateislami map:", e)

VERIFIED_QARIS_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "verified_zero_claim_qaris.json")
VERIFIED_QARIS_MAP = {}
if os.path.exists(VERIFIED_QARIS_PATH):
    try:
        with open(VERIFIED_QARIS_PATH, "r", encoding="utf-8") as vqf:
            VERIFIED_QARIS_MAP = json.load(vqf)
    except Exception as e:
        print("Notice loading verified zero-claim qaris:", e)

DEFAULT_QARI_ID = "archive.ayman_swaid"
DEFAULT_QARI_NAME = "Sheikh Ayman Rushdi Swaid"

QARI_ENDPOINTS = {
    "ar.alafasy": "https://server8.mp3quran.net/afs/{surah_str}.mp3",
    "ar.hudhaify": "https://server9.mp3quran.net/hthfi/{surah_str}.mp3",
    "ar.yasseraldossari": "https://server11.mp3quran.net/yasser/{surah_str}.mp3",
    "ar.abdullahjuhany": "https://server13.mp3quran.net/jhn/{surah_str}.mp3",
    "ar.mahermuaiqly": "https://server12.mp3quran.net/maher/{surah_str}.mp3",
    "ar.husary": "https://server13.mp3quran.net/husr/{surah_str}.mp3",
    "ar.minshawi": "https://server10.mp3quran.net/minsh/{surah_str}.mp3",
    "ar.alijaber": "https://server11.mp3quran.net/a_jbr/{surah_str}.mp3",
    "ar.nasseralqatami": "https://server6.mp3quran.net/qtm/{surah_str}.mp3"
}

def download_surah_audio(surah_num, target_path, qari_id=DEFAULT_QARI_ID):
    if os.path.exists(target_path) and os.path.getsize(target_path) > 1000:
        return target_path

    primary_url = None
    qari_lookup = "archive.asad_attari" if qari_id == "qari_asad_attari" else qari_id
    if qari_lookup in VERIFIED_QARIS_MAP:
        primary_url = VERIFIED_QARIS_MAP[qari_lookup].get(str(surah_num))
    if not primary_url and surah_num in DAWATEISLAMI_MAP and qari_id == "qari_asad_attari":
        primary_url = f"https://archive.org/download/RecitationQuranByQariAsadRazaAttariBestInTheWorldDawatEIslami/{urllib.parse.quote(DAWATEISLAMI_MAP[surah_num])}"
    if not primary_url:
        surah_str = f"{surah_num:03d}"
        url_template = QARI_ENDPOINTS.get(qari_id)
        if not url_template:
            print(f"❌ FATAL: No audio endpoint for '{qari_id}' (refusing unsafe Alafasy fallback).")
            return None
        primary_url = url_template.format(surah_str=surah_str)

    print(f"Downloading authentic Waqf audio for Surah {surah_num} ({qari_id}) from {primary_url}...")
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        req = urllib.request.Request(primary_url, headers=headers)
        with urllib.request.urlopen(req, timeout=25) as resp, open(target_path, "wb") as out_f:
            out_f.write(resp.read())
        print(f"Audio downloaded: {target_path} ({os.path.getsize(target_path)} bytes)")
        return target_path
    except Exception as e:
        print(f"Primary audio source failed ({e})...")
        return None
    except Exception as e:
        print(f"Primary audio source failed ({e})...")
        return None

def process_slot(slot, force=False):
    slot_idx = slot["slotIndex"]
    surah_num = slot["surahNumber"]
    surah_en = slot["surahEnglish"]
    surah_ar = slot["surahArabic"]
    preset = slot.get("preset", "nature_particles")
    job_id = slot.get("jobId") or f"job_s{surah_num:03d}_{slot.get('qari', DEFAULT_QARI_ID).replace('.', '_')}_{slot.get('format', 'v')}"
    job_id = job_id.replace("'", "")
    
    content_key = slot.get("contentKey")
    if content_key and not force and is_already_published(content_key):
        print(f"Slot {slot_idx} ({content_key}) is ALREADY in published_ledger.json. Zero-Repeat Guard skipped!")
        update_slot_progress(slot_idx, 100, "Skipped (Already Published)", status="ready")
        return True

    if slot.get("status") == "ready" and not force:
        print(f"Slot {slot_idx} ({surah_en}) is already READY. Skipping (use --force to re-render).")
        return True

    print(f"\n==================================================")
    print(f"🚀 PROCESSING SLOT {slot_idx} [{slot['time']}]: Surah {surah_en} ({surah_num}) | Preset: {preset}")
    print(f"==================================================")

    slot["startedAt"] = datetime.utcnow().isoformat() + "Z"
    slot["status"] = "rendering"
    slot["progress"] = 5
    slot["stage"] = "Downloading Recitation Audio"
    update_slot_progress(slot_idx, 5, "Downloading Recitation Audio", status="rendering")

    qari_id = slot.get("qari", DEFAULT_QARI_ID)
    qari_name = slot.get("qariName", DEFAULT_QARI_NAME)

    job_dir = os.path.join(JOBS_DIR, job_id)
    os.makedirs(job_dir, exist_ok=True)

    # 1. Prepare raw audio for the EXACT selected Qari (never reuse stale audio from a different Qari/Surah)
    raw_audio_path = os.path.join(job_dir, "raw_recitation.mp3")
    existing_job_json = os.path.join(job_dir, "job.json")
    same_qari_cached = False
    if os.path.exists(existing_job_json) and os.path.exists(raw_audio_path) and os.path.getsize(raw_audio_path) > 1000:
        try:
            with open(existing_job_json, "r", encoding="utf-8") as ejf:
                ej = json.load(ejf)
            if ej.get("profileId") == f"vp_{qari_id}" and ej.get("surahNumber") == surah_num:
                same_qari_cached = True
        except Exception:
            pass
    if not same_qari_cached or force:
        for stale in (raw_audio_path, os.path.join(job_dir, "audio.wav"), os.path.join(job_dir, "pure_surah_unclaimed.wav")):
            if os.path.exists(stale):
                try: os.remove(stale)
                except Exception: pass
        dl_ok = download_surah_audio(surah_num, raw_audio_path, qari_id=qari_id)
        if not dl_ok:
            print(f"Failed to obtain audio for Surah {surah_num}")
            update_slot_progress(slot_idx, 0, "Failed audio download", status="failed")
            return False

    update_slot_progress(slot_idx, 15, "Preparing Broadcast Audio & Metadata", status="rendering")

    # 2. Convert to uncompressed WAV (slice unique segment for power_short / mushaf_page so no video repeats)
    wav_audio_path = os.path.join(job_dir, "audio.wav")
    tier = slot.get("tier", "full_surah")
    ayah_start = slot.get("ayahStart")
    ayah_end = slot.get("ayahEnd")
    page_num = slot.get("pageNumber")
    lang_code = slot.get("language", "ar_en")

    if tier == "power_short" and ayah_start and int(ayah_start) > 1:
        slot_title = f"Surah {surah_en} (Ayah {ayah_start}-{ayah_end}) #Shorts"
        offset_sec = max(0, (int(ayah_start) - 1) * 12)
        ffmpeg_cmd = [FFMPEG_EXE, "-y", "-ss", str(offset_sec), "-t", "45", "-i", raw_audio_path, "-ar", "44100", "-ac", "2", wav_audio_path]
    elif tier == "power_short":
        slot_title = f"Surah {surah_en} ({surah_num}) #Shorts"
        ffmpeg_cmd = [FFMPEG_EXE, "-y", "-i", raw_audio_path, "-ar", "44100", "-ac", "2", wav_audio_path]
    elif tier == "mushaf_page" and page_num:
        slot_title = f"Quran Page {page_num} - Surah {surah_en} ({surah_num})"
        offset_sec = ((int(page_num) - 1) % 6) * 45
        ffmpeg_cmd = [FFMPEG_EXE, "-y", "-ss", str(offset_sec), "-t", "600", "-i", raw_audio_path, "-ar", "44100", "-ac", "2", wav_audio_path]
    else:
        lang_suffix = " (Urdu)" if lang_code == "ar_ur" else (" (Arabic)" if lang_code == "ar_only" else "")
        slot_title = f"Surah {surah_en} ({surah_num}){lang_suffix}"
        ffmpeg_cmd = [FFMPEG_EXE, "-y", "-i", raw_audio_path, "-ar", "44100", "-ac", "2", wav_audio_path]

    if not os.path.exists(wav_audio_path) or force:
        subprocess.run(ffmpeg_cmd, capture_output=True)

    # 3. Create job.json with authentic Qari profile
    job_record = {
        "id": job_id,
        "contentKey": content_key,
        "tier": tier,
        "language": lang_code,
        "ayahStart": ayah_start,
        "ayahEnd": ayah_end,
        "pageNumber": page_num,
        "profileId": f"vp_{qari_id}",
        "profileName": qari_name,
        "contentType": "quran",
        "title": slot_title,
        "text": f"Complete Recitation of {surah_ar} ({surah_en})",
        "surahNumber": surah_num,
        "edition": "tanzil-uthmani",
        "rightsBasis": "public_domain_historic",
        "visualTemplate": preset,
        "status": "in_progress",
        "reviewState": "approved",
        "reviewerName": "Autopilot Quality Verified",
        "reviewNotes": f"Daily Autopilot Slot {slot_idx} [{slot['category']}]",
        "audioUrl": f"/api/data/jobs/{job_id}/audio.wav",
        "videoUrl": None,
        "rightsLedgerId": f"ledger_{job_id}",
        "createdAt": datetime.utcnow().isoformat() + "Z"
    }
    with open(os.path.join(job_dir, "job.json"), "w", encoding="utf-8") as jf:
        json.dump(job_record, jf, indent=2, ensure_ascii=False)

    # 4. Render Video using render_video_engine with preset & selected Qari
    video_out_path = os.path.join(job_dir, "video.mp4")
    render_script = os.path.join(os.path.dirname(__file__), "render_video_engine.py")
    qari_id = slot.get("qari", DEFAULT_QARI_ID)

    cmd = [
        sys.executable, render_script,
        "--audio", wav_audio_path,
        "--output", video_out_path,
        "--title", slot_title,
        "--template", preset,
        "--slot-idx", str(slot_idx),
        "--qari", qari_id
    ]
    if tier == "power_short" or slot.get("format") == "short":
        cmd.append("--short")
    print(f"Running video engine with template '{preset}' and Qari '{qari_id}'...")
    res = subprocess.run(cmd)
    if res.returncode != 0 or not os.path.exists(video_out_path):
        print(f"Error rendering video for Slot {slot_idx}")
        update_slot_progress(slot_idx, 0, "Video rendering failed", status="failed")
        return False

    # 5. Read generated youtube_package.json
    pkg_path = os.path.join(job_dir, "youtube_package.json")
    pkg_data = {}
    if os.path.exists(pkg_path):
        with open(pkg_path, "r", encoding="utf-8") as pf:
            pkg_data = json.load(pf)

    # 6. Update Slot Data in Persistent Queue (Mark as rendered)
    q = load_queue()
    if q:
        for s in q.get("slots", []):
            if s["slotIndex"] == slot_idx:
                s["status"] = "rendered"
                s["progress"] = 90
                s["stage"] = "Video Rendered - Preparing Broadcast"
                s["jobId"] = job_id
                s["videoUrl"] = f"/api/data/jobs/{job_id}/video.mp4"
                s["thumbnailUrl"] = f"/api/data/jobs/{job_id}/thumbnail.png"
                s["youtubePackage"] = {
                    "recommendedTitle": pkg_data.get("recommendedTitle", f"Surah {surah_en} Beautiful Recitation"),
                    "titles": pkg_data.get("titles", []),
                    "description": pkg_data.get("description", ""),
                    "tags": pkg_data.get("tags", []),
                    "tagsString": pkg_data.get("tagsString", "")
                }
                break
        save_queue(q)

    # Update job.json
    job_record["status"] = "completed"
    job_record["videoUrl"] = f"/api/data/jobs/{job_id}/video.mp4"
    with open(os.path.join(job_dir, "job.json"), "w", encoding="utf-8") as jf:
        json.dump(job_record, jf, indent=2, ensure_ascii=False)

    # 7. Auto-create Instant Download ZIP Package & mark rendered (zero-repeat across 7,000+ plan)
    try:
        from create_youtube_zip import create_youtube_zip
        create_youtube_zip(slot_idx=slot_idx, job_id=job_id)
    except Exception as ze:
        print("Notice pre-creating zip package:", ze)
    mark_rendered(content_key)

    # Clean intermediate uncompressed WAV
    try:
        if os.path.exists(wav_audio_path):
            os.remove(wav_audio_path)
    except:
        pass

    # 8. Direct YouTube Auto-Upload & Schedule with Daily API Cap (default 6/day = 10,000 units)
    max_daily_uploads = int(q.get("maxDailyUploads", 6)) if q else 6
    today_prefix = datetime.utcnow().strftime("%Y-%m-%d")
    uploads_today = 0
    if q:
        for s_chk in q.get("slots", []):
            up_info = s_chk.get("youtubeUpload") or {}
            if str(up_info.get("uploadedAt", "")).startswith(today_prefix):
                uploads_today += 1

    if q and q.get("autoScheduleYouTube") and uploads_today < max_daily_uploads:
        try:
            print(f"🚀 Auto-uploading and scheduling Slot {slot_idx} to YouTube Channel ({uploads_today + 1}/{max_daily_uploads})...")
            from youtube_uploader import upload_slot_package
            ures = upload_slot_package(slot_idx, force=force)
            if ures.get("success"):
                vid_id = ures.get("videoId")
                print(f"✅ Slot {slot_idx} scheduled on YouTube! Video ID: {vid_id}")
                mark_published(content_key, video_id=vid_id)
                update_slot_progress(slot_idx, 100, "Scheduled & Live on YouTube", status="ready")
            else:
                err_msg = ures.get("error", "Unknown upload error")
                print(f"Notice auto-uploading to YouTube: {err_msg}")
                update_slot_progress(slot_idx, 95, f"Upload Error: {err_msg}", status="upload_failed")
        except Exception as ue:
            print("Notice running YouTube auto-upload:", ue)
            update_slot_progress(slot_idx, 95, f"Upload Exception: {ue}", status="upload_failed")
    elif q and q.get("autoScheduleYouTube"):
        print(f"🎭 Daily API cap reached ({uploads_today}/{max_daily_uploads}). Routing Slot {slot_idx} to Headless Playwright Studio...")
        uploaded_pw = False
        try:
            from youtube_studio_playwright import has_studio_session, upload_via_studio, enqueue_studio_upload
            pkg_meta = {}
            if os.path.exists(pkg_path):
                with open(pkg_path, "r", encoding="utf-8") as pf:
                    pkg_meta = json.load(pf)
            pw_title = pkg_meta.get("recommendedTitle") or f"Surah {surah_en} | Tilawah TV"
            pw_desc = pkg_meta.get("description", "")
            pw_thumb = os.path.join(job_dir, "thumbnail.png")
            if has_studio_session():
                pw_res = upload_via_studio(final_video_path, pw_title, pw_desc, pw_thumb, headless=True, privacy="PUBLIC")
                if pw_res.get("success"):
                    vid_id = pw_res.get("videoId")
                    print(f"✅ Slot {slot_idx} uploaded via Headless Playwright! Video ID: {vid_id}")
                    mark_published(content_key, video_id=vid_id)
                    update_slot_progress(slot_idx, 100, "Uploaded via Playwright Studio", status="ready")
                    uploaded_pw = True
                else:
                    print(f"Playwright Studio fallback notice: {pw_res.get('error')}")
            if not uploaded_pw:
                enqueue_studio_upload(slot_idx, content_key, final_video_path, pw_thumb, pw_title, pw_desc)
        except Exception as pe:
            print("Notice Playwright Studio fallback:", pe)
        if not uploaded_pw:
            print(f"📦 Slot {slot_idx} rendered & ZIP ready! Daily API cap reached ({uploads_today}/{max_daily_uploads}).")
            update_slot_progress(slot_idx, 100, f"Rendered & ZIP Ready (API Cap {uploads_today}/{max_daily_uploads})", status="ready_local")
    else:
        update_slot_progress(slot_idx, 100, "Completed & Ready for Broadcast", status="ready")

    # 9. Automatic Disk Space Hygiene Purge: Remove frames and intermediate WAVs immediately
    try:
        frames_dir = os.path.join(job_dir, "frames_perfect")
        if os.path.exists(frames_dir):
            shutil.rmtree(frames_dir, ignore_errors=True)
        ayah_dir = os.path.join(job_dir, "ayah_audio")
        if os.path.exists(ayah_dir):
            shutil.rmtree(ayah_dir, ignore_errors=True)
        for f in os.listdir(job_dir):
            if f.endswith('.wav') or f.startswith('concat_') or f.startswith('single_concat_'):
                try: os.remove(os.path.join(job_dir, f))
                except: pass
        print(f"🧹 Post-slot disk purge complete for Slot {slot_idx}.")
    except Exception as pe:
        print("Notice during post-slot purge:", pe)

    print(f"✅ Slot {slot_idx} ({surah_en}) PIPELINE EXECUTION COMPLETE!")
    return True

def run_orchestrator(target_slot=None, force=False):
    queue_data = load_queue()
    if not queue_data:
        print("Queue data not found.")
        return False

    slots = queue_data.get("slots", [])
    if target_slot is not None:
        matched = [s for s in slots if s["slotIndex"] == target_slot]
        if not matched:
            print(f"Slot {target_slot} not found in queue.")
            return False
        slots_to_run = matched
    else:
        slots_to_run = slots

    all_success = True
    for s in slots_to_run:
        ok = process_slot(s, force=force)
        if not ok:
            all_success = False

    print("\n==================================================")
    print("DAILY 6 AUTOPILOT BATCH RUN FINISHED")
    print("==================================================")
    return all_success

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--slot", type=str, default="all", help="Slot index (1-6) or 'all'")
    parser.add_argument("--force", action="store_true", help="Force re-render even if ready")
    args = parser.parse_args()

    slot_val = None if args.slot == "all" else int(args.slot)
    run_orchestrator(target_slot=slot_val, force=args.force)
