import os
import sys
import json
import subprocess
import re

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(ROOT_DIR, "scripts"))
from youtube_uploader import get_authenticated_service

ffprobe_path = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffprobe.exe"
job_dir = os.path.join(ROOT_DIR, "data", "jobs", "job_slot_1_yaseen")
audio_dir = os.path.join(job_dir, "ayah_audio")

def probe_dur(fpath):
    try:
        res = subprocess.run([
            ffprobe_path, "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", fpath
        ], capture_output=True, text=True)
        return float(res.stdout.strip())
    except:
        return 5.0

# 1. Calculate clean, accurate timestamps
b_files = [f for f in os.listdir(audio_dir) if f.startswith("0_") and f.endswith(".mp3")]
current_time_sec = probe_dur(os.path.join(audio_dir, b_files[0])) if b_files else 3.8

ayah_map = {}
for fn in os.listdir(audio_dir):
    if fn.startswith("0_") or not fn.endswith(".mp3"):
        continue
    parts = fn.split("_")
    if parts[0].isdigit():
        num = int(parts[0])
        if num not in ayah_map or ("ar." in fn or len(fn) > len(ayah_map[num])):
            ayah_map[num] = fn

sorted_nums = sorted(ayah_map.keys())
print(f"Total Ayahs found: {len(sorted_nums)}")

timings = []
for num in sorted_nums:
    fp = os.path.join(audio_dir, ayah_map[num])
    dur = probe_dur(fp)
    timings.append((num, current_time_sec, dur))
    current_time_sec += dur

timestamps_lines = ["0:00 Bismillah Ar-Rahman Ar-Rahim (بِسْمِ ٱللَّهِ ٱلرَّحْمَـٰنِ ٱلرَّحِيمِ)"]

# Milestone themes for Surah Yaseen
YASEEN_THEMES = {
    1: "The Heart of the Quran (Yā Sīn)",
    10: "Warning to the Heedless & Deniers",
    20: "The Believer of the City & His Reward",
    33: "Signs of Divine Life in Dead Earth",
    45: "When Warned of the Hereafter",
    51: "The Trumpet Blown & The Gathering",
    65: "'Today We Seal Their Mouths'",
    71: "The Blessings of Livestock & Gratitude",
    77: "'Kun Fa-Yakoon' - Origin & Return",
    83: "Glory to the Sovereign Creator"
}

# Match the closest ayahs to these key milestones
last_added = 0
for i, (num, start_sec, dur) in enumerate(timings):
    is_first = (i == 0)
    is_last = (i == len(timings) - 1)
    
    if num in YASEEN_THEMES or is_first or is_last:
        m = int(start_sec // 60)
        s = int(start_sec % 60)
        theme = YASEEN_THEMES.get(num, f"Surah Yaseen (Ayah {num})")
        timestamps_lines.append(f"{m}:{s:02d} Ayah {num} - {theme}")
        last_added = start_sec

clean_timestamps_block = "\n".join(timestamps_lines)
print("\n--- CLEAN CHAPTERS ---")
print(clean_timestamps_block)

# 2. Build the updated Description
clean_description = f"""Experience the deeply peaceful, emotional, and heart-touching recitation of Surah Yaseen (سُورَةُ يسٓ), recited by world-renowned Sheikh Maher Al-Muaiqly. Produced in ultra-crisp 4K UHD with synchronised Arabic calligraphy and authentic Sahih International English translation.

📖 ABOUT SURAH YASEEN (سُورَةُ يسٓ):
► Chapter: 36
► Core Message: The Heart of the Quran, Resurrection, and Divine Sovereignty
► Virtues & Hadith: The Prophet ﷺ said: Everything has a heart, and the heart of the Quran is Yasin (Tirmidhi 2887). Known for granting forgiveness and ease in times of difficulty.

Listening to the Holy Quran with sincerity induces deep peace, dissolves anxiety and stress, cures negative thoughts, and brings divine tranquility (Sakinah) to your heart and home.

TIMESTAMPS / CHAPTERS:
{clean_timestamps_block}

🎙️ RECITATION & PRODUCTION CREDITS:
► Reciter: Sheikh Maher Al-Muaiqly
► Sound Design: Tilawah TV Sanctuary Studio Mastering (Binaural Reverb & 432Hz Harmonic Resonance)
► Video Visuals: Cinematic Nature 4K UHD
► Translation: Sahih International (Clear Sentence-Case)

🌿 SUPPORT TILAWAH TV & SHARE THE LIGHT:
If this recitation brought peace to your heart, please Like, Share, and Subscribe to help the message of the Holy Quran reach thousands of seekers across the globe.
► Subscribe to Tilawah TV: https://www.youtube.com/@TilawahTV

#Quran #SurahYaseen #TilawahTV #MaherAlMuaiqly #HeartTouchingQuran #PeacefulQuran #QuranRecitation #Islam
"""

# Update local youtube_package.json
pkg_file = os.path.join(job_dir, "youtube_package.json")
if os.path.exists(pkg_file):
    with open(pkg_file, "r", encoding="utf-8") as f:
        pkg = json.load(f)
    pkg["description"] = clean_description
    with open(pkg_file, "w", encoding="utf-8") as f:
        json.dump(pkg, f, indent=2, ensure_ascii=False)
    print("\nUpdated local youtube_package.json")

# 3. Update the live video on YouTube!
VIDEO_ID = "JxsGYKHEWAY"
print(f"\nUpdating live video {VIDEO_ID} on YouTube...")
service, err = get_authenticated_service()
if err:
    print(f"Error authenticating service: {err}")
else:
    # First get existing snippet to preserve categoryId and title
    resp = service.videos().list(part="snippet", id=VIDEO_ID).execute()
    items = resp.get("items", [])
    if not items:
        print("Video not found on YouTube.")
    else:
        snippet = items[0]["snippet"]
        snippet["description"] = clean_description
        
        update_resp = service.videos().update(
            part="snippet",
            body={
                "id": VIDEO_ID,
                "snippet": snippet
            }
        ).execute()
        
        print("✅ SUCCESS! Video on YouTube updated successfully!")
        print("New description length:", len(update_resp["snippet"]["description"]))
        print("Updated Video URL: https://www.youtube.com/watch?v=" + VIDEO_ID)
