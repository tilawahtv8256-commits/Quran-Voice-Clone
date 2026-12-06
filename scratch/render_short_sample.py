import json
import os
import sys
import subprocess
import numpy as np
import soundfile as sf
import scipy.signal as sig

ROOT_DIR = r"c:\Huzeif Data\Quran-Voice-Clone\Quran-Voice-Clone"
sys.path.insert(0, os.path.join(ROOT_DIR, "scripts"))

from soundbed_generator import ensure_all_soundbeds, ensure_masjid_impulse_response
from generate_video_loops import generate_loop_for_image
from background_selector import pick_unique_background
from generate_youtube_package import generate_youtube_package

FFMPEG_EXE = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"
SAMPLE_DIR = os.path.join(ROOT_DIR, "scratch", "sample_ar_rahmaan_zikrullah")
os.makedirs(SAMPLE_DIR, exist_ok=True)

RAW_MP3 = os.path.join(ROOT_DIR, "data", "jobs", "job_slot_1_ar-rahmaan_2026-11-29", "raw_recitation.mp3")
RAW_30S = os.path.join(SAMPLE_DIR, "raw_30s.wav")
REVERB_30S = os.path.join(SAMPLE_DIR, "tmp_reverb_30s.wav")
MASTER_WAV = os.path.join(SAMPLE_DIR, "sample_voice_zikrullah.wav")
MASTER_MP3 = os.path.join(SAMPLE_DIR, "sample_voice_zikrullah.mp3")
SAMPLE_VIDEO = os.path.join(SAMPLE_DIR, "sample_ar_rahmaan_30s.mp4")

# 1. Extract 30s of natural 44.1kHz Sheikh Ayman Rushdi Swaid recitation (NO 24kHz 0.88 STFT warp!)
subprocess.run([
    FFMPEG_EXE, "-y", "-t", "30", "-i", RAW_MP3,
    "-vn", "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le", RAW_30S
], capture_output=True, check=True)

# 2. Apply Zikrullah-Matched Masjid Al-Haram Convolution Reverb + EQ + Compression + Bed
soundbeds = ensure_all_soundbeds()
ir_path = ensure_masjid_impulse_response()
bed_path = soundbeds["sanctuary_pad"]

v_data, sr = sf.read(RAW_30S)
ir_data, _ = sf.read(ir_path)
wet_l = sig.fftconvolve(v_data[:, 0], ir_data[:, 0], mode="full")[:len(v_data)]
wet_r = sig.fftconvolve(v_data[:, 1], ir_data[:, 1], mode="full")[:len(v_data)]
pd_l, pd_r = int(0.025 * sr), int(0.033 * sr)
wet_l = np.concatenate([np.zeros(pd_l), wet_l[:-pd_l]])
wet_r = np.concatenate([np.zeros(pd_r), wet_r[:-pd_r]])
mid_w = 0.5 * (wet_l + wet_r)
side_w = 0.5 * (wet_l - wet_r) * 0.90
wet_wide = np.stack([mid_w + side_w, mid_w - side_w], axis=1)
voice_reverb = v_data + 0.44 * wet_wide
peak = np.max(np.abs(voice_reverb))
if peak > 0.95:
    voice_reverb = voice_reverb / peak * 0.95
sf.write(REVERB_30S, voice_reverb, sr, subtype="PCM_16")

bed_data, _ = sf.read(bed_path)
reps = int(np.ceil(len(voice_reverb) / len(bed_data))) + 1
bed_tiled = np.tile(bed_data, (reps, 1))[:len(voice_reverb)]
BED_TMP = os.path.join(SAMPLE_DIR, "tmp_bed_30s.wav")
sf.write(BED_TMP, bed_tiled, sr, subtype="PCM_16")

fc = (
    "[0:a]aresample=44100,aformat=channel_layouts=stereo:sample_rates=44100,"
    "highpass=f=135:poles=2,"
    "equalizer=f=95:width_type=q:width=1.0:g=-8.0,"
    "equalizer=f=175:width_type=q:width=1.0:g=7.0,"
    "equalizer=f=360:width_type=q:width=1.2:g=-4.5,"
    "equalizer=f=850:width_type=q:width=1.2:g=-3.0,"
    "equalizer=f=3150:width_type=q:width=1.4:g=4.8,"
    "equalizer=f=5600:width_type=q:width=1.1:g=-7.5,"
    "equalizer=f=9800:width_type=q:width=0.9:g=4.5,"
    "acompressor=threshold=0.04:ratio=4.5:attack=8:release=260:makeup=2.5[voice];"
    "[1:a]highpass=f=180,lowpass=f=1600,volume=1.35[bed];"
    "[voice][bed]amix=inputs=2:duration=first:dropout_transition=2[mix];"
    "[mix]loudnorm=I=-13.0:TP=-1.5:LRA=5.5,aresample=44100[aout]"
)
subprocess.run([
    FFMPEG_EXE, "-y", "-i", REVERB_30S, "-i", BED_TMP,
    "-filter_complex", fc, "-map", "[aout]", "-t", "30", "-c:a", "pcm_s16le", MASTER_WAV
], capture_output=True, check=True)
subprocess.run([
    FFMPEG_EXE, "-y", "-i", MASTER_WAV, "-c:a", "libmp3lame", "-b:a", "320k", MASTER_MP3
], capture_output=True, check=True)

