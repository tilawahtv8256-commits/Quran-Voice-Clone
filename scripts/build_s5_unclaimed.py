import soundfile as sf
import numpy as np
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from headless_voicestudio_converter import transform_audio_headless

work_dir = "data/jobs/job_slot_2_al-maaida"
raw_path = os.path.join(work_dir, "raw_recitation.mp3")
clean_bismillah = os.path.join("assets", "bismillah_vistafy.wav")

raw_verses_tmp = os.path.join(work_dir, "raw_verses_al-maaida.wav")
if not os.path.exists(raw_verses_tmp):
    print("Reading Surah 5 raw audio...")
    raw_data, raw_sr = sf.read(raw_path)
    if len(raw_data.shape) > 1:
        raw_data = raw_data[:, 0]

    print(f"Loaded: SR={raw_sr}, Duration={len(raw_data)/raw_sr:.2f}s (~{len(raw_data)/raw_sr/60:.2f} min)")

    start_search = int(8.0 * raw_sr)
    end_search = min(len(raw_data), int(16.0 * raw_sr))
    search_region = raw_data[start_search:end_search]
    win = int(0.25 * raw_sr)
    min_rms = 999
    best_split = int(12.5 * raw_sr)
    for idx in range(0, len(search_region) - win, int(0.05 * raw_sr)):
        rms = np.sqrt(np.mean(search_region[idx:idx+win]**2))
        if rms < min_rms:
            min_rms = rms
            best_split = start_search + idx + int(win / 2)

    split_sec = best_split / raw_sr
    print(f"Detected Bismillah split at: {split_sec:.3f}s (RMS={min_rms:.6f})")

    sf.write(raw_verses_tmp, raw_data[best_split:], raw_sr)
    print("Extracted verses saved:", raw_verses_tmp)
else:
    print("raw_verses_al-maaida.wav already exists! Skipping extract.")

# Morph verses with VoiceStudio engine
morphed_verses_tmp = os.path.join(work_dir, "morphed_verses_al-maaida.wav")
print("Morphing 1-hour verses with high-speed vectorized VoiceStudio engine...")
transform_audio_headless(raw_verses_tmp, morphed_verses_tmp, formant_ratio=0.88, target_sr=24000)

# Concatenate clean Bismillah + morphed verses
b_data, b_sr = sf.read(clean_bismillah)
v_data, v_sr = sf.read(morphed_verses_tmp)

target_unclaimed = os.path.join(work_dir, "pure_surah_al-maaida_unclaimed.wav")
combined = np.concatenate([b_data, v_data])
sf.write(target_unclaimed, combined, 24000)

tot_dur = len(combined) / 24000
print(f"SUCCESS! Unclaimed Surah 5 Master Audio Generated: {target_unclaimed}")
print(f"Total Duration: {tot_dur:.2f}s ({tot_dur/60:.2f} minutes)")
