import os
import sys
import math
import shutil
import argparse
import subprocess
import base64
import json
import uuid
import socket
import urllib.request
import numpy as np

# Force IPv4 socket resolution to prevent Windows IPv6 SYN timeout
_orig_getaddrinfo = socket.getaddrinfo
def _ipv4_only_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
    return _orig_getaddrinfo(host, port, socket.AF_INET, type, proto, flags)
socket.getaddrinfo = _ipv4_only_getaddrinfo
import soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from playwright.sync_api import sync_playwright
import scipy.signal as sig
from soundbed_generator import ensure_all_soundbeds, ensure_masjid_impulse_response
from generate_video_loops import generate_loop, generate_loop_for_image, LOOPS_CONFIG
from background_selector import pick_unique_background, pick_scene_sequence

def find_ffmpeg():
    if os.environ.get("FFMPEG_PATH") and os.path.exists(os.environ["FFMPEG_PATH"]):
        return os.environ["FFMPEG_PATH"]
    win_local = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"
    if os.path.exists(win_local):
        return win_local
    which_cmd = shutil.which("ffmpeg")
    return which_cmd if which_cmd else "ffmpeg"

def find_ffprobe():
    if os.environ.get("FFPROBE_PATH") and os.path.exists(os.environ["FFPROBE_PATH"]):
        return os.environ["FFPROBE_PATH"]
    win_local = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffprobe.exe"
    if os.path.exists(win_local):
        return win_local
    which_cmd = shutil.which("ffprobe")
    return which_cmd if which_cmd else "ffprobe"

FFMPEG_EXE = find_ffmpeg()
FFPROBE_EXE = find_ffprobe()

# Load complete 114 Surahs dictionary
SURAH_NAMES_ALL = {}
json_path = os.path.join(os.path.dirname(__file__), "..", "data", "surah_names_all.json")
if os.path.exists(json_path):
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            SURAH_NAMES_ALL = {int(k): v for k, v in data.items()}
    except Exception as e:
        print("Warning loading surah_names_all.json:", e)

QUEUE_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "autopilot_queue.json")

def update_slot_progress(slot_idx, progress, stage):
    if not slot_idx or not os.path.exists(QUEUE_PATH):
        return
    try:
        with open(QUEUE_PATH, "r", encoding="utf-8") as f:
            q = json.load(f)
        for s in q.get("slots", []):
            if s.get("slotIndex") == slot_idx:
                s["progress"] = progress
                s["stage"] = stage
                break
        with open(QUEUE_PATH, "w", encoding="utf-8") as f:
            json.dump(q, f, indent=2, ensure_ascii=False)
    except Exception:
        pass

def to_arabic_num(num):
    arabic_digits = "٠١٢٣٤٥٦٧٨٩"
    return "".join(arabic_digits[int(d)] for d in str(num))

def fetch_url_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        return json.loads(resp.read().decode("utf-8"))

def fetch_quran_metadata_fast(surah_num):
    """Fetch Uthmani Arabic verses, Sahih International English translation, and audio ayahs in parallel."""
    url_ar = f"https://api.alquran.cloud/v1/surah/{surah_num}/quran-uthmani"
    url_en = f"https://api.alquran.cloud/v1/surah/{surah_num}/en.sahih"
    url_audio = f"https://api.alquran.cloud/v1/surah/{surah_num}/ar.alafasy"

    with ThreadPoolExecutor(max_workers=3) as executor:
        f_ar = executor.submit(fetch_url_json, url_ar)
        f_en = executor.submit(fetch_url_json, url_en)
        f_audio = executor.submit(fetch_url_json, url_audio)
        
        try:
            d_ar = f_ar.result().get("data", {}).get("ayahs", [])
            d_en = f_en.result().get("data", {}).get("ayahs", [])
            d_audio = f_audio.result().get("data", {}).get("ayahs", [])
            return d_ar, d_en, d_audio
        except Exception as e:
            print("Parallel metadata fetch error:", e)
            return [], [], []

def download_audio_file(url, target_path):
    if not os.path.exists(target_path) or os.path.getsize(target_path) == 0:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
            with urllib.request.urlopen(req, timeout=12) as resp, open(target_path, "wb") as out_f:
                out_f.write(resp.read())
        except Exception as e:
            print(f"Notice downloading {url}: {e}")
            if "bismillah" in target_path.lower():
                root_b = os.path.join(os.getcwd(), "bismillah.mp3")
                if os.path.exists(root_b):
                    shutil.copyfile(root_b, target_path)
    return target_path

def probe_duration(file_path):
    if not os.path.exists(file_path):
        return 5.0
    p = subprocess.run([
        FFPROBE_EXE, "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", file_path
    ], capture_output=True, text=True)
    try:
        return float(p.stdout.strip())
    except:
        return 5.0

def concat_quote(path: str) -> str:
    """Escape file path for FFmpeg concat demuxer (handles apostrophes like Al-Maa'Un)."""
    return path.replace("\\", "/").replace("'", "'\\''")


