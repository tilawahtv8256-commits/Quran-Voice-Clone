import os
import sys
import json
import base64
import subprocess
import urllib.request
from playwright.sync_api import sync_playwright

# Load all 114 Surahs
SURAH_NAMES_ALL = {}
json_path = os.path.join(os.path.dirname(__file__), "..", "data", "surah_names_all.json")
if os.path.exists(json_path):
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            SURAH_NAMES_ALL = {int(k): v for k, v in data.items()}
    except Exception as e:
        print("Warning loading surah_names_all.json:", e)

HOOK_BADGES = [
    "HEART TOUCHING RECITATION",
    "LISTEN BEFORE SLEEPING",
    "FOR PEACE & INNER HEALING",
    "MOST BEAUTIFUL RECITATION",
    "RELAXING QURAN TILAWAT",
]

# Load Surah SEO Knowledge (claude-youtube standard)
SURAH_SEO_KNOWLEDGE = {}
seo_knowledge_path = os.path.join(os.path.dirname(__file__), "..", "data", "surah_seo_knowledge.json")
if os.path.exists(seo_knowledge_path):
    try:
        with open(seo_knowledge_path, "r", encoding="utf-8") as f:
            SURAH_SEO_KNOWLEDGE = json.load(f)
    except Exception as e:
        print("Notice loading surah_seo_knowledge.json:", e)

