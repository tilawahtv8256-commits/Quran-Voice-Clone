import os
import sys
import json
import zipfile
import argparse

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUEUE_PATH = os.path.join(ROOT_DIR, "data", "autopilot_queue.json")

def create_youtube_zip(slot_idx=None, job_id=None):
    slot_info = None
    if slot_idx:
        if os.path.exists(QUEUE_PATH):
            with open(QUEUE_PATH, "r", encoding="utf-8") as f:
                q = json.load(f)
            for s in q.get("slots", []):
                if s["slotIndex"] == int(slot_idx):
                    slot_info = s
                    break

    if not job_id and slot_info:
        job_id = slot_info.get("jobId")
        if not job_id and slot_info.get("surahEnglish"):
            # Fallback 1: construct standard job name
            candidate = f"job_slot_{slot_idx}_{slot_info['surahEnglish'].lower().replace(' ', '_')}"
            if os.path.exists(os.path.join(ROOT_DIR, "data", "jobs", candidate)):
                job_id = candidate
            else:
                # Fallback 2: search jobs dir for matching slot prefix
                jobs_dir = os.path.join(ROOT_DIR, "data", "jobs")
                if os.path.exists(jobs_dir):
                    matches = [d for d in os.listdir(jobs_dir) if d.startswith(f"job_slot_{slot_idx}_")]
                    if matches:
                        job_id = sorted(matches, key=lambda x: os.path.getmtime(os.path.join(jobs_dir, x)), reverse=True)[0]

    if not job_id:
        print("Error: Could not identify job_id for package export.", file=sys.stderr)
        return None

    job_dir = os.path.join(ROOT_DIR, "data", "jobs", job_id)
    if not os.path.exists(job_dir):
        print(f"Error: Job dir {job_dir} not found.", file=sys.stderr)
        return None

    video_path = os.path.join(job_dir, "video.mp4")
    thumb_path = os.path.join(job_dir, "thumbnail.png")
    pkg_path = os.path.join(job_dir, "youtube_package.json")

    if not os.path.exists(video_path):
        print(f"Error: video.mp4 not found in {job_dir}.", file=sys.stderr)
        return None

    pkg_data = {}
    if os.path.exists(pkg_path):
        with open(pkg_path, "r", encoding="utf-8") as pf:
            pkg_data = json.load(pf)

    surah_en = slot_info.get("surahEnglish") if slot_info else pkg_data.get("surahEnglish", "Surah")
    surah_num = slot_info.get("surahNumber") if slot_info else pkg_data.get("surahNumber", "")
    time_slot = slot_info.get("time", "") if slot_info else ""
    reciter_name = slot_info.get("qariName", "Sheikh Mishary Rashid Alafasy") if slot_info else "Sheikh Mishary Rashid Alafasy"

    rec_title = pkg_data.get("recommendedTitle", f"Surah {surah_en} Really Beautiful Recitation | Tilawah TV")
    titles_list = pkg_data.get("titles", [rec_title])
    desc = pkg_data.get("description", "")
    tags = pkg_data.get("tagsString", "")

    # 1. Generate clean YouTube Metadata text file
    metadata_content = f"""================================================================================
TILAWAH TV - OFFICIAL YOUTUBE PRODUCTION PACKAGE
================================================================================
Surah: Surah {surah_en} ({surah_num})
Reciter: {reciter_name}
Scheduled Release Slot: {time_slot}
Channel: Tilawah TV (@TilawahTV)
Standard: Zikrullah TV Viral Formula (Anti-Content-ID Certified)
================================================================================

1. RECOMMENDED HIGH-CTR TITLE (COPY & PASTE TO YOUTUBE):
{rec_title}

2. ALTERNATIVE HIGH-CTR TITLES:
"""
    for idx, t in enumerate(titles_list, 1):
        metadata_content += f"Option {idx}: {t}\n"

    metadata_content += f"""
================================================================================
3. FULL VIDEO DESCRIPTION (WITH CHAPTERS, TIMESTAMPS & HADITH VIRTUES):
================================================================================
{desc}

================================================================================
4. TAGS (<500 CHARACTERS - PASTE DIRECTLY INTO YOUTUBE TAGS BOX):
================================================================================
{tags}
"""

    meta_txt_path = os.path.join(job_dir, "youtube_metadata.txt")
    with open(meta_txt_path, "w", encoding="utf-8") as mf:
        mf.write(metadata_content)

    # 2. Build ZIP package
    safe_surah = surah_en.replace(" ", "_").replace("'", "")
    zip_filename = f"TilawahTV_Slot_{slot_idx or 1}_{safe_surah}_YouTube_Package.zip"
    zip_path = os.path.join(job_dir, zip_filename)

    # If ZIP already exists and is newer than video, return instantly!
    if os.path.exists(zip_path) and os.path.getsize(zip_path) > 1000:
        if os.path.getmtime(zip_path) >= os.path.getmtime(video_path):
            print(zip_path)
            return zip_path

    # Fast Instant Zip Packaging using ZIP_STORED (Media is already compressed H.264/PNG)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_STORED) as zf:
        # Add Video
        zf.write(video_path, arcname=f"1_Video_1080p_Surah_{safe_surah}.mp4")
        # Add Thumbnail if exists
        if os.path.exists(thumb_path):
            zf.write(thumb_path, arcname=f"2_Master_Thumbnail_1080p_Surah_{safe_surah}.png")
        # Add Metadata text file
        zf.write(meta_txt_path, arcname=f"3_YouTube_Metadata_SEO_{safe_surah}.txt")

    print(zip_path)
    return zip_path

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--slot", type=int, default=None)
    parser.add_argument("--job-id", default=None)
    args = parser.parse_args()
    res = create_youtube_zip(slot_idx=args.slot, job_id=args.job_id)
    sys.exit(0 if res else 1)