def detect_ayah_durations_silence(audio_path, total_ayahs, surah_num=None, data_ar=None, known_bismillah_dur=None):
    """
    Detects exact Waqf pause timestamps in continuous Quran recitation audio using
    Dynamic Programming (DP) Viterbi-style alignment against the reciter's breath pauses.
    Supports both known prepended Bismillah duration and Joint DP alignment for
    arbitrary continuous Qari recitations.
    """
    if not os.path.exists(audio_path):
        return None, None

    # Step 1: Dynamic Programming Waqf Breath Alignment
    try:
        data_audio, sr = sf.read(audio_path)
        if len(data_audio.shape) > 1:
            data_audio = data_audio[:, 0]
        total_audio_dur = len(data_audio) / sr

        chunk_ms = 50
        chunk_size = int(sr * chunk_ms / 1000)
        rms = np.array([np.sqrt(np.mean(data_audio[i:i+chunk_size]**2)) for i in range(0, len(data_audio), chunk_size)])

        # Adaptive threshold based on median energy
        med_rms = float(np.median(rms))
        quiet_thresh = max(0.02, min(0.045, med_rms * 0.28))

        is_quiet = rms < quiet_thresh
        quiet_runs = []
        start = None
        for i, q in enumerate(is_quiet):
            if q and start is None:
                start = i
            elif not q and start is not None:
                start_t = start * chunk_ms / 1000
                end_t = i * chunk_ms / 1000
                if end_t - start_t >= 0.24:
                    quiet_runs.append((start_t, end_t, (start_t + end_t) / 2))
                start = None

        joint_bismillah = False
        if surah_num in (1, 9):
            b_end = 0.0
        elif known_bismillah_dur is not None and known_bismillah_dur > 0:
            # Exact prepended Bismillah duration is known (e.g., bismillah_vistafy.wav)
            b_end = round(float(known_bismillah_dur), 3)
        else:
            # Unknown Bismillah boundary in raw continuous audio: align [Bismillah, Ayah 1..N] jointly via DP
            joint_bismillah = True
            b_end = 0.0

        # Use the pause end as the next ayah onset. Using the pause center made
        # captions lead the actual recitation, especially after the opening.
        min_pause_t = 3.0 if joint_bismillah else (b_end + 0.8)
        candidate_pauses = [end_t for start_t, end_t, _ in quiet_runs
                            if end_t > min_pause_t and start_t < (total_audio_dur - 1.0)]
        if not candidate_pauses or candidate_pauses[-1] < total_audio_dur - 4.0:
            candidate_pauses.append(total_audio_dur)

        ayah_expected_durs = []
        for idx in range(total_ayahs):
            txt = data_ar[idx]["text"].replace("بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ", "").strip() if data_ar else ""
            words = len(txt.split()) if txt else 3
            chars = len(txt) if txt else 15
            if (words <= 1 and chars <= 4) or (surah_num == 36 and idx == 0):
                exp = 3.2
            else:
                exp = max(3.5, words * 1.5 + chars * 0.08)
            ayah_expected_durs.append(exp)

        if joint_bismillah:
            expected_durs = [6.5] + ayah_expected_durs
            N = total_ayahs + 1
        else:
            expected_durs = ayah_expected_durs
            N = total_ayahs

        tot_exp = sum(expected_durs) or 1.0
        rem_audio_dur = total_audio_dur - b_end
        scaled_exp = [d * (rem_audio_dur / tot_exp) for d in expected_durs]

        P = [b_end] + candidate_pauses
        K = len(P) - 1

        dp = np.full((N + 1, K + 1), float("inf"))
        parent = np.full((N + 1, K + 1), -1, dtype=int)
        dp[0][0] = 0

        for i in range(1, N + 1):
            exp_d = scaled_exp[i - 1]
            for j in range(i, K + 1):
                for k in range(max(0, j - 6), j):
                    if dp[i - 1][k] == float("inf"):
                        continue
                    act_d = P[j] - P[k]
                    if joint_bismillah and i == 1:
                        if act_d < 3.5 or act_d > 14.0:
                            continue
                    elif act_d < 1.8:
                        continue
                    rel_err = (act_d - exp_d) / max(exp_d, 1.0)
                    cost = dp[i - 1][k] + (rel_err ** 2) * 10.0
                    if cost < dp[i][j]:
                        dp[i][j] = cost
                        parent[i][j] = k

        if dp[N][K] < float("inf"):
            chosen = [0] * (N + 1)
            curr = K
            for i in range(N, 0, -1):
                chosen[i] = curr
                curr = parent[i][curr]
            chosen[0] = 0
            aligned_durs = [round(P[chosen[i]] - P[chosen[i-1]], 3) for i in range(1, N + 1)]
            if joint_bismillah:
                b_end = aligned_durs[0]
                aligned_durs = aligned_durs[1:]
            print(f"🎯 Dynamic Programming Waqf Alignment: Bismillah={b_end}s, {len(aligned_durs)} ayahs aligned with cost {dp[N][K]:.2f}")
            return b_end, aligned_durs
    except Exception as e_dp:
        print("DP Waqf Alignment notice:", e_dp)

    # Step 2: Fallback simple ffmpeg silencedetect
    try:
        cmd = [
            FFMPEG_EXE, "-i", audio_path,
            "-af", "silencedetect=noise=-23dB:d=0.25",
            "-f", "null", "-"
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        silence_ends = []
        for line in res.stderr.splitlines():
            if "silence_end:" in line:
                parts = line.split("silence_end:")
                if len(parts) > 1:
                    t_str = parts[1].split("|")[0].strip()
                    try:
                        silence_ends.append(float(t_str))
                    except:
                        pass
        total_audio_dur = probe_duration(audio_path)
        if len(silence_ends) >= total_ayahs:
            b_cand = [s for s in silence_ends if 4.0 <= s <= 12.0]
            if b_cand:
                actual_b_dur = b_cand[0]
                post_b_silences = [s for s in silence_ends if s > actual_b_dur and s < (total_audio_dur - 0.5)]
                if len(post_b_silences) == total_ayahs - 1:
                    splits = [actual_b_dur] + post_b_silences + [total_audio_dur]
                    ayah_durs = [round(splits[i+1] - splits[i], 3) for i in range(len(splits) - 1)]
                    return round(actual_b_dur, 3), ayah_durs
    except Exception as e:
        print("Notice during Waqf silence detection:", e)
    return None, None


def verify_sync_alignment(audio_path, slides, data_ar, surah_num, work_dir, output_video_path, known_bismillah_dur=None):
    """
    Automated Sync Verification Gate for both manual and automated pipeline runs.
    Verifies total duration parity, Bismillah lock, Waqf boundary energy dips,
    and per-ayah Arabic speech-rate consistency. Writes sync_audit.json and
    raises RuntimeError if sync quality falls below the safety threshold.
    """
    audit = {
        "surahNumber": surah_num,
        "passed": True,
        "syncScore": 100.0,
        "warnings": [],
        "failures": [],
        "slides": []
    }
    try:
        data_audio, sr = sf.read(audio_path)
        if len(data_audio.shape) > 1:
            data_audio = data_audio[:, 0]
        total_audio_dur = round(len(data_audio) / sr, 3)

        chunk_ms = 50
        chunk_size = int(sr * chunk_ms / 1000)
        rms = np.array([np.sqrt(np.mean(data_audio[i:i+chunk_size]**2)) for i in range(0, len(data_audio), chunk_size)])
        speech_frames = rms[rms > max(0.015, float(np.percentile(rms, 30)))]
        med_speech_rms = float(np.median(speech_frames)) if len(speech_frames) > 0 else float(np.median(rms))
        med_speech_rms = max(med_speech_rms, 1e-4)

        total_slide_dur = round(sum(s["duration"] for s in slides), 3)
        dur_drift = round(abs(total_slide_dur - total_audio_dur), 3)
        audit["totalAudioDur"] = total_audio_dur
        audit["totalSlideDur"] = total_slide_dur
        audit["durationDriftSec"] = dur_drift
        if dur_drift > 0.5:
            audit["failures"].append(f"Total duration drift {dur_drift}s exceeds 0.5s")
            audit["syncScore"] -= 35.0

        # Check Bismillah lock if known
        b_slide = next((s for s in slides if s["id"] == "sl_00_bismillah"), None)
        if known_bismillah_dur is not None and known_bismillah_dur > 0 and surah_num not in (1, 9):
            if not b_slide:
                audit["failures"].append("Missing Bismillah slide when Bismillah audio is present")
                audit["syncScore"] -= 40.0
            else:
                b_err = round(abs(b_slide["duration"] - known_bismillah_dur), 3)
                audit["bismillahExpectedSec"] = round(known_bismillah_dur, 3)
                audit["bismillahActualSec"] = b_slide["duration"]
                audit["bismillahErrorSec"] = b_err
                if b_err > 0.25:
                    audit["failures"].append(f"Bismillah drift {b_err}s (actual={b_slide['duration']}s vs expected={known_bismillah_dur:.3f}s)")
                    audit["syncScore"] -= 40.0

        # Per-slide timeline & boundary energy check + speech rate check
        ayah_slides = [s for s in slides if s["id"] != "sl_00_bismillah"]
        rates = []
        t_cursor = 0.0
        slide_entries = []
        weak_dips = 0
        rate_outliers = 0
        for idx, s in enumerate(slides):
            start_t = round(t_cursor, 3)
            end_t = round(t_cursor + s["duration"], 3)
            t_cursor = end_t

            # Measure boundary dip at end_t (for all transitions except final end of audio)
            dip_ratio = None
            if idx < len(slides) - 1:
                w_start = max(0, int((end_t - 0.45) * 1000 / chunk_ms))
                w_end = min(len(rms), int((end_t + 0.35) * 1000 / chunk_ms) + 1)
                if w_end > w_start:
                    min_rms = float(np.min(rms[w_start:w_end]))
                    dip_ratio = round(min_rms / med_speech_rms, 3)
                    if dip_ratio > 0.55:
                        audit["warnings"].append(f"Weak pause dip at end of {s['id']} ({end_t}s, ratio={dip_ratio})")
                        weak_dips += 1

            chars_per_sec = None
            if s["id"] != "sl_00_bismillah" and data_ar:
                a_idx = len([x for x in slide_entries if x["id"] != "sl_00_bismillah"])
                if a_idx < len(data_ar):
                    txt = data_ar[a_idx]["text"].replace("بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ", "").strip()
                    if len(txt) > 4:
                        cps = round(len(txt) / max(s["duration"], 0.5), 2)
                        chars_per_sec = cps
                        rates.append(cps)

            slide_entries.append({
                "id": s["id"],
                "counter": s["counter"],
                "startSec": start_t,
                "endSec": end_t,
                "durationSec": s["duration"],
                "boundaryDipRatio": dip_ratio,
                "charsPerSec": chars_per_sec,
            })

        if weak_dips > 0:
            # Normalize by boundary count so 100-ayah Surahs aren't penalized flat -8/ayah for natural Wasl breaths
            audit["syncScore"] -= min(28.0, (weak_dips / max(1, len(slides) - 1)) * 40.0)

        if len(rates) >= 3:
            med_rate = float(np.median(rates))
            audit["medianCharsPerSec"] = round(med_rate, 2)
            for se in slide_entries:
                cps = se["charsPerSec"]
                if cps is not None and med_rate > 0:
                    ratio = cps / med_rate
                    if ratio < 0.40 or ratio > 2.40:
                        audit["warnings"].append(f"Speech-rate outlier on {se['id']}: {cps} chars/s vs median {med_rate:.2f}")
                        rate_outliers += 1
            if rate_outliers > 0:
                audit["syncScore"] -= min(25.0, (rate_outliers / max(1, len(rates))) * 45.0)

        # ASR Arabic text verification across slides (catches shifted ayahs / untrimmed Sadaqallah)
        try:
            from quran_asr_aligner import asr_check_slide_alignment
            asr_warns, asr_fails = asr_check_slide_alignment(audio_path, slides, data_ar, surah_num)
            for w in asr_warns:
                audit["warnings"].append(w)
                audit["syncScore"] -= 8.0
            for f_msg in asr_fails:
                audit["failures"].append(f_msg)
                audit["syncScore"] -= 35.0
        except Exception as e_asr_v:
            print("Notice during ASR sync check:", e_asr_v)

        audit["slides"] = slide_entries
        audit["syncScore"] = max(0.0, round(audit["syncScore"], 1))
        if audit["failures"] or audit["syncScore"] < 70.0:
            audit["passed"] = False

        # Save audit JSON both in work_dir and beside output video
        work_audit_path = os.path.join(work_dir, "sync_audit.json")
        out_stem = os.path.splitext(output_video_path)[0]
        sidecar_audit_path = f"{out_stem}_sync_audit.json"
        for ap in (work_audit_path, sidecar_audit_path):
            with open(ap, "w", encoding="utf-8") as af:
                json.dump(audit, af, indent=2)

        status_icon = "✅" if audit["passed"] else "❌"
        print(f"{status_icon} Sync Verification Gate: score={audit['syncScore']}/100, drift={dur_drift}s, warnings={len(audit['warnings'])}, failures={len(audit['failures'])}")
        for w in audit["warnings"]:
            print(f"   ⚠️ {w}")
        for f_msg in audit["failures"]:
            print(f"   ❌ {f_msg}")

        if not audit["passed"]:
            raise RuntimeError(f"Automated Sync Verification Gate BLOCKED render (score={audit['syncScore']}): {'; '.join(audit['failures'] or audit['warnings'])}")
    except RuntimeError:
        raise
    except Exception as e_ver:
        print(f"Notice during sync verification: {e_ver}")

PRESETS_CONFIG = {
    "morning_barakah": {
        "video_loop": "morning_barakah_loop.mp4",
        "bg_color": "#090502",
        "bg_image": """
          radial-gradient(circle at 50% 38%, rgba(255, 160, 20, 0.44) 0%, rgba(210, 90, 10, 0.22) 35%, rgba(100, 30, 0, 0.08) 65%, transparent 80%),
          radial-gradient(circle at 80% 18%, rgba(255, 210, 80, 0.3) 0%, rgba(190, 90, 15, 0.12) 40%, transparent 65%),
          radial-gradient(circle at 50% 50%, #1a0a03 0%, #0d0501 55%, #050200 100%)
        """,
        "glow_color": "rgba(255, 150, 20, 0.38)",
        "accent_marker": "#ffd369",
        "counter_color": "#f7e7c4",
        "speed": 1.000,
        "pitch_multiplier": 1.0485,
        "eq": "equalizer=f=140:width_type=q:width=1.2:g=3.5,equalizer=f=450:width_type=q:width=1.5:g=-4.5,equalizer=f=3200:width_type=q:width=1.8:g=3.2,equalizer=f=11000:width_type=q:width=1.0:g=4.0",
        "reverb": "aecho=0.88:0.75:60|130|260:0.38|0.22|0.12",
        "soundbed": "sanctuary_pad",
        "bed_volume": 0.05,
        "bed_filter": "lowpass=f=2600"
    },
    "two_oceans": {
        "video_loop": "two_oceans_loop.mp4",
        "bg_color": "#01080e",
        "bg_image": """
          radial-gradient(circle at 48% 38%, rgba(0, 165, 215, 0.38) 0%, rgba(0, 85, 145, 0.22) 35%, rgba(0, 35, 75, 0.08) 65%, transparent 80%),
          radial-gradient(circle at 82% 20%, rgba(100, 220, 255, 0.25) 0%, rgba(0, 110, 180, 0.1) 40%, transparent 65%),
          radial-gradient(circle at 50% 50%, #031526 0%, #010a15 55%, #000408 100%)
        """,
        "glow_color": "rgba(0, 180, 225, 0.32)",
        "accent_marker": "#64dfdf",
        "counter_color": "#caf0f8",
        "speed": 1.0,
        "pitch_multiplier": 1.0,
        "eq": "equalizer=f=125:width_type=q:width=1.2:g=2.5,equalizer=f=420:width_type=q:width=1.5:g=-2.5,equalizer=f=3100:width_type=q:width=1.8:g=1.8,equalizer=f=10500:width_type=q:width=1.0:g=2.2",
        "reverb": "aecho=0.82:0.50:160|320:0.14|0.07",
        "soundbed": "ocean",
        "bed_volume": 0.05,
        "bed_filter": "lowpass=f=2000,highpass=f=80"
    },
    "rain_sleep": {
        "video_loop": "rain_sleep_loop.mp4",
        "bg_color": "#020907",
        "bg_image": """
          radial-gradient(circle at 50% 38%, rgba(35, 155, 115, 0.36) 0%, rgba(15, 85, 65, 0.2) 35%, rgba(5, 45, 35, 0.08) 65%, transparent 80%),
          radial-gradient(circle at 80% 18%, rgba(130, 230, 190, 0.22) 0%, rgba(20, 100, 75, 0.1) 40%, transparent 65%),
          radial-gradient(circle at 50% 50%, #041c14 0%, #020d09 55%, #010503 100%)
        """,
        "glow_color": "rgba(40, 170, 125, 0.30)",
        "accent_marker": "#a7f3d0",
        "counter_color": "#d1fae5",
        "speed": 1.0,
        "pitch_multiplier": 1.0,
        "eq": "equalizer=f=180:width_type=q:width=1.0:g=3.0,equalizer=f=480:width_type=q:width=1.4:g=-3.0,equalizer=f=3200:width_type=q:width=1.6:g=2.2,equalizer=f=12000:width_type=q:width=0.8:g=3.8",
        "reverb": "aecho=0.82:0.65:180|360:0.18|0.09",
        "soundbed": "rain",
        "bed_volume": 0.05,
        "bed_filter": "lowpass=f=2600"
    },
    "night_moon": {
        "video_loop": "night_moon_loop.mp4",
        "bg_color": "#03040e",
        "bg_image": """
          radial-gradient(circle at 50% 35%, rgba(135, 155, 255, 0.40) 0%, rgba(65, 75, 175, 0.22) 35%, rgba(20, 25, 85, 0.08) 65%, transparent 80%),
          radial-gradient(circle at 80% 18%, rgba(200, 215, 255, 0.28) 0%, rgba(70, 85, 180, 0.12) 40%, transparent 65%),
          radial-gradient(circle at 50% 50%, #090e24 0%, #040714 55%, #010208 100%)
        """,
        "glow_color": "rgba(140, 160, 255, 0.35)",
        "accent_marker": "#c7d2fe",
        "counter_color": "#e0e7ff",
        "speed": 1.0,
        "pitch_multiplier": 1.0,
        "eq": "equalizer=f=140:width_type=q:width=1.2:g=2.4,equalizer=f=440:width_type=q:width=1.5:g=-2.4,equalizer=f=3200:width_type=q:width=1.8:g=1.8,equalizer=f=10000:width_type=q:width=1.0:g=2.2",
        "reverb": "aecho=0.82:0.50:160|320:0.14|0.07",
        "soundbed": "sanctuary_pad",
        "bed_volume": 0.05,
        "bed_filter": "lowpass=f=2500"
    },
    "nature_particles": {
        "video_loop": "nature_particles_loop.mp4",
        "bg_color": "#080301",
        "bg_image": """
          radial-gradient(circle at 50% 42%, rgba(255, 120, 20, 0.42) 0%, rgba(200, 60, 0, 0.22) 32%, rgba(100, 25, 0, 0.08) 58%, transparent 75%),
          radial-gradient(circle at 82% 16%, rgba(255, 200, 80, 0.25) 0%, rgba(180, 80, 10, 0.1) 40%, transparent 65%),
          radial-gradient(circle at 50% 50%, #160803 0%, #0c0402 55%, #050100 100%)
        """,
        "glow_color": "rgba(255, 140, 20, 0.35)",
        "accent_marker": "#f7e2a9",
        "counter_color": "#f7e7c4",
        "speed": 1.0,
        "pitch_multiplier": 1.0,
        "eq": "equalizer=f=145:width_type=q:width=1.2:g=2.5,equalizer=f=450:width_type=q:width=1.5:g=-2.5,equalizer=f=3300:width_type=q:width=1.8:g=1.8,equalizer=f=11000:width_type=q:width=1.0:g=2.4",
        "reverb": "aecho=0.82:0.50:160|320:0.14|0.07",
        "soundbed": "rain",
        "bed_volume": 0.05,
        "bed_filter": "lowpass=f=2600"
    }
}

QARI_REGISTRY = {
    "archive.ayman_swaid": {"name": "Sheikh Ayman Rushdi Swaid", "short": "Ayman Swaid"},
    "archive.asad_attari": {"name": "Qari Asad Raza Attari (DawateIslami)", "short": "Qari Asad Attari"},
    "archive.abdullah_khalaf": {"name": "Sheikh Abdullah Al-Khalaf", "short": "Abdullah Al-Khalaf"},
    "archive.hassan_wagdy": {"name": "Sheikh Hassan Al-Wagdy", "short": "Hassan Al-Wagdy"},
    "archive.abdurrahman_benmoussa": {"name": "Sheikh Abdurrahman Benmoussa", "short": "Abdurrahman Benmoussa"},
    "archive.hafiz_114": {"name": "114 Hafiz Collective", "short": "114 Hafiz"},
    "archive.yasser_lofi": {"name": "Sheikh Yasser Ad-Dossari (Lofi 8D)", "short": "Yasser Ad-Dossari"},
    "qari_asad_attari": {"name": "Qari Asad Raza Attari (Dawat-e-Islami)", "short": "Qari Asad Attari"},
    "ar.yasseraldossari": {"name": "Sheikh Yasser Al-Dossari", "short": "Yasser Al-Dossari"},
    "ar.nasseralqatami": {"name": "Sheikh Nasser Al-Qatami", "short": "Nasser Al-Qatami"},
    "ar.salahalbudair": {"name": "Sheikh Salah Al-Budair", "short": "Salah Al-Budair"},
    "ar.alijaber": {"name": "Sheikh Ali Jaber", "short": "Ali Jaber"},
    "ar.abdullahjuhany": {"name": "Sheikh Abdullah Awad Al-Juhani", "short": "Abdullah Al-Juhani"},
    "ar.hanirifai": {"name": "Sheikh Hani Ar-Rifai", "short": "Hani Ar-Rifai"},
    "ar.alafasy": {"name": "Mishary Rashid Alafasy", "short": "Mishary Alafasy"},
    "ar.mahermuaiqly": {"name": "Maher Al-Muaiqly", "short": "Maher Al-Muaiqly"},
    "ar.minshawi": {"name": "Muhammad Siddiq Al-Minshawi", "short": "Al-Minshawi"},
    "ar.ahmedajamy": {"name": "Ahmed Al-Ajmi", "short": "Ahmed Al-Ajmi"},
    "ar.shaatree": {"name": "Abu Bakr Ash-Shaatree", "short": "Ash-Shaatree"},
    "ar.muhammadayyoub": {"name": "Muhammad Ayyub", "short": "Muhammad Ayyub"},
    "ar.husary": {"name": "Mahmoud Khalil Al-Husary", "short": "Al-Husary"},
    "ar.hudhaify": {"name": "Ali Abdur-Rahman Al-Hudhaify", "short": "Al-Hudhaify"}
}

_QA_ZERO_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "quranicaudio_zero_claim_qaris.json")
if os.path.exists(_QA_ZERO_PATH):
    try:
        with open(_QA_ZERO_PATH, "r", encoding="utf-8") as _qaf:
            _qa_data = json.load(_qaf)
        for _grp in ("soloQaris", "taraweehQaris"):
            for _qq in _qa_data.get(_grp, []):
                if _qq["id"] not in (47, 50, 54, 115, 161, 165):
                    QARI_REGISTRY[_qq["qariKey"]] = {"name": _qq["name"], "short": _qq["name"]}
    except Exception:
        pass

