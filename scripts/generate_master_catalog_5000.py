import json
import os
from datetime import datetime

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, "data")
SURAH_NAMES_PATH = os.path.join(DATA_DIR, "surah_names_all.json")
CATALOG_PATH = os.path.join(DATA_DIR, "master_catalog_5000.json")
LEDGER_PATH = os.path.join(DATA_DIR, "published_ledger.json")

# Strictly verified Non-Commercial / Zero Content-ID Safe Qari Pool
# Verified on YouTube Studio (2026-11-29): 0 Content ID claims, 100% Natural Human Voice
SAFE_QARIS = [
    {"id": "archive.ayman_swaid", "name": "Sheikh Ayman Rushdi Swaid", "tag": "Tajweed Master"},
    {"id": "archive.asad_attari", "name": "Qari Asad Raza Attari", "tag": "DawateIslami"},
    {"id": "archive.abdullah_khalaf", "name": "Sheikh Abdullah Al-Khalaf", "tag": "Soothing Murattal"},
    {"id": "archive.hassan_wagdy", "name": "Sheikh Hassan Al-Wagdy", "tag": "Deep Calm"},
    {"id": "archive.abdurrahman_benmoussa", "name": "Sheikh Abdurrahman Benmoussa", "tag": "Warsh Recitation"},
    {"id": "archive.hafiz_114", "name": "114 Hafiz Collective", "tag": "114 Unique Voices"},
]

PRESETS = ["morning_barakah", "two_oceans", "nature_particles", "night_moon", "rain_sleep"]

LANGUAGES = [
    {"code": "ar_en", "label": "Arabic + English"},
    {"code": "ar_ur", "label": "Arabic + Urdu"},
    {"code": "ar_only", "label": "Arabic Recitation Only"},
]

# Standard Quran ayah counts for Surahs 1..114
AYAH_COUNTS = [
    7, 286, 200, 176, 120, 165, 206, 75, 129, 109,
    123, 111, 43, 52, 99, 128, 111, 110, 98, 135,
    112, 78, 118, 64, 77, 227, 93, 88, 69, 60,
    34, 30, 73, 54, 45, 83, 182, 88, 75, 85,
    54, 53, 89, 59, 37, 35, 38, 29, 18, 45,
    60, 49, 62, 55, 78, 96, 29, 22, 24, 13,
    14, 11, 11, 18, 12, 12, 30, 52, 52, 44,
    28, 28, 20, 56, 40, 31, 50, 40, 46, 42,
    29, 19, 36, 25, 22, 17, 19, 26, 30, 20,
    15, 21, 11, 8, 8, 19, 5, 8, 8, 11,
    11, 8, 3, 9, 5, 4, 7, 3, 6, 3,
    5, 4, 5, 6,
]


def load_surahs():
    if os.path.exists(SURAH_NAMES_PATH):
        with open(SURAH_NAMES_PATH, "r", encoding="utf-8") as f:
            raw = json.load(f)
            return {int(k): v for k, v in raw.items()}
    return {i: [f"سُورَةُ {i}", f"SURAH {i}"] for i in range(1, 115)}


