import os
import sys
import numpy as np
import soundfile as sf
import json

REF_DIR = "data/reference_voices"

def analyze_audio(path, name):
    if not os.path.exists(path):
        return None
    data, sr = sf.read(path)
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

    return {
        "name": name,
        "sample_rate": sr,
        "rms_dB": round(20 * np.log10(rms + 1e-9), 2),
        "peak_dB": round(20 * np.log10(peak + 1e-9), 2),
        "crest_factor_dB": round(crest_factor, 2),
        "stereo_correlation": round(float(stereo_corr), 3),
        "spectral_centroid_hz": round(float(centroid), 1),
        "sub_bass_pct": round(sub_bass * 100, 2),
        "chest_warmth_pct": round(chest_warmth * 100, 2),
        "body_mids_pct": round(body_mids * 100, 2),
        "presence_clarity_pct": round(presence_clarity * 100, 2),
        "air_sheen_pct": round(air_sheen * 100, 2)
    }

tracks = [
    ("Hafiz Haider (Reference 1)", "data/reference_voices/hafiz_haider.wav"),
    ("Zikrullah TV (Reference 2)", "data/reference_voices/zikrullah_tv.wav"),
    ("Tilawah TV Our Slot 5 (Mastered)", "data/jobs/job_slot_5_as-sajda/mastered_audio.wav"),
    ("Tilawah TV VoiceStudio Raw Morphed", "data/jobs/job_slot_5_as-sajda/pure_surah_sajda_unclaimed.wav")
]

res = []
for label, p in tracks:
    if os.path.exists(p):
        info = analyze_audio(p, label)
        if info: res.append(info)

print(json.dumps(res, indent=2))