EVERYAYAH_MAPPING = {
    "ar.alafasy": "Alafasy_128kbps",
    "ar.yasseraldossari": "Yasser_Ad-Dussary_128kbps",
    "ar.nasseralqatami": "Nasser_Alqatami_128kbps",
    "ar.salahalbudair": "Salah_Al_Budair_128kbps",
    "ar.alijaber": "Ali_Jaber_64kbps",
    "ar.abdullahjuhany": "Abdullaah_3awwaad_Al-Juhaynee_128kbps",
    "ar.mahermuaiqly": "Maher_AlMuaiqly_64kbps",
    "ar.minshawi": "Minshawy_Murattal_128kbps",
    "ar.husary": "Husary_128kbps",
    "ar.hudhaify": "Hudhaify_128kbps",
    "ar.shaatree": "Abu_Bakr_Ash-Shaatree_128kbps"
}

def get_ayah_audio_url(qari_key, surah_num, ayah_idx, ayah_global_num):
    if qari_key in EVERYAYAH_MAPPING:
        folder = EVERYAYAH_MAPPING[qari_key]
        return f"https://everyayah.com/data/{folder}/{surah_num:03d}{ayah_idx:03d}.mp3"
    elif qari_key == "ar.hanirifai":
        return f"https://cdn.islamic.network/quran/audio/192/ar.hanirifai/{ayah_global_num}.mp3"
    else:
        return f"https://cdn.islamic.network/quran/audio/128/{qari_key}/{ayah_global_num}.mp3"

def get_bismillah_audio_url(qari_key):
    if qari_key in EVERYAYAH_MAPPING:
        folder = EVERYAYAH_MAPPING[qari_key]
        return f"https://everyayah.com/data/{folder}/001001.mp3"
    elif qari_key == "ar.hanirifai":
        return "https://cdn.islamic.network/quran/audio/192/ar.hanirifai/1.mp3"
    else:
        return f"https://cdn.islamic.network/quran/audio/128/{qari_key}/1.mp3"

