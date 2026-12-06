import os
import re
from math import gcd
from difflib import SequenceMatcher
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

_WHISPER_MODEL = None

_AR_DIACRITICS_RE = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
_AR_NON_LETTERS_RE = re.compile(r"[^\u0621-\u064A\s]")


def normalize_arabic(text: str) -> str:
    if not text:
        return ""
    t = _AR_DIACRITICS_RE.sub("", text)
    t = (
        t.replace("أ", "ا")
        .replace("إ", "ا")
        .replace("آ", "ا")
        .replace("ٱ", "ا")
        .replace("ى", "ي")
        .replace("ة", "ه")
        .replace("ؤ", "و")
        .replace("ئ", "ي")
    )
    t = _AR_NON_LETTERS_RE.sub(" ", t)
    return " ".join(t.split())


def _get_whisper_model():
    global _WHISPER_MODEL
    if _WHISPER_MODEL is None:
        from faster_whisper import WhisperModel
        _WHISPER_MODEL = WhisperModel("base", device="cpu", compute_type="int8")
    return _WHISPER_MODEL


def _load_audio_16k(audio_path: str):
    data, sr = sf.read(audio_path)
    if len(data.shape) > 1:
        data = data[:, 0]
    dur = len(data) / sr
    if sr != 16000:
        g = gcd(16000, sr)
        audio_16k = resample_poly(data, 16000 // g, sr // g).astype(np.float32)
    else:
        audio_16k = data.astype(np.float32)
    return audio_16k, data, sr, dur


def _find_quiet_runs(data: np.ndarray, sr: int, min_gap_s: float = 0.22):
    chunk_ms = 50
    chunk_size = int(sr * chunk_ms / 1000)
    rms = np.array([
        np.sqrt(np.mean(data[i:i + chunk_size] ** 2))
        for i in range(0, len(data), chunk_size)
    ])
    med_rms = float(np.median(rms))
    quiet_thresh = max(0.02, min(0.045, med_rms * 0.28))
    is_quiet = rms < quiet_thresh
    quiet_runs = []
    start = None
    for i, q in enumerate(is_quiet):
        if q and start is None:
            start = i
        elif not q and start is not None:
            st = start * chunk_ms / 1000.0
            en = i * chunk_ms / 1000.0
            if en - st >= min_gap_s:
                quiet_runs.append((st, en, (st + en) / 2.0))
            start = None
    if start is not None:
        st = start * chunk_ms / 1000.0
        en = len(rms) * chunk_ms / 1000.0
        if en - st >= min_gap_s:
            quiet_runs.append((st, en, (st + en) / 2.0))
    return quiet_runs, rms, chunk_ms


def transcribe_arabic_words(audio_path: str, initial_prompt: str = ""):
    audio_16k, raw_data, sr, dur = _load_audio_16k(audio_path)
    model = _get_whisper_model()
    segments, _ = model.transcribe(
        audio_16k,
        language="ar",
        word_timestamps=True,
        vad_filter=False,
        condition_on_previous_text=False,
        initial_prompt=initial_prompt or None,
    )
    words = []
    for seg in segments:
        if not seg.words:
            continue
        for w in seg.words:
            nw = normalize_arabic(w.word)
            if nw:
                words.append({
                    "start": float(w.start),
                    "end": float(w.end),
                    "raw": w.word.strip(),
                    "norm": nw,
                })
    return words, raw_data, sr, dur


def _is_sadaqallah_tail(words):
    """Detect trailing 'صدق الله العظيم' and return exact index of 'صدق' if present."""
    if len(words) < 2:
        return None
    tail_start = max(0, len(words) - 6)
    for idx in range(tail_start, len(words) - 1):
        w_norm = words[idx]["norm"]
        if "صدق" in w_norm or SequenceMatcher(None, "صدق", w_norm).ratio() >= 0.65:
            rest_txt = "".join(w["norm"] for w in words[idx + 1:])
            if "الله" in rest_txt or "عظيم" in rest_txt:
                return idx
    return None


def _snap_to_pause_end(target_t: float, quiet_runs, min_t: float, max_t: float, max_dist: float = 1.2) -> float:
    best_t = target_t
    best_d = max_dist
    for st, en, mid in quiet_runs:
        if en <= min_t or st >= max_t:
            continue
        # Prefer pause end (next ayah onset), or midpoint if target is inside the pause
        cand = en if abs(en - target_t) <= abs(mid - target_t) else mid
        d = min(abs(en - target_t), abs(st - target_t), abs(mid - target_t))
        if st <= target_t <= en:
            cand = en
            d = 0.0
        if d < best_d:
            best_d = d
            best_t = cand
    return round(best_t, 3)


def _snap_to_pause_mid(target_t: float, quiet_runs, max_dist: float = 1.2) -> float:
    best_t = target_t
    best_d = max_dist
    for st, en, mid in quiet_runs:
        d = 0.0 if (st <= target_t <= en) else min(abs(en - target_t), abs(st - target_t), abs(mid - target_t))
        if d < best_d:
            best_d = d
            best_t = mid
    return round(best_t, 3)


def _clean_ayah_texts(data_ar, surah_num):
    cleaned = []
    for idx, a in enumerate(data_ar):
        txt = a["text"].replace("\ufeff", "").replace("\u200b", "").strip()
        if surah_num != 1:
            txt = txt.replace("بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ", "").strip()
        cleaned.append(normalize_arabic(txt))
    return cleaned


def detect_surah_audio_bounds(audio_path: str, data_ar, surah_num: int):
    """
    Uses Arabic ASR + pause snapping to find exact (start_sec, end_sec) of the
    actual Surah verses in continuous Qari audio:
      - Skips Ta'awwudh ('أعوذ بالله...') and Bismillah (unless Surah 1) at the start.
      - Trims trailing 'صدق الله العظيم' at the end.
    """
    try:
        ayah_norms = _clean_ayah_texts(data_ar, surah_num)
        prompt = " ".join(ayah_norms[:8]) + " صدق الله العظيم"
        words, raw_data, sr, dur = transcribe_arabic_words(audio_path, initial_prompt=prompt)
        if not words:
            return None, None

        quiet_runs, _, _ = _find_quiet_runs(raw_data, sr, min_gap_s=0.20)

        # 1. End bound: trim Sadaqallahul-Azim if present, or trailing audio >2s after last word
        end_sec = dur
        sad_idx = _is_sadaqallah_tail(words)
        if sad_idx is not None and sad_idx > 0:
            prev_end = words[sad_idx - 1]["end"]
            sad_start = words[sad_idx]["start"]
            mid_gap = (prev_end + sad_start) / 2.0
            end_sec = _snap_to_pause_mid(mid_gap, quiet_runs, max_dist=1.5)
            end_sec = min(dur, max(prev_end + 0.25, end_sec))
        elif dur - words[-1]["end"] > 2.0:
            last_end = words[-1]["end"]
            end_sec = _snap_to_pause_mid(last_end + 0.35, quiet_runs, max_dist=1.5)
            end_sec = min(dur, max(last_end + 0.25, end_sec))

        # 2. Start bound: skip Ta'awwudh (and Bismillah for surahs != 1)
        start_sec = 0.0
        if ayah_norms:
            # Look for the best start word index where ayah_1 begins
            first_ayah_compact = ayah_norms[0].replace(" ", "")
            first_word_target = ayah_norms[0].split()[0] if ayah_norms[0].split() else ""
            taawwudh_words = {"اعوذ", "بالله", "بلله", "من", "الشيطان", "الشيقان", "الرجيم", "الرجين"}
            bismillah_words = {"بسم", "يسم", "الله", "الرحمن", "الرحمان", "الرحيم"}
            skip_words = taawwudh_words if surah_num == 1 else (taawwudh_words | bismillah_words)
            # Scan words in the first 22 seconds to find where Ayah 1 starts
            best_idx = None
            best_score = 0.0
            for i, w in enumerate(words):
                if w["start"] > 22.0:
                    break
                if w["norm"] in skip_words:
                    # Note: Surah Al-Falaq/An-Nas Ayah 1 has "اعوذ" AFTER "قل"!
                    if w["norm"] in ("اعوذ", "بلله", "بالله") and i > 0 and words[i - 1]["norm"].startswith("قل"):
                        pass
                    else:
                        continue
                # Score window of next few words against first_ayah_compact
                win_txt = "".join(x["norm"] for x in words[i:min(len(words), i + len(ayah_norms[0].split()) + 1)])
                sim = SequenceMatcher(None, first_ayah_compact, win_txt).ratio()
                if first_word_target and SequenceMatcher(None, first_word_target, w["norm"]).ratio() >= 0.65:
                    sim += 0.20
                if sim > best_score:
                    best_score = sim
                    best_idx = i

            if best_idx is not None and best_idx > 0 and best_score >= 0.45:
                prev_end = words[best_idx - 1]["end"]
                a1_start = words[best_idx]["start"]
                mid_gap = (prev_end + a1_start) / 2.0
                start_sec = _snap_to_pause_mid(mid_gap, quiet_runs, max_dist=1.5)
                start_sec = max(0.0, min(a1_start - 0.08, start_sec))

        print(f"🎙️ ASR Surah Bounds: start={start_sec:.3f}s, end={end_sec:.3f}s (total={dur:.3f}s)")
        return round(start_sec, 3), round(end_sec, 3)
    except Exception as e:
        print("Notice in detect_surah_audio_bounds:", e)
        return None, None


def _dp_align_words_to_ayahs(words, ayah_norms):
    """
    Aligns M transcribed words to N Arabic ayahs using character-level SequenceMatcher DP.
    Returns list of N (start_word_idx, end_word_idx_exclusive).
    """
    N = len(ayah_norms)
    M = len(words)
    if N == 0 or M < N:
        return None

    ayah_compacts = [a.replace(" ", "") for a in ayah_norms]
    word_norms = [w["norm"] for w in words]

    # Expected word counts per ayah to bound search window
    exp_wc = [max(1, len(a.split())) for a in ayah_norms]
    tot_ew = sum(exp_wc) or 1

    dp = np.full((N + 1, M + 1), -1e9)
    parent = np.full((N + 1, M + 1), -1, dtype=int)
    dp[0][0] = 0.0

    for i in range(1, N + 1):
        target = ayah_compacts[i - 1]
        ew = exp_wc[i - 1]
        min_len = max(1, int(ew * 0.4))
        max_len = max(min_len + 3, int(ew * 2.2) + 3)
        for j in range(i, M - (N - i) + 1):
            k_min = max(i - 1, j - max_len)
            k_max = j - 1
            for k in range(k_min, k_max + 1):
                if dp[i - 1][k] <= -1e8:
                    continue
                seg_txt = "".join(word_norms[k:j])
                sim = SequenceMatcher(None, target, seg_txt).ratio()
                # Length prior
                len_ratio = len(seg_txt) / max(1, len(target))
                len_pen = abs(len_ratio - 1.0) * 0.25
                score = dp[i - 1][k] + sim - len_pen
                if score > dp[i][j]:
                    dp[i][j] = score
                    parent[i][j] = k

    if dp[N][M] <= -1e8:
        return None

    spans = [None] * N
    curr = M
    for i in range(N, 0, -1):
        prev = int(parent[i][curr])
        spans[i - 1] = (prev, curr)
        curr = prev
    return spans


def asr_align_ayah_durations(audio_path: str, total_ayahs: int, surah_num: int, data_ar, known_bismillah_dur=None):
    """
    Aligns audio_path to Bismillah + Ayah 1..N using faster-whisper Arabic word
    timestamps + DP text matching + Waqf pause snapping.
    """
    try:
        info = sf.info(audio_path)
        if info.duration > 600.0 or total_ayahs > 120:
            return None, None
        ayah_norms = _clean_ayah_texts(data_ar, surah_num)
        if len(ayah_norms) != total_ayahs:
            return None, None

        prompt = " ".join(ayah_norms[:8])
        words, raw_data, sr, dur = transcribe_arabic_words(audio_path, initial_prompt=prompt)
        if len(words) < total_ayahs:
            return None, None

        quiet_runs, _, _ = _find_quiet_runs(raw_data, sr, min_gap_s=0.22)

        # Strip trailing Sadaqallahul-Azim from word list if present
        sad_idx = _is_sadaqallah_tail(words)
        if sad_idx is not None and sad_idx >= total_ayahs:
            words = words[:sad_idx]

        # Separate Bismillah words
        if surah_num in (1, 9):
            b_end = 0.0
            ayah_words = words
        elif known_bismillah_dur is not None and known_bismillah_dur > 0:
            b_end = round(float(known_bismillah_dur), 3)
            ayah_words = [w for w in words if w["end"] > b_end + 0.15]
        else:
            # Check if opening actually contains Bismillah/Ta'awwudh before Ayah 1
            opening_bismillah_words = {"اعوذ", "بالله", "بلله", "من", "الشيطان", "الشيقان", "الرجيم", "الرجين", "بسم", "يسم", "الله", "الرحمن", "الرحمان", "الرحيم"}
            has_opening_bismillah = any(
                w["norm"] in ("بسم", "يسم", "الرحمن", "الرحمان", "الرحيم")
                for w in words[:8] if w["start"] <= 7.0
            )
            if not has_opening_bismillah:
                b_end = 0.0
                ayah_words = words
            else:
                # Find the end of opening Bismillah (first non-Bismillah/Ta'awwudh word within 15s)
                first_ayah_compact = ayah_norms[0].replace(" ", "")
                best_idx = 0
                best_score = -1.0
                for i, w in enumerate(words):
                    if w["start"] > 15.0:
                        break
                    if w["norm"] in opening_bismillah_words:
                        if w["norm"] in ("اعوذ", "بلله", "بالله") and i > 0 and words[i - 1]["norm"].startswith("قل"):
                            pass
                        else:
                            continue
                    win_txt = "".join(x["norm"] for x in words[i:min(len(words), i + len(ayah_norms[0].split()) + 1)])
                    sim = SequenceMatcher(None, first_ayah_compact, win_txt).ratio()
                    if sim > best_score:
                        best_score = sim
                        best_idx = i
                if best_idx > 0:
                    raw_b_end = (words[best_idx - 1]["end"] + words[best_idx]["start"]) / 2.0
                    b_end = _snap_to_pause_end(raw_b_end, quiet_runs, 2.5, 15.0, max_dist=1.5)
                    ayah_words = words[best_idx:]
                else:
                    b_end = 0.0
                    ayah_words = words

        spans = _dp_align_words_to_ayahs(ayah_words, ayah_norms)
        if not spans:
            return None, None

        # Compute boundaries between Ayah i and Ayah i+1, snapped to real Waqf pauses
        boundaries = [b_end]
        for i in range(total_ayahs - 1):
            w_end_t = ayah_words[spans[i][1] - 1]["end"]
            w_next_t = ayah_words[spans[i + 1][0]]["start"]
            raw_mid = (w_end_t + w_next_t) / 2.0
            snapped = _snap_to_pause_end(raw_mid, quiet_runs, boundaries[-1] + 0.8, dur - 0.5, max_dist=1.2)
            if snapped <= boundaries[-1] + 0.8:
                snapped = round(max(boundaries[-1] + 1.0, raw_mid), 3)
            boundaries.append(snapped)
        boundaries.append(round(dur, 3))

        ayah_durs = [round(boundaries[i + 1] - boundaries[i], 3) for i in range(total_ayahs)]
        print(f"🧠 ASR-Guided Quran Alignment: Bismillah={b_end}s, Ayahs={ayah_durs[:6]}{'...' if len(ayah_durs) > 6 else ''}")
        return b_end, ayah_durs
    except Exception as e:
        print("Notice in asr_align_ayah_durations:", e)
        return None, None


def asr_check_slide_alignment(audio_path: str, slides, data_ar, surah_num: int):
    """
    Verifies locked slide timestamps against faster-whisper Arabic transcription.
    Returns (warnings, failures).
    """
    warnings = []
    failures = []
    try:
        info = sf.info(audio_path)
        if info.duration > 600.0 or len(slides) > 121:
            return warnings, failures
        ayah_norms = _clean_ayah_texts(data_ar, surah_num)
        prompt = " ".join(ayah_norms[:8])
        words, _, _, _ = transcribe_arabic_words(audio_path, initial_prompt=prompt)
        if not words:
            return warnings, failures

        # 1. Fail if Sadaqallahul-Azim appears in any slide
        sad_idx = _is_sadaqallah_tail(words)
        if sad_idx is not None:
            failures.append(f"Untrimmed 'Sadaqallahul-Azim' detected at {words[sad_idx]['start']:.2f}s")

        # 2. Check each Ayah slide's transcribed words against expected Ayah vs neighbors
        ayah_slides = [s for s in slides if s["id"] != "sl_00_bismillah"]
        t_cursor = 0.0
        for s in slides:
            start_t = t_cursor
            end_t = t_cursor + s["duration"]
            t_cursor = end_t
            if s["id"] == "sl_00_bismillah":
                continue
            a_idx = ayah_slides.index(s)
            if a_idx >= len(ayah_norms):
                continue

            # Words whose midpoint falls inside this slide
            seg_words = [
                w["norm"] for w in words
                if start_t - 0.15 <= ((w["start"] + w["end"]) / 2.0) <= end_t + 0.15
            ]
            seg_txt = "".join(seg_words)
            if not seg_txt:
                warnings.append(f"No Arabic speech detected inside {s['id']} ({start_t:.2f}s-{end_t:.2f}s)")
                continue

            exp_txt = ayah_norms[a_idx].replace(" ", "")
            sim_curr = SequenceMatcher(None, exp_txt, seg_txt).ratio()

            # Check if adjacent ayah matches much better (indicates 1-ayah shift!)
            if a_idx + 1 < len(ayah_norms):
                sim_next = SequenceMatcher(None, ayah_norms[a_idx + 1].replace(" ", ""), seg_txt).ratio()
                if sim_next > sim_curr + 0.22 and sim_curr < 0.45:
                    failures.append(f"{s['id']} ({start_t:.2f}s-{end_t:.2f}s) matches Ayah {a_idx + 2} ({sim_next:.2f}) instead of Ayah {a_idx + 1} ({sim_curr:.2f})")
            if a_idx - 1 >= 0:
                sim_prev = SequenceMatcher(None, ayah_norms[a_idx - 1].replace(" ", ""), seg_txt).ratio()
                if sim_prev > sim_curr + 0.22 and sim_curr < 0.45:
                    failures.append(f"{s['id']} ({start_t:.2f}s-{end_t:.2f}s) matches Ayah {a_idx} ({sim_prev:.2f}) instead of Ayah {a_idx + 1} ({sim_curr:.2f})")
    except Exception as e:
        print("Notice in asr_check_slide_alignment:", e)
    return warnings, failures
