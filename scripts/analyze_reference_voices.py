import os
import sys
import numpy as np
import soundfile as sf
import subprocess
import yt_dlp

REF_DIR = "data/reference_voices"
os.makedirs(REF_DIR, exist_ok=True)
FFMPEG_BIN_DIR = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin"
os.environ["PATH"] = FFMPEG_BIN_DIR + os.pathsep + os.environ.get("PATH", "")
FFMPEG_EXE = os.path.join(FFMPEG_BIN_DIR, "ffmpeg.exe")

VIDEOS = {
    "hafiz_haider": "https://www.youtube.com/watch?v=BmLx4VKcSn8",
    "zikrullah_tv": "https://www.youtube.com/watch?v=PbyNTZd4iuM",
    "bl_hook": "https://www.youtube.com/watch?v=SuUfNYcZiT0"
}

def download_sample(name, url):
    out_wav = os.path.join(REF_DIR, f"{name}.wav")
    if os.path.exists(out_wav) and os.path.getsize(out_wav) > 10000:
        return out_wav
    print(f"Downloading sample for {name} from {url}...")
    temp_m4a = os.path.join(REF_DIR, f"{name}.m4a")
    ydl_opts = {
        'format': 'ba/b',
        'outtmpl': os.path.join(REF_DIR, f"{name}.%(ext)s"),
        'ffmpeg_location': FFMPEG_BIN_DIR,
        'quiet': False,
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        
        # Find whatever file was downloaded
        for f in os.listdir(REF_DIR):
            if f.startswith(name) and not f.endswith(".wav"):
                in_f = os.path.join(REF_DIR, f)
                # Convert first 60s to WAV with ffmpeg
                cmd = [
                    FFMPEG_EXE, "-y",
                    "-ss", "15", "-t", "45",
                    "-i", in_f,
                    "-ar", "44100", "-ac", "2",
                    out_wav
                ]
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
                try: os.remove(in_f)
                except: pass
                break
        return out_wav
    except Exception as e:
        print(f"Error downloading {name}:", e)
        return None

def analyze_audio(path, name):
    if not os.path.exists(path):
        return None
    data, sr = sf.read(path)
    if len(data.shape) > 1:
        # compute stereo correlation
        stereo_corr = np.corrcoef(data[:, 0], data[:, 1])[0, 1] if data.shape[1] > 1 else 1.0
        mono = np.mean(data, axis=1)
    else:
        stereo_corr = 1.0
        mono = data

    # Crop to central 30s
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

    # Spectral Centroid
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

print("=== STARTING REFERENCE AUDIO EXTRACTION & ANALYSIS ===")
results = []
for k, u in VIDEOS.items():
    p = download_sample(k, u)
    if p and os.path.exists(p):
        a = analyze_audio(p, k)
        if a: results.append(a)

our_slot5 = "data/jobs/job_slot_5_as-sajda/mastered_audio.wav"
if os.path.exists(our_slot5):
    a_our = analyze_audio(our_slot5, "our_slot5_sajda")
    if a_our: results.append(a_our)

import json
print(json.dumps(results, indent=2))
with open(os.path.join(REF_DIR, "comparison_results.json"), "w", encoding="utf-8") as rf:
    json.dump(results, rf, indent=2)