# 3. Generate unique non-repeating video sample (15s scene 1 + 15s scene 2)
bg1 = pick_unique_background("morning_barakah", job_id="job_sample_ar_rahmaan_1", surah_num=55, slot_idx=1)
bg2 = pick_unique_background("night_moon", job_id="job_sample_ar_rahmaan_2", surah_num=55, slot_idx=2)
loop1 = generate_loop_for_image(bg1)
loop2 = generate_loop_for_image(bg2)
bg_concat = os.path.join(SAMPLE_DIR, "bg_concat.txt")
with open(bg_concat, "w", encoding="utf-8") as f:
    f.write(f"file '{loop1.replace(chr(92), '/')}'\n")
    f.write(f"file '{loop2.replace(chr(92), '/')}'\n")

subprocess.run([
    FFMPEG_EXE, "-y",
    "-f", "concat", "-safe", "0", "-i", bg_concat,
    "-i", MASTER_WAV,
    "-map", "0:v", "-map", "1:a",
    "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
    "-t", "30", SAMPLE_VIDEO
], capture_output=True, check=True)

# 4. Generate 3 distinct zero-repeat sample thumbnails via generate_youtube_package
thumb_jobs = [
    ("job_sample_thumb_1", 55, "Surah Ar-Rahmaan (55)", "morning_barakah"),
    ("job_sample_thumb_2", 36, "Surah Yaseen (36)", "night_moon"),
    ("job_sample_thumb_3", 67, "Surah Al-Mulk (67)", "two_oceans"),
]
thumb_outputs = []
for jid, snum, stitle, spreset in thumb_jobs:
    jdir = os.path.join(ROOT_DIR, "data", "jobs", jid)
    os.makedirs(jdir, exist_ok=True)
    with open(os.path.join(jdir, "job.json"), "w", encoding="utf-8") as jf:
        json.dump({
            "id": jid, "surahNumber": snum, "title": stitle,
            "visualTemplate": spreset, "profileName": "Sheikh Ayman Rushdi Swaid"
        }, jf)
    generate_youtube_package(jid, reciter_name="Sheikh Ayman Rushdi Swaid", preset=spreset)
    with open(os.path.join(jdir, "job.json"), "r", encoding="utf-8") as jf:
        pass
    thumb_outputs.append(os.path.join(jdir, "thumbnail.png"))

# 5. Measure acoustic stats of new sample vs Zikrullah TV & old Tilawah
def measure(path, label):
    y, sr_m = sf.read(path)
    if y.ndim == 1:
        y = np.stack([y, y], axis=1)
    L, R = y[:, 0], y[:, 1]
    mid = 0.5 * (L + R)
    side = 0.5 * (L - R)
    corr = float(np.corrcoef(L, R)[0, 1])
    side_mid_db = 20 * np.log10((np.sqrt(np.mean(side ** 2)) + 1e-12) / (np.sqrt(np.mean(mid ** 2)) + 1e-12))
    rms = np.sqrt(np.mean(mid ** 2))
    peak = np.max(np.abs(y))
    win = int(0.1 * sr_m)
    frms_db = 20 * np.log10(np.sqrt(np.mean(mid[:len(mid) // win * win].reshape(-1, win) ** 2, axis=1)) + 1e-12)
    p10, p50, p90 = np.percentile(frms_db, [10, 50, 90])
    f, Pxx = sig.welch(mid, fs=sr_m, nperseg=8192)
    tot = np.sum(Pxx)
    bands = [(60, 120), (120, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 12000)]
    brel = {f"{lo}-{hi}": round(10 * np.log10(np.sum(Pxx[(f >= lo) & (f < hi)]) / tot + 1e-12), 1) for lo, hi in bands}
    return {
        "label": label,
        "rms_dB": round(float(20 * np.log10(rms + 1e-12)), 2),
        "peak_dB": round(float(20 * np.log10(peak + 1e-12)), 2),
        "floor_p10_dB": round(float(p10), 1),
        "median_p50_dB": round(float(p50), 1),
        "loud_p90_dB": round(float(p90), 1),
        "dyn_range_dB": round(float(p90 - p10), 1),
        "stereo_corr": round(corr, 3),
        "side_mid_dB": round(float(side_mid_db), 1),
        "bands_dB": brel,
    }

metrics = [
    measure(MASTER_WAV, "New Tilawah Sample (30s)"),
    measure(os.path.join(ROOT_DIR, "scratch", "yt_compare", "zikrullah_tQHAwV9B8hQ.wav"), "Zikrullah TV (Target)"),
    measure(os.path.join(ROOT_DIR, "scratch", "yt_compare", "tilawah_iC-oRoMcjis.wav"), "Old Tilawah (iC-oRoMcjis)"),
]
print("SAMPLE_AUDIO_MP3:", MASTER_MP3)
print("SAMPLE_VIDEO_MP4:", SAMPLE_VIDEO)
print("SAMPLE_BGS:", bg1, bg2)
print("SAMPLE_THUMBS:", thumb_outputs)
print(json.dumps(metrics, indent=2))