def render_video_engine(audio_path, output_path, title, text, template="nature_particles", slot_idx=None, qari="ar.alafasy", short_video=False, bg_image=None):
    audio_path = os.path.abspath(audio_path)
    output_path = os.path.abspath(output_path)
    work_dir = os.path.dirname(output_path)
    frames_dir = os.path.join(work_dir, "frames_perfect")
    os.makedirs(frames_dir, exist_ok=True)
    if qari not in QARI_REGISTRY and not str(qari).startswith("archive."):
        raise ValueError(f"BLOCKED: Unverified Qari '{qari}' rejected to prevent silent commercial fallback!")
    qari_key = qari
    qari_meta = QARI_REGISTRY.get(qari_key, {"name": qari_key, "short": qari_key})

    # Detect Surah number accurately
    surah_num = None
    for word in title.replace("(", " ").replace(")", " ").split():
        if word.isdigit():
            val = int(word)
            if 1 <= val <= 114:
                surah_num = val
                break

    # Look up authentic names from complete 114 Surahs catalog
    if surah_num and surah_num in SURAH_NAMES_ALL:
        surah_ar, surah_en = SURAH_NAMES_ALL[surah_num]
    else:
        # Clean title: strip numbers in parentheses like "(110)"
        clean_title = title
        if "(" in clean_title:
            clean_title = clean_title.split("(")[0].strip()
        surah_ar = "سُورَةُ ٱلْقُرْآنِ"
        surah_en = clean_title.upper()
        if not surah_en.startswith("SURAH"):
            surah_en = f"SURAH {surah_en}"

    # Load Tilawah TV Logo - Rock-solid absolute path discovery
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    candidate_logos = [
        os.path.join(root_dir, "tilawah_logo.png"),
        os.path.join(root_dir, "tilawah_tv_logo_hires.jpg"),
        r"C:\Users\Huzeif\Downloads\Quran-Voice-Clone\Quran-Voice-Clone\tilawah_logo.png",
        os.path.join(work_dir, "tilawah_logo.png"),
        os.path.join(os.getcwd(), "tilawah_logo.png")
    ]
    logo_file = next((p for p in candidate_logos if os.path.exists(p)), None)

    if logo_file:
        with open(logo_file, "rb") as lf:
            logo_b64 = base64.b64encode(lf.read()).decode("utf-8")
        logo_html = f"<img src='data:image/png;base64,{logo_b64}' class='channel-logo' alt='Tilawah TV' />"
    else:
        logo_html = "<div class='channel-logo-text'>TILAWAH TV</div>"

    # Parallel Quran metadata fetch
    data_ar, data_en, data_audio = fetch_quran_metadata_fast(surah_num) if surah_num else ([], [], [])

    audio_dir = os.path.join(work_dir, "ayah_audio")
    os.makedirs(audio_dir, exist_ok=True)

    total_ayahs = len(data_ar) if data_ar else 0
    if short_video and total_ayahs:
        # A concise opening segment pairs the first ten ayahs with a short source clip.
        total_ayahs = min(10, total_ayahs)
        data_ar = data_ar[:total_ayahs]
        data_en = data_en[:total_ayahs]
    ayah_files = []
    has_ayah_audio = False
    b_dur = 0.0
    ayah_durations = []
    if qari_key in EVERYAYAH_MAPPING or qari_key.startswith("ar."):
        download_tasks = []
        bismillah_mp3 = os.path.join(audio_dir, f"0_bismillah_{qari_key}.mp3")
        if surah_num not in (1, 9):
            bismillah_url = get_bismillah_audio_url(qari_key)
            download_tasks.append((bismillah_url, bismillah_mp3))

        if total_ayahs > 0:
            for idx in range(1, total_ayahs + 1):
                ayah_global_num = data_audio[idx - 1]["number"] if data_audio else idx
                ayah_mp3 = os.path.join(audio_dir, f"{idx}_{ayah_global_num}_{qari_key}.mp3")
                ayah_files.append((idx, ayah_mp3))
                ayah_url = get_ayah_audio_url(qari_key, surah_num, idx, ayah_global_num)
                download_tasks.append((ayah_url, ayah_mp3))

        # Download all in parallel
        with ThreadPoolExecutor(max_workers=8) as executor:
            list(executor.map(lambda t: download_audio_file(t[0], t[1]), download_tasks))

        # Probe durations in parallel
        with ThreadPoolExecutor(max_workers=8) as executor:
            b_dur = executor.submit(probe_duration, bismillah_mp3).result() if surah_num not in (1, 9) else 0.0
            dur_futures = [executor.submit(probe_duration, af[1]) for af in ayah_files]
            ayah_durations = [f.result() for f in dur_futures]
        has_ayah_audio = (len(ayah_files) > 0 and all(os.path.exists(af[1]) and os.path.getsize(af[1]) > 1000 for af in ayah_files))

    pure_candidates = [
        os.path.join(work_dir, "pure_surah_unclaimed.wav"),
        os.path.join(work_dir, f"pure_surah_{surah_en.lower()}_unclaimed.wav"),
        os.path.join(work_dir, "pure_surah_sajda_unclaimed.wav"),
        os.path.join(work_dir, "pure_surah_falaq_unclaimed.wav"),
    ]
    pure_unclaimed_wav = None
    for cand in pure_candidates:
        if os.path.exists(cand) and os.path.getsize(cand) > 1000:
            pure_unclaimed_wav = cand
            break

    # If pure_unclaimed_wav doesn't exist yet but we have base audio for qari_asad_attari, auto-synthesize VoiceStudio unclaimed master!
    if not pure_unclaimed_wav and qari_key == "qari_asad_attari" and os.path.exists(audio_path) and os.path.getsize(audio_path) > 1000:
        try:
            print("Auto-generating VoiceStudio unclaimed master audio from safe Qari Asad Attari archive...")
            target_unclaimed = os.path.join(work_dir, "pure_surah_unclaimed.wav")
            raw_data, raw_sr = sf.read(audio_path)
            if len(raw_data.shape) > 1:
                raw_data = raw_data[:, 0]
            
            # Shariah & Tajweed Safety: use ASR bounds to skip Ta'awwudh/Bismillah & trim Sadaqallahul-Azim
            best_split = None
            best_end = len(raw_data)
            try:
                from quran_asr_aligner import detect_surah_audio_bounds
                asr_start_s, asr_end_s = detect_surah_audio_bounds(audio_path, data_ar, surah_num)
                if asr_start_s is not None:
                    best_split = int(asr_start_s * raw_sr)
                if asr_end_s is not None and asr_end_s > (asr_start_s or 0) + 3.0:
                    best_end = min(len(raw_data), int(asr_end_s * raw_sr))
            except Exception as e_bounds:
                print("Notice in ASR bounds:", e_bounds)

            if best_split is None:
                if surah_num == 9 or surah_num == 1:
                    best_split = 0
                else:
                    start_search = int(6.0 * raw_sr)
                    end_search = min(len(raw_data), int(18.0 * raw_sr))
                    search_region = raw_data[start_search:end_search]
                    win = int(0.25 * raw_sr)
                    min_rms = 999
                    best_split = int(12.5 * raw_sr)
                    for idx in range(0, len(search_region) - win, int(0.05 * raw_sr)):
                        rms = np.sqrt(np.mean(search_region[idx:idx+win]**2))
                        if rms < min_rms:
                            min_rms = rms
                            best_split = start_search + idx + int(win / 2)

            raw_verses_tmp = os.path.join(work_dir, "raw_verses_auto.wav")
            sf.write(raw_verses_tmp, raw_data[best_split:best_end], raw_sr)
            
            from headless_voicestudio_converter import transform_audio_headless
            morphed_verses_tmp = os.path.join(work_dir, "morphed_verses_auto.wav")
            transform_audio_headless(raw_verses_tmp, morphed_verses_tmp, formant_ratio=0.88, target_sr=24000)
            
            clean_b_path = os.path.join(os.path.dirname(__file__), "..", "assets", "bismillah_vistafy.wav")
            b_data, b_sr = sf.read(clean_b_path)
            v_data, v_sr = sf.read(morphed_verses_tmp)
            
            # ECC Hardening: Ensure strict 1D array shapes before concatenate
            if len(b_data.shape) > 1: b_data = b_data[:, 0]
            if len(v_data.shape) > 1: v_data = v_data[:, 0]
            
            if surah_num in (1, 9):
                combined_auto = v_data
            else:
                combined_auto = np.concatenate([b_data, v_data])

            sf.write(target_unclaimed, combined_auto, 24000)
            pure_unclaimed_wav = target_unclaimed
            print("Successfully auto-generated pure unclaimed audio:", target_unclaimed)
        except Exception as e_auto:
            print("Notice auto-generating unclaimed audio:", e_auto)

    if pure_unclaimed_wav:
        audio_path = pure_unclaimed_wav

    known_bismillah_dur = None
    if pure_unclaimed_wav and surah_num not in (1, 9):
        clean_b_path = os.path.join(os.path.dirname(__file__), "..", "assets", "bismillah_vistafy.wav")
        if os.path.exists(clean_b_path):
            known_bismillah_dur = round(probe_duration(clean_b_path), 3)

    if not has_ayah_audio and os.path.exists(audio_path) and os.path.getsize(audio_path) > 1000:
        total_audio_dur = probe_duration(audio_path)
        # 1. Primary: ASR-Guided Arabic Word Alignment + Waqf pause snapping
        detected_b_dur, detected_ayah_durs = None, None
        try:
            from quran_asr_aligner import asr_align_ayah_durations
            detected_b_dur, detected_ayah_durs = asr_align_ayah_durations(
                audio_path, total_ayahs, surah_num, data_ar, known_bismillah_dur=known_bismillah_dur
            )
        except Exception as e_asr_a:
            print("ASR alignment fallback notice:", e_asr_a)

        # 2. Fallback: silence-based DP Waqf boundary detection
        if detected_b_dur is None or not detected_ayah_durs or len(detected_ayah_durs) != total_ayahs:
            detected_b_dur, detected_ayah_durs = detect_ayah_durations_silence(
                audio_path, total_ayahs, surah_num=surah_num, data_ar=data_ar, known_bismillah_dur=known_bismillah_dur
            )
        if detected_b_dur is not None and detected_ayah_durs and len(detected_ayah_durs) == total_ayahs:
            b_dur = detected_b_dur
            ayah_durations = detected_ayah_durs
            print(f"🎯 Intelligent Waqf Detection Sync: Bismillah={b_dur}s, First 5 Ayahs={ayah_durations[:5]}")
        else:
            raise RuntimeError(
                f"SYNC GATE ABORT: Both ASR and Silence DP alignment failed for Surah {surah_num} "
                f"({total_ayahs} ayahs); refusing blind word-count fallback to prevent out-of-sync video."
            )

            # Intelligent Tajweed & Word-Aware Duration Calculation
            weights = []
            for idx_a, a in enumerate(data_ar):
                txt = a["text"].replace("بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ", "").strip()
                words = len(txt.split())
                chars = len(txt)
                # Tajweed Madd Lazim rule for Muqatta'at (e.g. يس, الم, etc.)
                if (words <= 1 and chars <= 4) or (surah_num == 36 and idx_a == 0):
                    w = 3.2 # Exact recitation duration for Surah Yaseen Ayah 1
                else:
                    # Balanced blend of word count (pauses) and character count (speech time)
                    w = (words * 2.8) + (chars * 0.12)
                weights.append(max(w, 3.5))

            tot_w = sum(weights) or 1.0
            ayah_durations = [(w / tot_w) * rem_dur for w in weights]
            # Ensure no Ayah is below 3.5s minimum floor
            ayah_durations = [max(round(d, 3), 3.5) for d in ayah_durations]
            # Re-normalize to exact rem_dur so total duration perfectly equals audio duration
            if ayah_durations and sum(ayah_durations) > 0:
                scale_ratio = rem_dur / sum(ayah_durations)
                ayah_durations = [round(d * scale_ratio, 3) for d in ayah_durations]
            else:
                per_ayah = round(rem_dur / max(1, len(data_ar)), 3)
                ayah_durations = [per_ayah for _ in data_ar]

    preset_key = template if template in PRESETS_CONFIG else "nature_particles"
    cfg = PRESETS_CONFIG[preset_key]
    speed_factor = float(cfg.get("speed", 1.0))
    if speed_factor <= 0:
        speed_factor = 1.0

    slides = []
    if surah_num not in (1, 9) and b_dur > 0:
        scaled_b_dur = round(b_dur / speed_factor, 3)
        slides.append({
            "id": "sl_00_bismillah",
            "ar": "بِسۡمِ ٱللَّهِ ٱلرَّحۡمَـٰنِ ٱلرَّحِیمِ",
            "en": "In the name of Allah, the Entirely Merciful, the Especially Merciful.",
            "counter": "Bismillah",
            "duration": scaled_b_dur
        })

    if total_ayahs > 0:
        for idx in range(1, total_ayahs + 1):
            raw_ar = data_ar[idx - 1]["text"].strip()
            # Clean invisible UTF-8 BOM or zero-width spaces
            raw_ar = raw_ar.replace("\ufeff", "").replace("\u200b", "").strip()

            if surah_num == 1:
                # In Al-Fatiha, Ayah 1 IS Bismillah! Do NOT strip it.
                ar_text = raw_ar
            else:
                # In other Surahs, strip the unnumbered Bismillah if it was prepended to Ayah 1
                ar_text = raw_ar.replace("بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ", "").strip()

            en_text = data_en[idx - 1]["text"].strip()
            if en_text and en_text[-1] not in ".?!,:;":
                en_text += "."
            
            num_ar = to_arabic_num(idx)
            full_ar = f"{ar_text} <span class='ayah-marker'><svg class='ayah-rosette' viewBox='0 0 100 100' aria-hidden='true'><path d='M50 23 C44 7 34 8 32 19 C19 11 14 19 23 30 C8 31 10 42 22 47 C9 53 13 64 27 63 C18 75 27 82 39 71 C42 84 49 84 50 75 C51 84 58 84 61 71 C73 82 82 75 73 63 C87 64 91 53 78 47 C90 42 92 31 77 30 C86 19 81 11 68 19 C66 8 56 7 50 23 Z'/><circle cx='50' cy='52' r='29'/><circle cx='50' cy='52' r='25'/><path d='M39 19 C40 5 47 3 50 13 C53 3 60 5 61 19'/><circle cx='43' cy='10' r='5'/><circle cx='57' cy='10' r='5'/></svg><span class='ayah-digit'>{num_ar}</span></span>"
            raw_d = ayah_durations[idx - 1] if idx - 1 < len(ayah_durations) else 5.0
            scaled_d = round(raw_d / speed_factor, 3)

            slides.append({
                "id": f"sl_{idx:02d}",
                "ar": full_ar,
                "en": en_text,
                "counter": f"Ayah {idx}",
                "duration": scaled_d
            })
    else:
        # Fallback if offline
        raw_verses = [v.strip() for v in text.split("۝") if v.strip()] or [v.strip() for v in text.split("\n") if v.strip()]
        for idx, v in enumerate(raw_verses, 1):
            slides.append({
                "id": f"sl_{idx:02d}",
                "ar": v,
                "en": f"Ayah {idx}.",
                "counter": f"Ayah {idx}",
                "duration": round(5.5 / speed_factor, 3)
            })

    single_dur = sum(s["duration"] for s in slides)

    # Persist slide timeline for 100% accurate YouTube Chapters generation
    try:
        slides_data_path = os.path.join(work_dir, "slides_data.json")
        with open(slides_data_path, "w", encoding="utf-8") as sdf:
            json.dump({
                "surahNumber": surah_num,
                "surahEnglish": surah_en,
                "singleDur": single_dur,
                "slides": [{"id": s["id"], "duration": s["duration"], "counter": s["counter"]} for s in slides]
            }, sdf, indent=2)
    except Exception as e_sd:
        print("Notice saving slides_data.json:", e_sd)
    
    # 8+ MINUTE ZIKRULLAH MONETIZATION FORMULA (Target >= 480s for 3-5 Mid-Roll Ads)
    MIN_TARGET_DURATION = 1500.0
    repeat_count = 1
    if not short_video and single_dur < MIN_TARGET_DURATION and single_dur > 0:
        for c in [2, 3, 7, 11, 14, 15, 21, 33, 40, 50, 70, 100]:
            if c * single_dur >= MIN_TARGET_DURATION:
                repeat_count = c
                break
        if repeat_count == 1:
            repeat_count = max(1, int(math.ceil(MIN_TARGET_DURATION / single_dur)))

    final_video_duration = single_dur * repeat_count
    print(f"🎬 8+ Minute Formula: Single={single_dur:.1f}s | Repeat={repeat_count}x | Total Duration={final_video_duration:.1f}s ({final_video_duration/60:.1f} min)")

    # 1. Prepare base source audio for Neural Vocal Morphing
    # If audio_path is a full surah audio (> 120s), use it directly as the authoritative master
    clean_bismillah = os.path.join(os.path.dirname(__file__), "..", "assets", "bismillah_vistafy.wav")
    if not os.path.exists(clean_bismillah):
        raise RuntimeError("FATAL SECURITY BREACH: Master clean Bismillah (assets/bismillah_vistafy.wav) missing! Aborting to protect channel.")

    source_to_morph = audio_path
    if has_ayah_audio and len(ayah_files) == total_ayahs:
        single_pass_raw = os.path.join(work_dir, "single_pass_raw.wav")
        single_concat_file = os.path.join(work_dir, f"single_concat_{uuid.uuid4().hex[:8]}.txt")
        try:
            with open(single_concat_file, "w", encoding="utf-8") as sc_out:
                if surah_num not in (1, 9):
                    b_path = bismillah_mp3 if ("bismillah_mp3" in locals() and os.path.exists(bismillah_mp3)) else clean_bismillah
                    sc_clean = concat_quote(b_path)
                    sc_out.write(f"file '{sc_clean}'\n")
                for _, ap in ayah_files:
                    if os.path.exists(ap):
                        ap_clean = concat_quote(ap)
                        sc_out.write(f"file '{ap_clean}'\n")
            res_sp = subprocess.run([
                FFMPEG_EXE, "-y", "-f", "concat", "-safe", "0",
                "-i", single_concat_file, "-ar", "44100", "-ac", "1",
                single_pass_raw
            ], capture_output=True)
            if os.path.exists(single_concat_file):
                try: os.remove(single_concat_file)
                except: pass
            if res_sp.returncode == 0 and os.path.exists(single_pass_raw) and os.path.getsize(single_pass_raw) > 10000:
                source_to_morph = single_pass_raw
                print(f"✅ EveryAyah Per-Ayah Concatenation Successful: {single_pass_raw} ({probe_duration(single_pass_raw):.1f}s)")
        except Exception as es:
            print("Notice building single pass:", es)

    # 2. Prepare Full-Bandwidth 44.1kHz Natural Voice (Skip destructive 24kHz 0.88 STFT warp on zero-claim archive.* Qaris)
    morphed_single_path = os.path.join(work_dir, "morphed_recitation_single.wav")
    is_safe_natural_qari = str(qari_key).startswith("archive.") or qari_key == "qari_asad_attari"
    if pure_unclaimed_wav and os.path.exists(pure_unclaimed_wav) and source_to_morph == pure_unclaimed_wav:
        print(f"✅ Authoritative VoiceStudio Unclaimed Master Audio active ({pure_unclaimed_wav}). Using directly for broadcast!")
        shutil.copy2(pure_unclaimed_wav, morphed_single_path)
    elif is_safe_natural_qari:
        print(f"✅ Preserving 100% Natural Human 44.1kHz Voice for Zero-Claim Qari '{qari_key}' (No robotic 24kHz STFT warp)...")
        subprocess.run([
            FFMPEG_EXE, "-y", "-i", source_to_morph,
            "-vn", "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le",
            morphed_single_path
        ], capture_output=True, check=True)
    else:
        from headless_voicestudio_converter import transform_audio_headless
        transform_audio_headless(source_to_morph, morphed_single_path, formant_ratio=0.94, target_sr=44100)
    
    # HARD GATE CHECK: Verify source audio exists
    if not os.path.exists(morphed_single_path) or os.path.getsize(morphed_single_path) < 1000:
        raise RuntimeError(f"FATAL: Audio missing on {source_to_morph}.")

    # 3. Master Single Recitation Audio (Zikrullah TV Benchmark: Binaural Masjid Convolution + Warm EQ + Soft Ambient Bed)
    if slot_idx:
        update_slot_progress(slot_idx, 60, "Mastering Zikrullah-Matched Voice & Masjid Reverb")

    soundbeds = ensure_all_soundbeds()
    masjid_ir_path = ensure_masjid_impulse_response()
    bed_key = cfg.get("soundbed", "sanctuary_pad")
    soundbed_file = soundbeds.get(bed_key, soundbeds["sanctuary_pad"])
    soundbed_path = soundbed_file if (soundbed_file and os.path.exists(soundbed_file) and os.path.getsize(soundbed_file) > 1000) else None

    single_mastered_audio = os.path.join(work_dir, "single_mastered_audio.wav")
    reverb_voice_path = os.path.join(work_dir, "tmp_reverb_voice.wav")
    tiled_bed_path = os.path.join(work_dir, "tmp_tiled_bed.wav")

    # Apply true 2.0s Binaural Masjid Al-Haram Convolution Reverb (fast FFT convolution)
    voice_data, v_sr = sf.read(morphed_single_path)
    if v_sr != 44100:
        resampled_tmp = os.path.join(work_dir, "tmp_44k_voice.wav")
        subprocess.run([
            FFMPEG_EXE, "-y", "-i", morphed_single_path,
            "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le", resampled_tmp
        ], capture_output=True, check=True)
        voice_data, v_sr = sf.read(resampled_tmp)
        try: os.remove(resampled_tmp)
        except: pass
    if voice_data.ndim == 1:
        voice_data = np.stack([voice_data, voice_data], axis=1)

    ir_data, _ = sf.read(masjid_ir_path)
    if ir_data.ndim == 1:
        ir_data = np.stack([ir_data, ir_data], axis=1)

    wet_l = sig.fftconvolve(voice_data[:, 0], ir_data[:, 0], mode="full")[:len(voice_data)]
    wet_r = sig.fftconvolve(voice_data[:, 1], ir_data[:, 1], mode="full")[:len(voice_data)]
    pd_l, pd_r = int(0.025 * v_sr), int(0.033 * v_sr)
    if len(wet_l) > pd_r:
        wet_l = np.concatenate([np.zeros(pd_l), wet_l[:-pd_l]])
        wet_r = np.concatenate([np.zeros(pd_r), wet_r[:-pd_r]])
    mid_w = 0.5 * (wet_l + wet_r)
    side_w = 0.5 * (wet_l - wet_r) * 0.65
    wet_wide = np.stack([mid_w + side_w, mid_w - side_w], axis=1)
    voice_reverb = voice_data + 0.26 * wet_wide
    # Prevent clipping before FFmpeg mastering
    vr_peak = np.max(np.abs(voice_reverb))
    if vr_peak > 0.95:
        voice_reverb = voice_reverb / vr_peak * 0.95
    sf.write(reverb_voice_path, voice_reverb, v_sr, subtype="PCM_16")

    source_audio_dur = probe_duration(reverb_voice_path)
    print(f"🕌 Applying Zikrullah-Matched Masjid Mastering & '{bed_key}' Bed (Duration: {source_audio_dur:.1f}s)...")

    if soundbed_path:
        bed_data, _ = sf.read(soundbed_path)
        if bed_data.ndim == 1:
            bed_data = np.stack([bed_data, bed_data], axis=1)
        reps = int(np.ceil(len(voice_reverb) / max(1, len(bed_data)))) + 1
        bed_tiled = np.tile(bed_data, (reps, 1))[:len(voice_reverb)]
        sf.write(tiled_bed_path, bed_tiled, v_sr, subtype="PCM_16")

        filter_complex = (
            "[0:a]aresample=44100,aformat=channel_layouts=stereo:sample_rates=44100,"
            "highpass=f=85:poles=2,"
            "equalizer=f=135:width_type=q:width=1.1:g=2.8,"
            "equalizer=f=340:width_type=q:width=1.4:g=-3.8,"
            "equalizer=f=2800:width_type=q:width=1.6:g=-1.5,"
            "equalizer=f=6200:width_type=q:width=1.2:g=-3.2,"
            "equalizer=f=10500:width_type=q:width=0.9:g=1.6,"
            "acompressor=threshold=0.09:ratio=2.3:attack=20:release=320:makeup=1.5[voice];"
            "[1:a]highpass=f=180,lowpass=f=1500,volume=0.38[bed];"
            "[voice][bed]amix=inputs=2:duration=first:dropout_transition=2[mix];"
            "[mix]loudnorm=I=-13.5:TP=-1.5:LRA=8.5,aresample=44100[aout]"
        )
        audio_cmd = [
            FFMPEG_EXE, "-y",
            "-i", reverb_voice_path,
            "-i", tiled_bed_path,
            "-filter_complex", filter_complex,
            "-map", "[aout]",
            "-t", str(round(source_audio_dur, 3)),
            "-c:a", "pcm_s16le",
            single_mastered_audio
        ]
    else:
        filter_complex = (
            "[0:a]aresample=44100,aformat=channel_layouts=stereo:sample_rates=44100,"
            "highpass=f=85:poles=2,"
            "equalizer=f=135:width_type=q:width=1.1:g=2.8,"
            "equalizer=f=340:width_type=q:width=1.4:g=-3.8,"
            "equalizer=f=2800:width_type=q:width=1.6:g=-1.5,"
            "equalizer=f=6200:width_type=q:width=1.2:g=-3.2,"
            "equalizer=f=10500:width_type=q:width=0.9:g=1.6,"
            "acompressor=threshold=0.09:ratio=2.3:attack=20:release=320:makeup=1.5,"
            "loudnorm=I=-13.5:TP=-1.5:LRA=8.5,aresample=44100[aout]"
        )
        audio_cmd = [
            FFMPEG_EXE, "-y",
            "-i", reverb_voice_path,
            "-filter_complex", filter_complex,
            "-map", "[aout]",
            "-t", str(round(source_audio_dur, 3)),
            "-c:a", "pcm_s16le",
            single_mastered_audio
        ]

    res_a = subprocess.run(audio_cmd, capture_output=True, text=True)
    if res_a.returncode != 0:
        print("Audio mastering notice:", res_a.stderr[-400:])
    for tmp_a in (reverb_voice_path, tiled_bed_path):
        if os.path.exists(tmp_a):
            try: os.remove(tmp_a)
            except: pass

    single_audio_dur = probe_duration(single_mastered_audio)
    if single_audio_dur <= 0:
        single_audio_dur = probe_duration(morphed_single_path)
    print(f"✅ Single Master Audio Ready: {single_mastered_audio} (Exact Duration: {single_audio_dur:.3f}s)")

    # 4. Time-Lock Slide Durations to EXACT Single Audio Duration
    raw_total_dur = sum(s["duration"] for s in slides)
    if raw_total_dur > 0 and single_audio_dur > 0:
        scale_ratio = single_audio_dur / raw_total_dur
        for s in slides:
            s["duration"] = round(s["duration"] * scale_ratio, 3)
        # Adjust last slide so sum is bit-exact to single_audio_dur
        sum_scaled = sum(s["duration"] for s in slides)
        slides[-1]["duration"] = round(slides[-1]["duration"] + (single_audio_dur - sum_scaled), 3)

    single_dur = sum(s["duration"] for s in slides)
    print(f"🔒 Slide Timings Bit-Exact Locked to Audio: Slides={single_dur:.3f}s == Audio={single_audio_dur:.3f}s")

    # 4b. Automated Sync Verification Gate (blocks broken manual or autopilot renders before video encoding)
    verify_sync_alignment(
        morphed_single_path, slides, data_ar, surah_num, work_dir, output_path,
        known_bismillah_dur=known_bismillah_dur
    )

    # Update slides_data.json with locked timings
    try:
        slides_data_path = os.path.join(work_dir, "slides_data.json")
        with open(slides_data_path, "w", encoding="utf-8") as sdf:
            json.dump({
                "surahNumber": surah_num,
                "surahEnglish": surah_en,
                "singleDur": single_dur,
                "slides": [{"id": s["id"], "duration": s["duration"], "counter": s["counter"]} for s in slides]
            }, sdf, indent=2)
    except Exception as e_sd:
        print("Notice saving slides_data.json:", e_sd)

    # 5. Playwright Transparent Typography Rendering
    vid_w, vid_h = (1080, 1920) if short_video else (1920, 1080)
    container_w = 960 if short_video else 1500
    pill_max_w = 900 if short_video else 1120
    counter_bottom = 150 if short_video else 36
    intro_ar_px = 96 if short_video else 132
    intro_en_px = 26 if short_video else 34
    css = f"""
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      body {{
        width: {vid_w}px;
        height: {vid_h}px;
        background: transparent;
        color: #ffffff;
        font-family: 'Montserrat', sans-serif;
        position: relative;
        overflow: hidden;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
      }}
      .cinematic-vignette {{
        position: absolute;
        inset: 0;
        background: radial-gradient(ellipse at 50% 48%, rgba(0,0,0,.20) 0%, rgba(0,0,0,.34) 58%, rgba(0,0,0,.62) 100%);
        pointer-events: none;
      }}
      .cosmic-glow {{
        position: absolute;
        top: 25%;
        left: 50%;
        transform: translate(-50%, -50%);
        width: 900px;
        height: 550px;
        background: radial-gradient(ellipse at center, {cfg['glow_color']} 0%, rgba(0, 0, 0, 0.05) 55%, transparent 70%);
        filter: blur(50px);
        pointer-events: none;
      }}
      .channel-logo {{
        position: absolute;
        top: 30px;
        left: 38px;
        width: 190px;
        height: 150px;
        object-fit: contain;
        border-radius: 0;
        mix-blend-mode: screen;
        filter: drop-shadow(0 4px 14px rgba(0,0,0,.72));
        z-index: 5;
      }}
      .surah-header {{
        position: absolute;
        top: 42px;
        right: 56px;
        display: flex;
        flex-direction: column;
        align-items: center;
        filter: drop-shadow(0 3px 10px rgba(0,0,0,.9));
        z-index: 5;
      }}
      .surah-name-ar {{
        font-family: 'Amiri', serif;
        font-size: 57px;
        font-weight: 700;
        color: #ffffff;
        direction: rtl;
        line-height: 1.38;
        text-shadow: 0 2px 12px rgba(0,0,0,.95);
      }}
      .surah-name-en {{
        font-family: 'Montserrat', sans-serif;
        font-size: 16px;
        font-weight: 700;
        letter-spacing: 2.5px;
        color: #ffffff;
        text-transform: uppercase;
        margin-top: 14px;
        text-shadow: 0 2px 8px rgba(0,0,0,.85);
      }}
      .recitation-container {{
        width: {container_w}px;
        text-align: center;
        z-index: 2;
        padding: 0 40px;
        display: flex;
        flex-direction: column;
        align-items: center;
        margin-top: -20px;
      }}
      .arabic-verse {{
        font-family: 'Amiri', serif;
        font-size: 80px;
        line-height: 1.82;
        color: #ffffff;
        direction: rtl;
        font-weight: 700;
        text-shadow: 0 3px 18px rgba(0, 0, 0, 0.95);
        margin-bottom: 42px;
        width: 100%;
      }}
      .is-bismillah .arabic-verse {{
        font-size: 108px;
        line-height: 1.45;
        margin-bottom: 32px;
        text-shadow: 0 0 28px rgba(255, 226, 165, 0.45), 0 4px 20px rgba(0, 0, 0, 0.95);
      }}
      .bismillah-flare {{
        display: none;
        position: absolute;
        top: 44%;
        left: 50%;
        transform: translate(-50%, -50%);
        width: 1200px;
        height: 220px;
        background: radial-gradient(ellipse at center, rgba(255, 224, 160, 0.28) 0%, rgba(255, 210, 130, 0.08) 50%, transparent 72%);
        filter: blur(42px);
        pointer-events: none;
        z-index: 1;
      }}
      .is-bismillah .bismillah-flare {{
        display: block;
      }}
      .ayah-marker {{
        position: relative;
        display: inline-block;
        width: 1.65em;
        height: 1.65em;
        margin: 0 .16em;
        vertical-align: middle;
        transform: translateY(0.08em);
        font-size: .72em;
        line-height: 1;
        filter: drop-shadow(0 2px 7px rgba(0,0,0,.9));
      }}
      .ayah-rosette {{
        position: relative;
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        overflow: visible;
        fill: none;
        stroke: rgba(255,255,255,.98);
        stroke-width: 2.1;
        stroke-linecap: round;
        stroke-linejoin: round;
      }}
      .ayah-digit {{
        position: absolute;
        inset: 0;
        display: flex;
        align-items: center;
        justify-content: center;
        color: #fff;
        font-family: 'Amiri', serif;
        font-size: .9em;
        line-height: 1;
        text-shadow: 0 1px 3px rgba(0,0,0,.85);
      }}
      .translation-pill {{
        position: relative;
        padding: 2px 24px 10px;
        max-width: {pill_max_w}px;
      }}
      .translation-verse {{
        font-family: 'Montserrat', sans-serif;
        font-size: 38px;
        font-weight: 400;
        line-height: 1.32;
        color: #ffffff;
        text-shadow: 0 2px 10px rgba(0, 0, 0, 0.95);
        letter-spacing: .2px;
      }}
      .translation-verse strong {{ font-weight: 800; }}
      .ayah-counter {{
        position: absolute;
        bottom: {counter_bottom}px;
        left: 50%;
        transform: translateX(-50%);
        padding: 0;
        font-family: 'Great Vibes', cursive;
        font-size: 80px;
        color: rgba(255, 255, 255, 0.92);
        text-shadow: 0 2px 12px rgba(0,0,0,.92);
        z-index: 2;
      }}
      .counter-number {{ color: #d6d334; margin-left: 10px; }}
      .is-intro .surah-header,
      .is-intro .ayah-counter {{
        display: none;
      }}
      .is-intro .bismillah-flare {{
        display: block;
      }}
      .is-intro .arabic-verse {{
        font-size: {intro_ar_px}px !important;
        line-height: 1.4;
        margin-bottom: 24px;
        text-shadow: 0 0 30px rgba(255, 226, 165, 0.45), 0 4px 20px rgba(0, 0, 0, 0.95);
      }}
      .is-intro .translation-pill {{
        border: 2px solid rgba(255, 255, 255, 0.92);
        padding: 12px 36px;
        background: rgba(0, 0, 0, 0.18);
      }}
      .is-intro .translation-verse {{
        font-size: {intro_en_px}px !important;
        font-weight: 700;
        letter-spacing: 5px;
        text-transform: uppercase;
      }}
    """

    print("Rendering Transparent Typography Slides with Playwright...")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": vid_w, "height": vid_h})
            base_html = f"""<!DOCTYPE html>
            <html>
            <head>
              <meta charset='UTF-8'>
              <link href='https://fonts.googleapis.com/css2?family=Amiri:wght@700&family=Montserrat:wght@400;500;600;700;800&family=Great+Vibes&display=swap' rel='stylesheet'>
              <style>{css}</style>
            </head>
            <body>
              <div class='cinematic-vignette'></div>
              <div class='cosmic-glow'></div>
              <div class='bismillah-flare'></div>
              {logo_html}
              <div class='surah-header'>
                <div class='surah-name-ar'>{surah_ar}</div>
                <div class='surah-name-en'>{surah_en}</div>
              </div>
              <div class='recitation-container'>
                <div class='arabic-verse' id='ar-text'></div>
                <div class='translation-pill'>
                  <div class='translation-verse' id='en-text'></div>
                </div>
              </div>
              <div class='ayah-counter' id='counter-text'></div>
            </body>
            </html>"""
            page.set_content(base_html, wait_until="networkidle")

            bismillah_ov_path = os.path.join(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")), "assets", "bismillah_overlay.mp4")
            has_bismillah_ov = os.path.exists(bismillah_ov_path) and os.path.getsize(bismillah_ov_path) > 10000
            bismillah_window = None

            total_slides = len(slides)
            rendered_slides = []
            for idx, s in enumerate(slides, 1):
                if slot_idx:
                    pct = 20 + int((idx / total_slides) * 45)
                    update_slot_progress(slot_idx, pct, f"Generating Slide {idx}/{total_slides}")

                is_bismillah_slide = (
                    "bismillah" in s["id"].lower()
                    or "bismillah" in s["counter"].lower()
                    or "in the name of allah" in s["en"].lower()
                )
                if idx == 1 and is_bismillah_slide and s["duration"] >= 3.2:
                    intro_dur = min(1.5, round(s["duration"] * 0.28, 3))
                    # 1) Surah Intro Card
                    page.evaluate(f"""() => {{
                        document.body.classList.remove('is-bismillah');
                        document.body.classList.add('is-intro');
                        const arEl = document.getElementById('ar-text');
                        const enEl = document.getElementById('en-text');
                        arEl.style.clipPath = 'none';
                        arEl.style.fontSize = '{intro_ar_px}px';
                        enEl.style.fontSize = '{intro_en_px}px';
                        arEl.innerHTML = {json.dumps(surah_ar)};
                        enEl.innerHTML = {json.dumps(surah_en)};
                        document.getElementById('counter-text').innerHTML = '';
                    }}""")
                    intro_img = os.path.join(frames_dir, "surah_intro.png")
                    page.screenshot(path=intro_img, omit_background=True)
                    rendered_slides.append({"id": "surah_intro", "duration": intro_dur, "frame_path": intro_img})

                    # 2) Clean Centered Bismillah (uses real green-screen overlay if assets/bismillah_overlay.mp4 exists)
                    page.evaluate(f"""() => {{
                        document.body.classList.remove('is-intro');
                        document.body.classList.add('is-bismillah');
                        const arEl = document.getElementById('ar-text');
                        const enEl = document.getElementById('en-text');
                        arEl.style.fontSize = '108px';
                        enEl.style.fontSize = '38px';
                        arEl.style.clipPath = 'none';
                        arEl.style.webkitMaskImage = 'none';
                        arEl.style.maskImage = 'none';
                        arEl.style.visibility = {json.dumps('hidden' if has_bismillah_ov else 'visible')};
                        arEl.innerHTML = {json.dumps(s['ar'])};
                        enEl.innerHTML = {json.dumps(s['en'])};
                        document.getElementById('counter-text').innerHTML = {json.dumps(s['counter'])};
                    }}""")
                    b_dur = max(1.2, round(s["duration"] - intro_dur, 3))
                    if has_bismillah_ov:
                        bismillah_window = (intro_dur, round(intro_dur + b_dur, 3))
                    b_img = os.path.join(frames_dir, f"{s['id']}.png")
                    page.screenshot(path=b_img, omit_background=True)
                    rendered_slides.append({"id": s["id"], "duration": b_dur, "frame_path": b_img})
                    continue

                page.evaluate(f"""() => {{
                    document.body.classList.remove('is-intro');
                    const slideId = {json.dumps(s['id'])};
                    const counter = {json.dumps(s['counter'])};
                    const rawTranslation = {json.dumps(s['en'])};
                    const isBismillah = /bismillah/i.test(slideId) || /bismillah/i.test(counter) || /in the name of allah/i.test(rawTranslation);
                    document.body.classList.toggle('is-bismillah', isBismillah);
                    const arEl = document.getElementById('ar-text');
                    const enEl = document.getElementById('en-text');
                    arEl.style.visibility = 'visible';
                    arEl.style.clipPath = 'none';
                    arEl.style.webkitMaskImage = 'none';
                    arEl.style.maskImage = 'none';
                    arEl.innerHTML = {json.dumps(s['ar'])};
                    const safeTranslation = rawTranslation.replace(/[&<>]/g, ch => ({{'&':'&amp;','<':'&lt;','>':'&gt;'}}[ch]));
                    const emphasized = safeTranslation.replace(/\\b(Allah|Lord|Jinn|Humans?|Favours?|Favors?|Paradise|Hell|Created|Man|Taught|Speech|Sun|Moon|Stars|Trees|Heaven|Earth|Balance|Mercy|Blessings?|Seas?|Pearls|Ships|Disagreement|Gracious|Merciful)\\b/gi, '<strong>$1</strong>');
                    enEl.innerHTML = emphasized;
                    const match = counter.match(/^Ayah\\s+(\\d+)$/i);
                    document.getElementById('counter-text').innerHTML = match
                      ? `Ayah <span class='counter-number'>${{match[1]}}</span>`
                      : counter;

                    // Auto-fit long multi-line ayahs so they never overlap top header or bottom counter
                    const container = document.querySelector('.recitation-container');
                    let arSize = { 'isBismillah ? 90 : 72' if short_video else 'isBismillah ? 108 : 82' };
                    let enSize = { 30 if short_video else 38 };
                    const maxH = { 1050 if short_video else 660 };
                    arEl.style.fontSize = arSize + 'px';
                    enEl.style.fontSize = enSize + 'px';
                    while (container.getBoundingClientRect().height > maxH && arSize > 42) {{
                        arSize -= 4;
                        enSize = Math.max(22, enSize - 2);
                        arEl.style.fontSize = arSize + 'px';
                        enEl.style.fontSize = enSize + 'px';
                    }}
                }}""")
                img_path = os.path.join(frames_dir, f"{s['id']}.png")
                page.screenshot(path=img_path, omit_background=True)
                s["frame_path"] = img_path
                rendered_slides.append(s)
            slides = rendered_slides
        finally:
            browser.close()

    # 6. Smooth Ayah Dissolve Transitions (0.35s Blend via PIL)
    transitions_dir = os.path.join(frames_dir, "transitions")
    os.makedirs(transitions_dir, exist_ok=True)
    TRANSITION_DUR = 0.35
    NUM_BLEND_STEPS = 7
    STEP_DUR = round(TRANSITION_DUR / NUM_BLEND_STEPS, 4)

    single_concat_lines = []
    for i in range(len(slides)):
        curr_s = slides[i]
        curr_img = Image.open(curr_s["frame_path"]).convert("RGBA")
        curr_clean = concat_quote(curr_s["frame_path"])

        if i < len(slides) - 1:
            next_s = slides[i + 1]
            if curr_s["id"].startswith("bismillah_wipe_") and next_s["id"].startswith("bismillah_wipe_"):
                single_concat_lines.append(f"file '{curr_clean}'\nduration {curr_s['duration']}\n")
                continue
            next_img = Image.open(next_s["frame_path"]).convert("RGBA")
            main_dur = max(0.5, round(curr_s["duration"] - TRANSITION_DUR, 3))
            single_concat_lines.append(f"file '{curr_clean}'\nduration {main_dur}\n")

            for step in range(1, NUM_BLEND_STEPS + 1):
                alpha = step / (NUM_BLEND_STEPS + 1)
                blended = Image.blend(curr_img, next_img, alpha)
                blend_filename = f"trans_{curr_s['id']}_to_{next_s['id']}_step{step}.png"
                blend_path = os.path.join(transitions_dir, blend_filename)
                blended.save(blend_path)
                clean_blend = concat_quote(blend_path)
                single_concat_lines.append(f"file '{clean_blend}'\nduration {STEP_DUR}\n")
        else:
            single_concat_lines.append(f"file '{curr_clean}'\nduration {curr_s['duration']}\n")
            single_concat_lines.append(f"file '{curr_clean}'\n")

    single_concat_file = os.path.join(work_dir, f"single_concat_{uuid.uuid4().hex[:8]}.txt")
    with open(single_concat_file, "w", encoding="utf-8") as sc_out:
        sc_out.writelines(single_concat_lines)

    # 7. Prepare Unique Zero-Repeat Moving Video Loop Background(s)
    job_id = os.path.basename(work_dir)
    scene_count = 3 if single_audio_dur >= 90.0 else 1
    scene_imgs = ([bg_image] if bg_image else
                  pick_scene_sequence(preset_key=preset_key, job_id=job_id, surah_num=surah_num, slot_idx=slot_idx, count=scene_count))
    primary_bg_img = scene_imgs[0] if scene_imgs else None
    scene_loop_paths = []
    for bg_img in scene_imgs:
        lp = generate_loop_for_image(bg_img)
        if lp and os.path.exists(lp):
            scene_loop_paths.append(lp)

    if not scene_loop_paths:
        fallback_loop = generate_loop(preset_key)
        if not fallback_loop or not os.path.exists(fallback_loop):
            root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
            fallback_loop = os.path.join(root_dir, "assets", "video_bgs", cfg.get("video_loop", "nature_particles_loop.mp4"))
        scene_loop_paths = [fallback_loop]

    # Persist chosen background image into job.json so thumbnail stays matched & unique
    job_json_path = os.path.join(work_dir, "job.json")
    if os.path.exists(job_json_path) and primary_bg_img:
        try:
            with open(job_json_path, "r", encoding="utf-8") as jf:
                jdata = json.load(jf)
            jdata["bgImage"] = primary_bg_img
            jdata["bgScenes"] = scene_imgs
            with open(job_json_path, "w", encoding="utf-8") as jf:
                json.dump(jdata, jf, indent=2, ensure_ascii=False)
        except Exception:
            pass

    print(f"🌄 Unique Background Scenes for {job_id}: {scene_imgs}")

    # Create bg_concat to rotate seamlessly across unique background loops covering single_audio_dur
    bg_loop_dur = probe_duration(scene_loop_paths[0]) or 15.0
    bg_repeats = max(2, int(math.ceil(single_audio_dur / bg_loop_dur)) + 1)
    bg_concat_file = os.path.join(work_dir, f"bg_concat_{uuid.uuid4().hex[:8]}.txt")
    with open(bg_concat_file, "w", encoding="utf-8") as bg_f:
        # Hold each scene for ~4 loops (60s) before switching to next scene for peaceful variety
        loops_per_scene = 4
        for rep_idx in range(bg_repeats):
            scene_idx = (rep_idx // loops_per_scene) % len(scene_loop_paths)
            clean_bg = concat_quote(scene_loop_paths[scene_idx])
            bg_f.write(f"file '{clean_bg}'\n")

    # 8. Render 1 Single Perfect Master Loop (Cycle 1) with Live Motion BG & Overlay
    if slot_idx:
        update_slot_progress(slot_idx, 80, "Rendering Single Master Loop")

    single_loop_master = os.path.join(work_dir, f"single_loop_master_{uuid.uuid4().hex[:8]}.mp4")
    print(f"🎬 Rendering Single Master Loop ({single_audio_dur:.2f}s, {vid_w}x{vid_h}) with Live Motion BG & Overlay...")
    bg_scale_vf = f"[0:v]scale={vid_w}:{vid_h}:force_original_aspect_ratio=increase,crop={vid_w}:{vid_h},setsar=1[bg]"
    ov_w = 920 if short_video else 1320
    ov_y_off = 140 if short_video else 125
    if bismillah_window and has_bismillah_ov:
        b_start, b_end = bismillah_window
        ov_dur = probe_duration(bismillah_ov_path) or 10.0
        b_span = max(1.0, b_end - b_start)
        # Finish full calligraphy at ~65% of b_span so complete Bismillah holds cleanly before Ayah 2
        speed_scale = min(1.0, (b_span * 0.65) / ov_dur)
        v_filter = (
            f"{bg_scale_vf};"
            f"[bg][1:v]overlay=0:0[base];"
            f"[3:v]crop=iw-40:ih-20:20:10,scale={ov_w}:-1,format=rgba,colorkey=0x00B83D:0.32:0.12,"
            f"lutrgb=r='255-val':g='255-val':b='255-val',"
            f"setpts=(PTS-STARTPTS)*{speed_scale:.4f}+{b_start:.3f}/TB[bis];"
            f"[base][bis]overlay=(W-w)/2:(H-h)/2-{ov_y_off}:enable='between(t,{b_start:.3f},{b_end:.3f})'[v_out]"
        )
        cmd_single = [
            FFMPEG_EXE, "-y",
            "-f", "concat", "-safe", "0", "-i", bg_concat_file,
            "-f", "concat", "-safe", "0", "-i", single_concat_file,
            "-i", single_mastered_audio,
            "-i", bismillah_ov_path,
            "-filter_complex", v_filter,
            "-map", "[v_out]",
            "-map", "2:a",
            "-c:v", "libx264", "-preset", "fast", "-profile:v", "high", "-level", "4.1",
            "-crf", "20",
            "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
            "-t", f"{single_audio_dur:.3f}",
            single_loop_master
        ]
    else:
        cmd_single = [
            FFMPEG_EXE, "-y",
            "-f", "concat", "-safe", "0", "-i", bg_concat_file,
            "-f", "concat", "-safe", "0", "-i", single_concat_file,
            "-i", single_mastered_audio,
            "-filter_complex", f"{bg_scale_vf};[bg][1:v]overlay=0:0[v_out]",
            "-map", "[v_out]",
            "-map", "2:a",
            "-c:v", "libx264", "-preset", "fast", "-profile:v", "high", "-level", "4.1",
            "-crf", "20",
            "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
            "-t", f"{single_audio_dur:.3f}",
            single_loop_master
        ]
    res_s = subprocess.run(cmd_single, capture_output=True, text=True)
    if res_s.returncode != 0 or not os.path.exists(single_loop_master):
        print("Error rendering single loop master:", res_s.stderr)
        raise RuntimeError("Failed to render single loop master video.")

    print(f"✅ Single Master Loop created successfully: {single_loop_master}")

    # 9. 8+ Minute Zero-Drift Multiplexed Container Looping
    if slot_idx:
        update_slot_progress(slot_idx, 85, "Multiplexing Zero-Drift 8+ Minute Container")

    if repeat_count > 1:
        multiplex_file = os.path.join(work_dir, f"concat_multiplex_{uuid.uuid4().hex[:8]}.txt")
        with open(multiplex_file, "w", encoding="utf-8") as mp_f:
            clean_master = concat_quote(single_loop_master)
            for _ in range(repeat_count):
                mp_f.write(f"file '{clean_master}'\n")

        cmd_multiplex = [
            FFMPEG_EXE, "-y",
            "-f", "concat", "-safe", "0",
            "-i", multiplex_file,
            "-c", "copy",
            "-movflags", "+faststart",
            output_path
        ]
        print(f"🔄 Multiplexing container {repeat_count}x with stream copy (-c copy) for 0.000s drift...")
        res = subprocess.run(cmd_multiplex, capture_output=True, text=True)
        if os.path.exists(multiplex_file):
            try: os.remove(multiplex_file)
            except: pass
    else:
        shutil.copy2(single_loop_master, output_path)
        res = subprocess.CompletedProcess(args=[], returncode=0)
    
    # Safe Windows file cleanup
    for tmp_txt in [single_concat_file, bg_concat_file]:
        try:
            if os.path.exists(tmp_txt):
                os.remove(tmp_txt)
        except Exception:
            pass

    print("Video render result code:", res.returncode)
    if res.returncode == 0:
        if slot_idx:
            update_slot_progress(slot_idx, 90, "Rendering 1080p Master Thumbnail & SEO Kit")
        try:
            sys.path.insert(0, os.path.dirname(__file__))
            from generate_youtube_package import generate_youtube_package
            job_id = os.path.basename(work_dir)
            if job_id.startswith("job_"):
                generate_youtube_package(job_id, preset=preset_key, reciter_name=qari_meta["name"], repeat_count=repeat_count, single_dur=single_dur, bg_image=primary_bg_img)
        except Exception as e:
            print("Notice: YouTube package auto-generation:", e)

        # Automatic Disk Space Purge: Delete slide frames and intermediate WAVs to eliminate bloat
        try:
            if os.path.exists(frames_dir):
                shutil.rmtree(frames_dir, ignore_errors=True)
            if os.path.exists(single_mastered_audio):
                os.remove(single_mastered_audio)
            if os.path.exists(single_loop_master):
                os.remove(single_loop_master)
            if os.path.exists(morphed_single_path):
                os.remove(morphed_single_path)
            
            # Prune temporary intermediate morphed and raw verses
            for tmp_f in ["raw_verses_auto.wav", "morphed_verses_auto.wav", "raw_verses_al-maaida.wav", "single_pass_raw.wav"]:
                p_tmp = os.path.join(work_dir, tmp_f)
                if os.path.exists(p_tmp):
                    try: os.remove(p_tmp)
                    except: pass

            audio_dir = os.path.join(work_dir, "ayah_audio")
            if os.path.exists(audio_dir):
                shutil.rmtree(audio_dir, ignore_errors=True)
            print("🧹 Post-render cleanup complete: All intermediate frames & WAVs purged from disk.")
        except Exception as ce:
            print("Notice during post-render cleanup:", ce)

        if slot_idx:
            update_slot_progress(slot_idx, 100, "Ready for Broadcast")
    return res.returncode == 0

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--audio", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--text", default="")
    parser.add_argument("--template", default="nature_particles")
    parser.add_argument("--slot-idx", type=int, default=None)
    parser.add_argument("--qari", default="ar.alafasy")
    parser.add_argument("--short", action="store_true", help="Render one concise pass without the channel's 8-minute repeat formula")
    parser.add_argument("--bg", default=None, help="Optional background image filename in assets/thumbnail_bgs")
    args = parser.parse_args()
    ok = render_video_engine(args.audio, args.output, args.title, args.text, args.template, slot_idx=args.slot_idx, qari=args.qari, short_video=args.short, bg_image=args.bg)
    sys.exit(0 if ok else 1)
