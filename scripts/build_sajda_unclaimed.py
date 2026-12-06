import soundfile as sf
import numpy as np
import subprocess
import os

FFMPEG_EXE = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"

work_dir = "data/jobs/job_slot_5_as-sajda"
raw_path = os.path.join(work_dir, "raw_recitation.mp3")
clean_bismillah = os.path.join("assets", "bismillah_vistafy.wav")

data, sr = sf.read(raw_path)
print(f"Raw data loaded: SR={sr}, samples={len(data)}, duration={len(data)/sr:.2f}s")

# Detect silence between 9s and 15s to find exact Bismillah end
start_search = int(9.0 * sr)
end_search = int(15.0 * sr)
search_region = data[start_search:end_search]

# Find lowest energy 0.25s window
win = int(0.25 * sr)
min_rms = 999
best_split_idx = int(12.6 * sr)
for idx in range(0, len(search_region) - win, int(0.05 * sr)):
    rms = np.sqrt(np.mean(search_region[idx:idx+win]**2))
    if rms < min_rms:
        min_rms = rms
        best_split_idx = start_search + idx + int(win / 2)

split_sec = best_split_idx / sr
print(f"Detected Bismillah split at: {split_sec:.3f}s (RMS={min_rms:.6f})")

# Extract verses
verses_data = data[best_split_idx:]
raw_verses_path = os.path.join(work_dir, "raw_verses_sajda.wav")
sf.write(raw_verses_path, verses_data, sr)
print(f"Extracted verses: {raw_verses_path} ({len(verses_data)/sr:.2f}s)")

# VoiceStudio Transform verses
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from headless_voicestudio_converter import transform_audio_headless
morphed_verses_path = os.path.join(work_dir, "morphed_verses_sajda.wav")
print("Applying VoiceStudio Transformation...")
transform_audio_headless(raw_verses_path, morphed_verses_path, formant_ratio=0.88, target_sr=24000)

# Concatenate clean Bismillah + morphed verses
b_data, b_sr = sf.read(clean_bismillah)
v_data, v_sr = sf.read(morphed_verses_path)

if b_sr != 24000:
    # resample if needed
    pass

combined = np.concatenate([b_data, v_data])
unclaimed_path = os.path.join(work_dir, "pure_surah_sajda_unclaimed.wav")
sf.write(unclaimed_path, combined, 24000)

total_dur = len(combined) / 24000
print(f"SUCCESS! Unclaimed Surah Audio Generated: {unclaimed_path}")
print(f"Total Duration: {total_dur:.2f}s ({total_dur/60:.2f} minutes)")