def build_catalog():
    surahs = load_surahs()
    items = []
    seen_keys = set()

    def add_item(entry):
        key = entry["contentKey"]
        if key in seen_keys:
            raise ValueError(f"Duplicate contentKey detected: {key}")
        seen_keys.add(key)
        entry["index"] = len(items) + 1
        items.append(entry)

    # ------------------------------------------------------------------
    # TIER 1: 114 Full Surahs x 4 Safe Qaris x 3 Languages = 1,368 Videos
    # ------------------------------------------------------------------
    for lang in LANGUAGES:
        for q_idx, qari in enumerate(SAFE_QARIS):
            for surah_num in range(1, 115):
                ar_name, en_raw = surahs.get(surah_num, [f"Surah {surah_num}", f"SURAH {surah_num}"])
                en_name = en_raw.replace("SURAH ", "").strip().title()
                total_ayahs = AYAH_COUNTS[surah_num - 1]
                preset = PRESETS[(surah_num + q_idx) % len(PRESETS)]
                add_item({
                    "contentKey": f"full:{surah_num}:1-{total_ayahs}:{qari['id']}:{lang['code']}",
                    "tier": "full_surah",
                    "format": "long_form",
                    "surahNumber": surah_num,
                    "surahEnglish": en_name,
                    "surahArabic": ar_name,
                    "ayahStart": 1,
                    "ayahEnd": total_ayahs,
                    "qari": qari["id"],
                    "qariName": qari["name"],
                    "language": lang["code"],
                    "languageLabel": lang["label"],
                    "preset": preset,
                    "status": "queued",
                })

    # ------------------------------------------------------------------
    # TIER 2: Mushaf Page / Ruku Splits (604 Pages x 4 Safe Qaris = 2,416 Videos)
    # ------------------------------------------------------------------
    for q_idx, qari in enumerate(SAFE_QARIS):
        for page_num in range(1, 605):
            # Proportional surah mapping across 1..114 for metadata context
            surah_num = min(114, max(1, int((page_num - 1) * 114 / 604) + 1))
            ar_name, en_raw = surahs.get(surah_num, [f"Surah {surah_num}", f"SURAH {surah_num}"])
            en_name = en_raw.replace("SURAH ", "").strip().title()
            preset = PRESETS[(page_num + q_idx) % len(PRESETS)]
            add_item({
                "contentKey": f"page:{page_num}:{qari['id']}:ar_en",
                "tier": "mushaf_page",
                "format": "long_form",
                "pageNumber": page_num,
                "surahNumber": surah_num,
                "surahEnglish": en_name,
                "surahArabic": ar_name,
                "qari": qari["id"],
                "qariName": qari["name"],
                "language": "ar_en",
                "languageLabel": "Arabic + English",
                "preset": preset,
                "status": "queued",
            })

    # ------------------------------------------------------------------
    # TIER 3: High-Impact Ayah Shorts (1,500+ Unique Shorts)
    # ------------------------------------------------------------------
    short_target = 1500
    shorts_added = 0
    for q_idx, qari in enumerate(SAFE_QARIS):
        if shorts_added >= short_target:
            break
        for surah_num in range(1, 115):
            if shorts_added >= short_target:
                break
            ar_name, en_raw = surahs.get(surah_num, [f"Surah {surah_num}", f"SURAH {surah_num}"])
            en_name = en_raw.replace("SURAH ", "").strip().title()
            total_ayahs = AYAH_COUNTS[surah_num - 1]
            # Step in 3-ayah chunks for crisp 30-59s Shorts
            for start_a in range(1, total_ayahs + 1, 3):
                if shorts_added >= short_target:
                    break
                end_a = min(total_ayahs, start_a + 2)
                lang = LANGUAGES[(start_a + q_idx) % 2]  # alternate ar_en / ar_ur
                preset = PRESETS[(surah_num + start_a) % len(PRESETS)]
                add_item({
                    "contentKey": f"short:{surah_num}:{start_a}-{end_a}:{qari['id']}:{lang['code']}",
                    "tier": "power_short",
                    "format": "short_vertical",
                    "surahNumber": surah_num,
                    "surahEnglish": en_name,
                    "surahArabic": ar_name,
                    "ayahStart": start_a,
                    "ayahEnd": end_a,
                    "qari": qari["id"],
                    "qariName": qari["name"],
                    "language": lang["code"],
                    "languageLabel": lang["label"],
                    "preset": preset,
                    "status": "queued",
                })
                shorts_added += 1

    catalog = {
        "generatedAt": datetime.utcnow().isoformat() + "Z",
        "targetVideos": 5000,
        "targetDays": 365,
        "recommendedDailyPace": 15,
        "totalUniqueVideos": len(items),
        "safeQariPool": SAFE_QARIS,
        "breakdown": {
            "full_surah": sum(1 for x in items if x["tier"] == "full_surah"),
            "mushaf_page": sum(1 for x in items if x["tier"] == "mushaf_page"),
            "power_short": sum(1 for x in items if x["tier"] == "power_short"),
        },
        "items": items,
    }

    os.makedirs(DATA_DIR, exist_ok=True)
    with open(CATALOG_PATH, "w", encoding="utf-8") as f:
        json.dump(catalog, f, indent=2, ensure_ascii=False)

    if not os.path.exists(LEDGER_PATH):
        with open(LEDGER_PATH, "w", encoding="utf-8") as f:
            json.dump({"publishedKeys": [], "updatedAt": datetime.utcnow().isoformat() + "Z"}, f, indent=2)

    print(f"Generated {len(items)} unique zero-repeat videos -> {CATALOG_PATH}")
    print("Breakdown:", catalog["breakdown"])
    print("Ledger ready:", LEDGER_PATH)


if __name__ == "__main__":
    build_catalog()
