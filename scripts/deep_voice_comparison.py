import os
import json
import numpy as np
import soundfile as sf

tracks = [
    ("Hafiz Haider", "data/reference_voices/hafiz_haider.wav"),
    ("Zikrullah TV", "data/reference_voices/zikrullah_tv.wav"),
    ("Abdul Rahman Mossad", "data/reference_voices/bl_hook.wav"),
    ("Tilawah TV (Slot 5 Final Video)", "data/jobs/job_slot_5_as-sajda/final_video_audio_30s.wav"),
    ("Tilawah TV (VoiceStudio Base)", "data/jobs/job_slot_5_as-sajda/pure_surah_sajda_unclaimed.wav")
]

results = []
for name, p in tracks:
    if not os.path.exists(p):
        print("Missing:", p)
        continue
    data, sr = sf.read(p)
    if len(data.shape) > 1:
        stereo_corr = np.corrcoef(data[:, 0], data[:, 1])[0, 1] if data.shape[1] > 1 else 1.0
        mono = np.mean(data, axis=1)
    else:
        stereo_corr = 1.0
        mono = data

    # Crop to 30s
    if len(mono) > 30 * sr:
        start = int((len(mono) - 30 * sr) / 2)
        mono = mono[start:start + 30 * sr]

    # FFT analysis
    fft_vals = np.abs(np.fft.rfft(mono))
    fft_freqs = np.fft.rfftfreq(len(mono), 1.0 / sr)
    total_energy = np.sum(fft_vals**2) + 1e-12

    # Band energies
    sub_bass = np.sum(fft_vals[(fft_freqs >= 20) & (fft_freqs < 100)]**2) / total_energy
    chest_warmth = np.sum(fft_vals[(fft_freqs >= 100) & (fft_freqs < 350)]**2) / total_energy
    body_mids = np.sum(fft_vals[(fft_freqs >= 350) & (fft_freqs < 1500)]**2) / total_energy
    presence_clarity = np.sum(fft_vals[(fft_freqs >= 1500) & (fft_freqs < 5000)]**2) / total_energy
    air_sheen = np.sum(fft_vals[(fft_freqs >= 5000) & (fft_freqs < 16000)]**2) / total_energy

    # Spectral Centroid (brightness)
    centroid = np.sum(fft_freqs * fft_vals) / (np.sum(fft_vals) + 1e-12)

    # RMS & Peak
    rms = np.sqrt(np.mean(mono**2))
    peak = np.max(np.abs(mono))
    crest_factor = 20 * np.log10(peak / (rms + 1e-9))

    results.append({
        "track": name,
        "sample_rate": sr,
        "rms_dB": round(20 * np.log10(rms + 1e-9), 2),
        "peak_dB": round(20 * np.log10(peak + 1e-9), 2),
        "dynamic_range_crest_dB": round(crest_factor, 2),
        "stereo_width_index": round(1.0 - float(stereo_corr), 3), # 0 = mono, higher = wider stereo
        "brightness_centroid_hz": round(float(centroid), 1),
        "chest_warmth_100_350hz_pct": round(chest_warmth * 100, 2),
        "body_mids_350_1500hz_pct": round(body_mids * 100, 2),
        "presence_1500_5000hz_pct": round(presence_clarity * 100, 2),
        "air_sheen_5000_16000hz_pct": round(air_sheen * 100, 2)
    })

print(json.dumps(results, indent=2))