def generate_youtube_package(job_id, reciter_name="Sheikh Yasser Al-Dossari", hook_badge="HEART TOUCHING RECITATION", preset=None, repeat_count=1, single_dur=None, bg_image=None):
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    job_dir = os.path.join(root_dir, "data", "jobs", job_id)
    job_json_path = os.path.join(job_dir, "job.json")
    if not os.path.exists(job_json_path):
        print(f"Error: {job_json_path} not found")
        return False

    with open(job_json_path, "r", encoding="utf-8") as jf:
        job = json.load(jf)

    surah_num = job.get("surahNumber")
    title = job.get("title", "")
    
    if not surah_num:
        for word in title.replace("(", " ").replace(")", " ").split():
            if word.isdigit():
                val = int(word)
                if 1 <= val <= 114:
                    surah_num = val
                    break

    if surah_num and surah_num in SURAH_NAMES_ALL:
        surah_ar, surah_en_raw = SURAH_NAMES_ALL[surah_num]
        surah_en = surah_en_raw.replace("SURAH ", "").strip()
    else:
        surah_ar = "سُورَةُ ٱلْقُرْآنِ"
        surah_en = title.replace("Surah", "").replace("surah", "").split("(")[0].strip().upper()

    surah_key = str(surah_num) if surah_num else "1"
    seo_info = SURAH_SEO_KNOWLEDGE.get(surah_key, {})
    surah_theme = seo_info.get("theme", "Divine Wisdom, Spiritual Healing, and Guidance")
    surah_virtues = seo_info.get("virtues", "Recitation of this holy Surah brings serenity to the heart, eliminates distress, and invites divine blessings into your home.")
    hooks = seo_info.get("hooks", ["Most Beautiful & Heart Touching Recitation", "Listen For Inner Peace & Stress Relief", "Full Surah with English Translation"])

    clean_title_name = surah_en.title()
    clean_reciter = reciter_name if reciter_name.startswith("Sheikh") else f"Sheikh {reciter_name}"

    repeat_label = f" {repeat_count} Times" if repeat_count > 1 else ""
    repeat_tag = f" ({repeat_count}x)" if repeat_count > 1 else ""

    # 1. Generate 3 Data-Driven High-CTR Titles (Strictly under 100 chars for YouTube - Zikrullah TV Standard)
    surah_hooks = {
        1: ("Healing & Protection From All Evil", "Cure For Diseases & Spiritual Affliction"),
        5: ("Heal Your Broken Heart & Ease Anxiety", "Experience Divine Sakinah & Calm"),
        18: ("Protection From Dajjal & Life Trials", "Miraculous Light & Guidance"),
        19: ("For Hardship, Anxiety & Impossible Miracles", "Feel The Emotional Peace & Sakinah"),
        32: ("Protection From Punishment of The Grave", "Listen Before Sleeping"),
        36: ("Heart of Quran | Remove All Obstacles & Attract Barakah", "Recite For Fulfilment of All Needs"),
        55: ("Ultimate Mercy & Spiritual Healing", "Which of The Favours of Your Lord Will You Deny"),
        56: ("For Rizq, Wealth & Relief From Poverty", "Listen Every Night For Blessings"),
        67: ("Protection From The Grave | Listen Before Sleeping", "Saviour From Punishment"),
        112: ("Power of 1/3 of The Quran", "Equal to One Third of Quran"),
        113: ("Protection Against Evil Eye & Black Magic", "Shield Against Envy & Harm"),
        114: ("Protection From Shaytan, Jinn & Evil Whispers", "Ultimate Spiritual Shield")
    }
    s_hook_1, s_hook_2 = surah_hooks.get(surah_num, (hooks[0] if hooks else "Heart Touching Quran Tilawat", "Listen For Deep Peace & Stress Relief"))

    if repeat_count > 1:
        title_hybrid = f"Surah {clean_title_name} ({surah_ar}) | Relaxing Quran Recitation | Sleep & Healing ({repeat_count}x)"[:98]
        title_browse = f"Listen to Surah {clean_title_name} ({repeat_count}x) | {s_hook_2} | Ease Anxiety"[:98]
        title_search = f"Surah {clean_title_name} Full ({surah_ar}) With English Translation | {clean_reciter}"[:98]
    else:
        title_hybrid = f"Surah {clean_title_name} ({surah_ar}) | Soul Touching Quran Recitation | {s_hook_1}"[:98]
        title_browse = f"Listen to Surah {clean_title_name} | {s_hook_2} | Stress Relief & Healing"[:98]
        title_search = f"Surah {clean_title_name} (Full) With English Translation | {clean_reciter}"[:98]

    titles = [title_hybrid, title_browse, title_search]

    # 2. Compute Exact Chapter Timestamps for Google Key Moments
    timestamps_lines = []
    ayah_audio_dir = os.path.join(job_dir, "ayah_audio")

    if repeat_count > 1 and single_dur and single_dur > 0:
        for r in range(1, repeat_count + 1):
            start_sec = (r - 1) * single_dur
            m = int(start_sec // 60)
            s = int(start_sec % 60)
            timestamps_lines.append(f"{m}:{s:02d} Recitation {r} (Surah {clean_title_name})")
    else:
        timestamps_lines.append("0:00 Bismillah Ar-Rahman Ar-Rahim (بِسْمِ ٱللَّهِ ٱلرَّحْمَـٰنِ ٱلرَّحِيمِ)")
        
        # 1. First priority: Use slides_data.json if generated by render engine
        slides_data_file = os.path.join(job_dir, "slides_data.json")
        slides_loaded = False
        if os.path.exists(slides_data_file):
            try:
                with open(slides_data_file, "r", encoding="utf-8") as sdf:
                    sdata = json.load(sdf)
                s_list = sdata.get("slides", [])
                curr_t = 0.0
                ayah_timings = []
                for s in s_list:
                    c_label = s.get("counter", "")
                    s_dur = float(s.get("duration", 5.0))
                    if "Ayah" in c_label:
                        try:
                            a_num = int(c_label.replace("Ayah", "").strip())
                            ayah_timings.append((a_num, curr_t, s_dur))
                        except:
                            pass
                    curr_t += s_dur
                
                if ayah_timings:
                    slides_loaded = True
                    last_added_sec = 0.0
                    total_ayah_count = len(ayah_timings)
                    milestone_interval = 5 if total_ayah_count <= 40 else 10
                    for idx_a, (num, start_sec, _) in enumerate(ayah_timings):
                        is_first = (idx_a == 0)
                        is_last = (idx_a == total_ayah_count - 1)
                        time_diff = start_sec - last_added_sec
                        if is_first or (time_diff >= 40.0 and (num % milestone_interval == 0)) or is_last:
                            m = int(start_sec // 60)
                            s = int(start_sec % 60)
                            timestamps_lines.append(f"{m}:{s:02d} Ayah {num} (سورة {clean_title_name})")
                            last_added_sec = start_sec
            except Exception as e_sl:
                print("Notice loading slides_data.json for chapters:", e_sl)

        # 2. Second priority: Use ayah_audio_dir if available
        if not slides_loaded and os.path.exists(ayah_audio_dir):
            ffprobe_exe = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffprobe.exe" if os.path.exists(r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffprobe.exe") else "ffprobe"
            def probe_file_dur(fp):
                try:
                    p = subprocess.run([
                        ffprobe_exe, "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=noprint_wrappers=1:nokey=1", fp
                    ], capture_output=True, text=True)
                    return float(p.stdout.strip())
                except:
                    return 5.0

            b_files = [f for f in os.listdir(ayah_audio_dir) if f.startswith("0_") and f.endswith(".mp3")]
            current_time_sec = probe_file_dur(os.path.join(ayah_audio_dir, b_files[0])) if b_files else 6.0

            ayah_map = {}
            for fn in os.listdir(ayah_audio_dir):
                if fn.startswith("0_") or not fn.endswith(".mp3"):
                    continue
                parts = fn.split("_")
                if parts[0].isdigit():
                    num = int(parts[0])
                    if num not in ayah_map or ("ar." in fn or len(fn) > len(ayah_map[num])):
                        ayah_map[num] = fn

            sorted_ayah_nums = sorted(ayah_map.keys())
            if sorted_ayah_nums:
                slides_loaded = True
                timings = []
                for num in sorted_ayah_nums:
                    fp = os.path.join(ayah_audio_dir, ayah_map[num])
                    dur = probe_file_dur(fp)
                    timings.append((num, current_time_sec, dur))
                    current_time_sec += dur

                if len(sorted_ayah_nums) <= 12:
                    for num, start_sec, _ in timings:
                        m = int(start_sec // 60)
                        s = int(start_sec % 60)
                        timestamps_lines.append(f"{m}:{s:02d} Ayah {num} (سورة {clean_title_name})")
                else:
                    last_added = 0
                    for i, (num, start_sec, _) in enumerate(timings):
                        is_first = (i == 0)
                        is_last = (i == len(timings) - 1)
                        time_diff = start_sec - last_added
                        if is_first or (time_diff >= 45.0 and (num % 8 == 0 or num % 10 == 0)) or is_last:
                            m = int(start_sec // 60)
                            s = int(start_sec % 60)
                            timestamps_lines.append(f"{m}:{s:02d} Ayah {num} (سورة {clean_title_name})")
                            last_added = start_sec

        # 3. Third priority: Proportional milestone calculation from surah metadata and total duration
        if not slides_loaded and surah_num:
            try:
                # Probe video duration if available
                v_path = os.path.join(job_dir, "video.mp4")
                total_v_dur = single_dur or 480.0
                if os.path.exists(v_path):
                    ffprobe_exe = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffprobe.exe" if os.path.exists(r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffprobe.exe") else "ffprobe"
                    p_v = subprocess.run([
                        ffprobe_exe, "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=noprint_wrappers=1:nokey=1", v_path
                    ], capture_output=True, text=True)
                    try:
                        total_v_dur = float(p_v.stdout.strip())
                    except:
                        pass
                
                # Fetch ayah count
                ayah_counts_map = {
                    1: 7, 2: 286, 3: 200, 4: 176, 5: 120, 6: 165, 7: 206, 8: 75, 9: 129,
                    10: 109, 11: 123, 12: 111, 13: 43, 14: 52, 15: 99, 16: 128, 17: 111,
                    18: 110, 19: 98, 20: 135, 32: 30, 36: 83, 55: 78, 56: 96, 67: 30,
                    112: 4, 113: 5, 114: 6
                }
                tot_a = ayah_counts_map.get(surah_num, 30)
                b_dur_est = 6.0 if surah_num != 9 else 0.0
                rem_dur = max(total_v_dur - b_dur_est, 10.0)
                step = 5 if tot_a <= 40 else 10
                
                # Ayah 1
                timestamps_lines.append(f"0:06 Ayah 1 (سورة {clean_title_name})")
                for a_m in range(step, tot_a, step):
                    sec_pos = b_dur_est + (a_m / tot_a) * rem_dur
                    m = int(sec_pos // 60)
                    s = int(sec_pos % 60)
                    timestamps_lines.append(f"{m}:{s:02d} Ayah {a_m} (سورة {clean_title_name})")
                
                # Final Ayah
                m_end = int((total_v_dur - 45.0) // 60)
                s_end = int((total_v_dur - 45.0) % 60)
                if m_end > 0 or s_end > 30:
                    timestamps_lines.append(f"{m_end}:{s_end:02d} Ayah {tot_a} (سورة {clean_title_name})")
            except Exception as e_prop:
                print("Notice proportional chapter calculation:", e_prop)

    timestamps_block = "\n".join(timestamps_lines)

    clean_reciter_tag = "".join(ch for ch in clean_reciter.replace("Sheikh", "").replace("Qari", "").title() if ch.isalnum())
    if not clean_reciter_tag:
        clean_reciter_tag = "QuranRecitation"

    # 3. Generate Authoritative 5-Section Description (claude-youtube Standard)
    description = f"""Experience the deeply peaceful, emotional, and heart-touching recitation of Surah {clean_title_name} ({surah_ar}), recited by world-renowned {clean_reciter}. Produced in ultra-crisp 4K UHD with synchronised Arabic calligraphy and authentic Sahih International English translation.

📖 ABOUT SURAH {clean_title_name.upper()} ({surah_ar}):
► Chapter: {surah_num if surah_num else "Holy Quran"}
► Core Message: {surah_theme}
► Virtues & Hadith: {surah_virtues}

Listening to the Holy Quran with sincerity induces deep peace, dissolves anxiety and stress, cures negative thoughts, and brings divine tranquility (Sakinah) to your heart and home.

TIMESTAMPS / CHAPTERS:
{timestamps_block}

🎙️ RECITATION & PRODUCTION CREDITS:
► Reciter: {clean_reciter}
► Sound Design: Tilawah TV Sanctuary Studio Mastering (Binaural Reverb & 432Hz Harmonic Resonance)
► Video Visuals: Cinematic Nature 4K UHD
► Translation: Sahih International (Clear Sentence-Case)

🌿 SUPPORT TILAWAH TV & SHARE THE LIGHT:
If this recitation brought peace to your heart, please Like, Share, and Subscribe to help the message of the Holy Quran reach thousands of seekers across the globe.
► Subscribe to Tilawah TV: https://www.youtube.com/@TilawahTV

#Quran #Surah{clean_title_name.replace(' ', '')} #lofiquran #quranforsleep #quranforanxiety #TilawahTV #{clean_reciter_tag} #HeartTouchingQuran #PeacefulQuran #QuranRecitation #Islam
"""

    # 4. Generate Intent-Driven, Phonetic & Misspelling Tags (claude-youtube Framework under 500 chars)
    raw_tags = [
        f"surah {clean_title_name.lower()}",
        f"surah {clean_title_name.lower()} full",
        f"surah {clean_title_name.lower()} {clean_reciter.lower()}",
        f"surah {clean_title_name.lower()} english translation",
        f"surah {clean_title_name.lower()} for sleep",
        "lofi quran",
        "quran for sleep",
        "quran for anxiety",
        "deep sleep quran",
        "soul touching quran recitation",
        surah_ar,
        clean_reciter.lower(),
        "tilawah tv",
        "heart touching quran recitation",
        "relaxing quran tilawat",
        "peaceful quran for stress relief",
        "holy quran",
        f"surat {clean_title_name.lower()}",
        f"sura {clean_title_name.lower()}",
    ]

    # Deduplicate and ensure under 490 characters
    final_tags = []
    total_len = 0
    for t in raw_tags:
        if t not in final_tags and (total_len + len(t) + 2) < 490:
            final_tags.append(t)
            total_len += len(t) + 2

    package = {
        "jobId": job_id,
        "surahNumber": surah_num,
        "surahArabic": surah_ar,
        "surahEnglish": clean_title_name,
        "titles": titles,
        "recommendedTitle": titles[0],
        "tags": final_tags,
        "tagsString": ", ".join(final_tags),
        "description": description.strip(),
        "thumbnailUrl": f"/api/data/jobs/{job_id}/thumbnail.png"
    }

    pkg_path = os.path.join(job_dir, "youtube_package.json")
    with open(pkg_path, "w", encoding="utf-8") as pf:
        json.dump(package, pf, ensure_ascii=False, indent=2)

    # 4. Generate Broadcast-Quality 1920x1080 Thumbnail (Matching Zikrullah TV Viral Formula with REAL Photographic Backdrops)
    logo_candidates = [
        os.path.join(root_dir, "tilawah_logo.png"),
        os.path.join(job_dir, "tilawah_logo.png"),
        "tilawah_logo.png",
    ]
    logo_file = next((p for p in logo_candidates if os.path.exists(p)), "tilawah_logo.png")

    if os.path.exists(logo_file):
        with open(logo_file, "rb") as lf:
            logo_b64 = base64.b64encode(lf.read()).decode("utf-8")
        logo_img_tag = f"<img src='data:image/png;base64,{logo_b64}' alt='Tilawah TV' />"
    else:
        logo_img_tag = "<div style='color:#ffd026;font-weight:900;'>TILAWAH TV</div>"

    # Select real photographic background matching preset or surah number
    # Dynamic Zikrullah TV Emotional Thumbnail Badges
    surah_badge_map = {
        1: "CURE FOR DISEASES & EVIL EYE",
        5: "HEAL YOUR HEART • RELIEVE ANXIETY",
        18: "PROTECTION FROM DAJJAL & TRIALS",
        19: "RELIEF FROM HARDSHIP • MIRACLES",
        32: "PROTECTION FROM GRAVE • SLEEP PEACE",
        36: "HEART OF QURAN • BARAKAH & SUCCESS",
        55: "DIVINE MERCY • ULTIMATE HEALING",
        56: "ATTRACT WEALTH & BLESSINGS",
        67: "SAVIOUR FROM PUNISHMENT OF GRAVE",
        112: "1/3 OF QURAN • SINCERE FAITH",
        113: "SHIELD AGAINST BLACK MAGIC & ENVY",
        114: "ULTIMATE PROTECTION FROM SHAYTAN"
    }

    bg_dir = os.path.join(root_dir, "assets", "thumbnail_bgs")
    active_preset = preset or job.get("visualTemplate") or "nature_particles"
    bg_choice = bg_image or job.get("bgImage")
    if not bg_choice or not os.path.exists(os.path.join(bg_dir, bg_choice)):
        try:
            from background_selector import pick_unique_background
            bg_choice = pick_unique_background(preset_key=active_preset, job_id=job_id, surah_num=surah_num)
        except Exception:
            bg_choice = None
    if not bg_choice or not os.path.exists(os.path.join(bg_dir, bg_choice)):
        bg_options = [f for f in sorted(os.listdir(bg_dir)) if f.lower().endswith((".jpg", ".jpeg", ".png"))] if os.path.exists(bg_dir) else []
        bg_choice = bg_options[(surah_num or 1) % len(bg_options)] if bg_options else "bg_golden_peaks.jpg"

    THUMB_THEMES = {
        "morning_barakah": {
            "surah_grad": "linear-gradient(180deg, #FFFFFF 0%, #FFF7ED 28%, #FED7AA 60%, #FB923C 85%, #C2410C 100%)",
            "surah_drop": ("#FFFFFF", "#ea580c", "#c2410c", "#9a3412"),
            "name_grad": "linear-gradient(180deg, #FFFDF0 0%, #FEF08A 22%, #FACC15 50%, #EAB308 72%, #B45309 92%, #78350F 100%)",
            "name_drop": ("#FFFDF0", "#d97706", "#b45309", "#78350f"),
            "glow": "rgba(255, 190, 60, 0.36)",
            "accent": "#FACC15",
        },
        "two_oceans": {
            "surah_grad": "linear-gradient(180deg, #FFFFFF 0%, #ECFEFF 28%, #A5F3FC 60%, #22D3EE 85%, #0891B2 100%)",
            "surah_drop": ("#FFFFFF", "#06b6d4", "#0891b2", "#0e7490"),
            "name_grad": "linear-gradient(180deg, #FFFDF0 0%, #FDE68A 25%, #F59E0B 55%, #D97706 85%, #92400E 100%)",
            "name_drop": ("#FFFDF0", "#d97706", "#b45309", "#78350f"),
            "glow": "rgba(34, 211, 238, 0.32)",
            "accent": "#38BDF8",
        },
        "rain_sleep": {
            "surah_grad": "linear-gradient(180deg, #FFFFFF 0%, #ECFDF5 28%, #A7F3D0 60%, #34D399 85%, #059669 100%)",
            "surah_drop": ("#FFFFFF", "#10b981", "#059669", "#047857"),
            "name_grad": "linear-gradient(180deg, #FFFDF0 0%, #FEF08A 22%, #FACC15 50%, #EAB308 72%, #B45309 92%, #78350F 100%)",
            "name_drop": ("#FFFDF0", "#d97706", "#b45309", "#78350f"),
            "glow": "rgba(52, 211, 153, 0.32)",
            "accent": "#6EE7B7",
        },
        "night_moon": {
            "surah_grad": "linear-gradient(180deg, #FFFFFF 0%, #EEF2FF 28%, #C7D2FE 60%, #818CF8 85%, #4F46E5 100%)",
            "surah_drop": ("#FFFFFF", "#6366f1", "#4f46e5", "#3730a3"),
            "name_grad": "linear-gradient(180deg, #FFFDF0 0%, #FDE68A 22%, #FBBF24 52%, #D97706 80%, #92400E 100%)",
            "name_drop": ("#FFFDF0", "#d97706", "#b45309", "#78350f"),
            "glow": "rgba(165, 180, 252, 0.36)",
            "accent": "#C7D2FE",
        },
        "nature_particles": {
            "surah_grad": "linear-gradient(180deg, #FFFFFF 0%, #F0F9FF 28%, #BAE6FD 60%, #38BDF8 85%, #0284C7 100%)",
            "surah_drop": ("#FFFFFF", "#0284c7", "#0369a1", "#075985"),
            "name_grad": "linear-gradient(180deg, #FFFDF0 0%, #FEF08A 22%, #FACC15 50%, #EAB308 72%, #B45309 92%, #78350F 100%)",
            "name_drop": ("#FFFDF0", "#d97706", "#b45309", "#78350f"),
            "glow": "rgba(255, 215, 0, 0.34)",
            "accent": "#FACC15",
        },
    }
    theme = THUMB_THEMES.get(active_preset, THUMB_THEMES["nature_particles"])

    if repeat_count > 1:
        hook_badge = f"{repeat_count}X REPETITION • LISTEN BEFORE SLEEPING"
    elif surah_num in surah_badge_map:
        hook_badge = surah_badge_map[surah_num]
    elif active_preset == "morning_barakah":
        hook_badge = "MORNING BARAKAH & PROTECTION"
    elif active_preset == "two_oceans":
        hook_badge = "MOST HEART TOUCHING RECITATION"
    elif active_preset == "rain_sleep":
        hook_badge = "LISTEN BEFORE SLEEPING • DEEP SAKINAH"
    elif active_preset == "night_moon":
        hook_badge = "PROTECTION FROM THE GRAVE • SLEEP"
    else:
        hook_badge = "FEEL THE SAKINAH • DEEP PEACE"

    bg_path = os.path.join(bg_dir, bg_choice)

    bg_style = ""
    if os.path.exists(bg_path):
        with open(bg_path, "rb") as bg_f:
            bg_b64 = base64.b64encode(bg_f.read()).decode("utf-8")
        bg_style = f"background: url('data:image/jpeg;base64,{bg_b64}') center center / cover no-repeat;"
    else:
        bg_style = "background: linear-gradient(180deg, #0b1a30 0%, #102a4e 45%, #050f1d 100%);"

    # Clean Surah name for English 3D title (e.g. 'AL-MASAD' or 'AN-NASR' or 'RAHMAN')
    clean_en_name = surah_en.replace("SURAH ", "").strip().upper()

    # Dynamic Font Size & Spacing Calculation to guarantee ZERO overflow for long Surah names
    name_len = len(clean_en_name)
    if name_len <= 6:
        title_font_size = 145
        title_gap = 28
    elif name_len <= 10:
        title_font_size = 125
        title_gap = 22
    elif name_len <= 14:
        title_font_size = 105
        title_gap = 18
    else:
        title_font_size = 90
        title_gap = 14

    css = f"""
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      body {{
        width: 1920px;
        height: 1080px;
        {bg_style}
        color: #ffffff;
        font-family: 'Montserrat', sans-serif;
        position: relative;
        overflow: hidden;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        align-items: center;
        padding: 50px 60px 38px 60px;
      }}
      
      /* Dark cinematic vignette overlay for contrast and depth (bright enough to showcase each unique backdrop) */
      .cinematic-overlay {{
        position: absolute;
        inset: 0;
        background: 
          radial-gradient(circle at 50% 42%, rgba(0, 0, 0, 0.12) 0%, rgba(0, 0, 0, 0.46) 65%, rgba(0, 0, 0, 0.88) 100%),
          linear-gradient(180deg, rgba(2, 6, 15, 0.55) 0%, transparent 32%, rgba(1, 4, 10, 0.50) 75%, rgba(0, 2, 5, 0.90) 100%);
        pointer-events: none;
        z-index: 5;
      }}

      /* Sun / Divine Glow behind Arabic calligraphy & title */
      .ambient-glow {{
        position: absolute;
        top: 40px;
        left: 50%;
        transform: translateX(-50%);
        width: 1100px;
        height: 520px;
        background: radial-gradient(ellipse at 50% 50%, {theme['glow']} 0%, rgba(245, 158, 11, 0.12) 45%, transparent 75%);
        filter: blur(55px);
        pointer-events: none;
        z-index: 6;
      }}

      /* Main Center Stack */
      .main-stack {{
        position: relative;
        z-index: 15;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        margin-top: 15px;
      }}

      /* 1. 3D Embossed Arabic Calligraphy with Divine Aura */
      .arabic-calligraphy {{
        font-family: 'Amiri', serif;
        font-size: 150px;
        font-weight: 700;
        color: #FFFDF0;
        direction: rtl;
        line-height: 1.15;
        text-shadow: 
          0 2px 0 #FFFFFF,
          0 6px 15px rgba(0, 0, 0, 0.95),
          0 12px 30px rgba(0, 0, 0, 0.95),
          0 0 45px rgba(250, 204, 21, 0.65);
        margin-bottom: 12px;
        filter: drop-shadow(0 12px 25px rgba(0, 0, 0, 0.95));
      }}

      /* 2. Massive 3D Extruded Dual-Tone Title */
      .hero-title-wrap {{
        display: flex;
        align-items: center;
        justify-content: center;
        gap: {title_gap}px;
        margin-bottom: 22px;
      }}
      .title-surah {{
        font-family: 'Montserrat', sans-serif;
        font-weight: 900;
        font-size: {title_font_size}px;
        line-height: 1;
        letter-spacing: 2px;
        text-transform: uppercase;
        background: {theme['surah_grad']};
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        filter: 
          drop-shadow(0 2px 0 {theme['surah_drop'][0]})
          drop-shadow(0 4px 0 {theme['surah_drop'][1]})
          drop-shadow(0 7px 0 {theme['surah_drop'][2]})
          drop-shadow(0 11px 0 {theme['surah_drop'][3]})
          drop-shadow(0 16px 25px rgba(0,0,0,0.98));
      }}
      .title-name {{
        font-family: 'Montserrat', sans-serif;
        font-weight: 900;
        font-size: {title_font_size}px;
        line-height: 1;
        letter-spacing: 2px;
        text-transform: uppercase;
        background: {theme['name_grad']};
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        filter: 
          drop-shadow(0 2px 0 {theme['name_drop'][0]})
          drop-shadow(0 4px 0 {theme['name_drop'][1]})
          drop-shadow(0 7px 0 {theme['name_drop'][2]})
          drop-shadow(0 11px 0 {theme['name_drop'][3]})
          drop-shadow(0 16px 25px rgba(0,0,0,0.98));
      }}

      /* 3. High-CTR Hook Ribbon Badge */
      .sub-ribbon {{
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 20px;
        background: rgba(0, 0, 0, 0.65);
        border: 2px solid {theme['accent']};
        border-radius: 50px;
        padding: 11px 40px;
        backdrop-filter: blur(14px);
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.9), 0 0 25px {theme['glow']};
      }}
      .sub-sparkle {{
        color: {theme['accent']};
        font-size: 20px;
      }}
      .sub-text {{
        font-family: 'Montserrat', sans-serif;
        font-weight: 900;
        font-size: 24px;
        letter-spacing: 5px;
        color: #FFFDF0;
        text-transform: uppercase;
        text-shadow: 0 2px 8px rgba(0, 0, 0, 0.95);
      }}

      /* 4. Bottom Center Royal Emblem & Social Vector Strip */
      .bottom-branding {{
        position: relative;
        z-index: 20;
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 12px;
      }}
      .tilawah-crest {{
        width: 86px;
        height: 96px;
        background: radial-gradient(circle at 50% 40%, #0F172A 0%, #020617 100%);
        border: 3px solid #FACC15;
        border-radius: 14px;
        box-shadow: 0 10px 25px rgba(0,0,0,0.95), 0 0 20px rgba(250, 204, 21, 0.5);
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 6px;
      }}
      .tilawah-crest img {{
        width: 100%;
        height: 100%;
        object-fit: contain;
      }}
      .social-media-strip {{
        display: flex;
        align-items: center;
        gap: 18px;
        padding: 8px 24px;
        background: rgba(0, 0, 0, 0.65);
        border: 1.5px solid rgba(255, 255, 255, 0.2);
        border-radius: 50px;
        backdrop-filter: blur(12px);
        box-shadow: 0 8px 25px rgba(0, 0, 0, 0.9);
      }}
      .social-icon-group {{
        display: flex;
        align-items: center;
        gap: 12px;
      }}
      .social-svg {{
        width: 22px;
        height: 22px;
        fill: #FFFFFF;
        filter: drop-shadow(0 2px 4px rgba(0,0,0,0.8));
      }}
      .social-divider {{
        width: 1px;
        height: 18px;
        background: rgba(255, 255, 255, 0.3);
      }}
      .channel-name-text {{
        font-family: 'Montserrat', sans-serif;
        font-weight: 900;
        font-size: 19px;
        letter-spacing: 4px;
        color: #FFFFFF;
        text-transform: uppercase;
        display: flex;
        align-items: center;
        gap: 7px;
        text-shadow: 0 2px 8px rgba(0,0,0,0.95);
      }}
      .verified-icon {{
        width: 17px;
        height: 17px;
        background: #FACC15;
        color: #000;
        border-radius: 50%;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 10px;
        font-weight: 900;
      }}
    """

    thumb_html = f"""<!DOCTYPE html>
    <html>
    <head>
      <meta charset='UTF-8'>
      <link href='https://fonts.googleapis.com/css2?family=Amiri:wght@700&family=Montserrat:wght@700;800;900&display=swap' rel='stylesheet'>
      <style>{css}</style>
    </head>
    <body>
      <div class='cinematic-overlay'></div>
      <div class='ambient-glow'></div>

      <div></div>

      <!-- Main Center Hero Stack -->
      <div class='main-stack'>
        <div class='arabic-calligraphy'>{surah_ar}</div>
        <div class='hero-title-wrap'>
          <span class='title-surah'>SURAH</span>
          <span class='title-name'>{clean_en_name}</span>
        </div>
        <div class='sub-ribbon'>
          <span class='sub-sparkle'>✦</span>
          <span class='sub-text'>{hook_badge}</span>
          <span class='sub-sparkle'>✦</span>
        </div>
      </div>

      <!-- Bottom Channel Crest & Social Icons Strip -->
      <div class='bottom-branding'>
        <div class='tilawah-crest'>
          {logo_img_tag}
        </div>
        <div class='social-media-strip'>
          <div class='social-icon-group'>
            <!-- YouTube -->
            <svg class='social-svg' viewBox='0 0 24 24'><path d='M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814z'/><polygon points='9.545 15.568 15.773 12 9.545 8.432' fill='#0b1329'/></svg>
            <!-- Instagram -->
            <svg class='social-svg' viewBox='0 0 24 24'><path d='M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zm0-2.163c-3.259 0-3.667.014-4.947.072-4.358.2-6.78 2.618-6.98 6.98-.059 1.281-.073 1.689-.073 4.948 0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98 1.281.058 1.689.072 4.948.072 3.259 0 3.668-.014 4.948-.072 4.354-.2 6.782-2.618 6.979-6.98.059-1.28.073-1.689.073-4.948 0-3.259-.014-3.667-.072-4.947-.196-4.354-2.617-6.78-6.979-6.98-1.281-.059-1.69-.073-4.949-.073zm0 5.838c-3.403 0-6.162 2.759-6.162 6.162s2.759 6.163 6.162 6.163 6.162-2.759 6.162-6.163c0-3.403-2.759-6.162-6.162-6.162zm0 10.162c-2.209 0-4-1.79-4-4 0-2.209 1.791-4 4-4s4 1.791 4 4c0 2.21-1.791 4-4 4zm6.406-11.845c-.796 0-1.441.645-1.441 1.44s.645 1.44 1.441 1.44c.795 0 1.439-.645 1.439-1.44s-.644-1.44-1.439-1.44z'/></svg>
            <!-- Facebook -->
            <svg class='social-svg' viewBox='0 0 24 24'><path d='M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z'/></svg>
            <!-- TikTok -->
            <svg class='social-svg' viewBox='0 0 24 24'><path d='M12.525.02c1.31-.02 2.61-.01 3.91-.02.08 1.53.63 3.09 1.75 4.17 1.12 1.11 2.7 1.62 4.24 1.79v4.03c-1.44-.05-2.89-.35-4.2-.97-.57-.26-1.1-.59-1.62-.93-.01 2.92.01 5.84-.02 8.75-.08 1.4-.54 2.79-1.35 3.94-1.31 1.92-3.58 3.17-5.91 3.21-1.43.08-2.86-.31-4.08-1.03-2.02-1.19-3.44-3.37-3.65-5.71-.02-.5-.03-1-.01-1.49.18-1.9 1.12-3.72 2.58-4.96 1.66-1.44 3.98-2.13 6.15-1.72.02 1.48-.04 2.96-.04 4.44-.99-.32-2.15-.23-3.02.37-.63.41-1.11 1.04-1.36 1.75-.21.51-.24 1.07-.14 1.61.24 1.64 1.82 3.02 3.5 2.87 1.12-.01 2.19-.66 2.77-1.61.19-.33.4-.67.41-1.06.1-1.79.06-3.57.07-5.36.01-4.03-.01-8.05.02-12.07z'/></svg>
            <!-- X (Twitter) -->
            <svg class='social-svg' viewBox='0 0 24 24'><path d='M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z'/></svg>
          </div>
          <div class='social-divider'></div>
          <div class='channel-name-text'>
            <span>TILAWAH TV</span>
            <span class='verified-icon'>✓</span>
          </div>
        </div>
      </div>
    </body>
    </html>"""

    thumb_path = os.path.join(job_dir, "thumbnail.png")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        page.set_content(thumb_html, wait_until="networkidle")
        page.screenshot(path=thumb_path)
        browser.close()

    print(f"Generated YouTube Package for {job_id}:")
    print(f"- Thumbnail: {thumb_path}")
    print(f"- Metadata: {pkg_path}")
    return True

if __name__ == "__main__":
    if len(sys.argv) > 1:
        job_id = sys.argv[1]
        generate_youtube_package(job_id)
    else:
        print("Usage: python generate_youtube_package.py <job_id>")
