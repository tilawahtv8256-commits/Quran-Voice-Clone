import os
import subprocess

ffprobe = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffprobe.exe"
audio_dir = "data/jobs/job_slot_1_yaseen/ayah_audio"

def get_dur(f):
    try:
        res = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", f], capture_output=True, text=True)
        return float(res.stdout.strip())
    except:
        return 5.0

# 1. Bismillah
bismillah_files = [f for f in os.listdir(audio_dir) if f.startswith("0_") and f.endswith(".mp3")]
b_dur = 4.0
if bismillah_files:
    b_dur = get_dur(os.path.join(audio_dir, bismillah_files[0]))

# 2. Ayahs mapped by integer
ayah_files = {}
for f in os.listdir(audio_dir):
    if f.startswith("0_") or not f.endswith(".mp3"):
        continue
    parts = f.split("_")
    if parts[0].isdigit():
        num = int(parts[0])
        # prefer mahermuaiqly or longer filename
        if num not in ayah_files or "maher" in f:
            ayah_files[num] = f

sorted_nums = sorted(ayah_files.keys())
print(f"Total ayahs: {len(sorted_nums)}")

# Calculate exact start times
current_time = b_dur
ayah_timings = []
for num in sorted_nums:
    fp = os.path.join(audio_dir, ayah_files[num])
    dur = get_dur(fp)
    ayah_timings.append((num, current_time, dur))
    current_time += dur

def format_ts(sec):
    m = int(sec // 60)
    s = int(sec % 60)
    return f"{m}:{s:02d}"

# Build Clean Chapters
chapters = ["0:00 Bismillah Ar-Rahman Ar-Rahim (بِسْمِ ٱللَّهِ ٱلرَّحْمَـٰنِ ٱلرَّحِيمِ)"]

if len(sorted_nums) <= 12:
    for num, start_sec, dur in ayah_timings:
        chapters.append(f"{format_ts(start_sec)} Ayah {num}")
else:
    # Group into milestones (every 8-10 ayahs or ~45-60s spacing)
    last_added_time = 0
    start_ayah_of_group = 1
    
    for i, (num, start_sec, dur) in enumerate(ayah_timings):
        is_first = (i == 0)
        is_last = (i == len(ayah_timings) - 1)
        time_since_last = start_sec - last_added_time
        
        # Add milestone if first ayah, or every 10 ayahs, or time >= 55s
        if is_first or (time_since_last >= 50.0 and (num % 8 == 0 or num % 10 == 0)) or is_last:
            if not is_first:
                prev_end = num - 1
                # Format previous group if applicable
            chapters.append(f"{format_ts(start_sec)} Ayah {num} - Surah Yaseen")
            last_added_time = start_sec

print("\n--- GENERATED CLEAN CHAPTERS ---")
for c in chapters:
    print(c)
