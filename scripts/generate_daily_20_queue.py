import os
import json
import argparse
import urllib.request
from datetime import datetime, timezone, timedelta

IST_TZ = timezone(timedelta(hours=5, minutes=30))

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, "data")
QUEUE_PATH = os.path.join(DATA_DIR, "autopilot_queue.json")
LEDGER_PATH = os.path.join(DATA_DIR, "published_ledger.json")
SURAH_NAMES_PATH = os.path.join(DATA_DIR, "surah_names_all.json")

CLAIMED_QARIS_BLACKLIST = {
    "archive.qa_168",   # Raad Mohammad al-Kurdi (4/4 claimed)
    "archive.qa_130",   # Wadee Hammadi Al Yamani (3/3 claimed)
    "archive.qa_53",    # Muhammad al-Luhaidan (claimed)
    "archive.qa_18",    # Salah Bukhatir (claimed)
    "archive.qa_81",    # Adel Kalbani (2/4 claimed)
    "archive.hafiz_114", # 114-Sure-114-Hafiz (claimed on Surah At-Takaathur Kk7m0wQZWOU)
    "archive.mishary",
    "archive.maher_muaiqly",
    "archive.shaatree",
}

PROVEN_ZERO_CLAIM_QARIS = [
    ("archive.ayman_swaid", "Sheikh Ayman Rushdi Swaid"),
    ("qari_asad_attari", "Qari Asad Raza Attari (Dawat-e-Islami)"),
    ("archive.qa_103", "Ibrahim Al Akhdar"),
    ("archive.qa_23", "Tawfeeq ibn Sa'id as-Sawa'igh"),
    ("archive.abdullah_khalaf", "Sheikh Abdullah Al-Khalaf"),
    ("archive.abdurrahman_benmoussa", "Sheikh Abdurrahman Benmoussa"),
    ("archive.hassan_wagdy", "Sheikh Hassan Al-Wagdy"),
]

PRESETS = ["nature_particles", "morning_barakah", "night_moon", "rain_sleep"]

LONG_TIMES = [
    ("05:00 AM", "05:00 AM IST"),
    ("08:00 AM", "08:00 AM IST"),
    ("12:00 PM", "12:00 PM IST"),
    ("04:00 PM", "04:00 PM IST"),
    ("07:30 PM", "07:30 PM IST"),
    ("10:30 PM", "10:30 PM IST"),
]

TOP6_IST_TIMES = [
    ("08:30 AM", "08:30 AM IST"),
    ("11:30 AM", "11:30 AM IST"),
    ("02:30 PM", "02:30 PM IST"),
    ("05:30 PM", "05:30 PM IST"),
    ("08:00 PM", "08:00 PM IST"),
    ("10:30 PM", "10:30 PM IST"),
]


def load_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


VERIFIED_QARIS_PATH = os.path.join(DATA_DIR, "verified_zero_claim_qaris.json")


def _url_exists(url: str) -> bool:
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=6) as r:
            return r.status == 200
    except Exception:
        return False


def build_daily_20_queue(active_date: str, dry_run: bool = False, force: bool = False):
    if not force and os.path.exists(QUEUE_PATH):
        existing = load_json(QUEUE_PATH, {})
        if existing.get("activeDate") == active_date and existing.get("slots"):
            print(f"ℹ️ Queue for {active_date} already exists ({len(existing['slots'])} slots). Skipping rebuild (use --force to overwrite).")
            return existing
    surahs = load_json(SURAH_NAMES_PATH, {})
    ledger = load_json(LEDGER_PATH, {"publishedKeys": [], "renderedKeys": []})
    verified_map = load_json(VERIFIED_QARIS_PATH, {})
    published_keys = set(ledger.get("publishedKeys", [])) | set(ledger.get("renderedKeys", []))
    used_keys = set(published_keys)

    # Build full clean Qari pool: 7+ proven zero-claim Qaris first, then all non-blacklisted verified Qaris
    qari_pool = list(PROVEN_ZERO_CLAIM_QARIS)
    seen_qids = {qid for qid, _ in qari_pool}
    for qid in sorted(verified_map.keys()):
        if qid in CLAIMED_QARIS_BLACKLIST or qid in seen_qids or qid == "archive.asad_attari":
            continue
        qari_pool.append((qid, f"Sheikh {qid.replace('archive.', '').replace('_', ' ').title()}"))
        seen_qids.add(qid)

    # Rotate Surahs & Qari offset daily so consecutive days never repeat the same Top 6 Surahs
    day_seed = datetime.strptime(active_date, "%Y-%m-%d").toordinal()

    # Long candidates: Surahs 1..114 rotated daily
    priority_long = [36, 55, 56, 67, 18, 78, 32, 48, 73, 71, 72, 76, 87, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100]
    all_nums = [int(k) for k in surahs.keys()]
    base_long = priority_long + [n for n in sorted(all_nums) if n not in priority_long]
    long_rot = (day_seed * 3) % len(base_long)
    long_order = base_long[long_rot:] + base_long[:long_rot]

    # Short candidates: Surahs 78..114 rotated daily (never repeats 114/113/112 every day!)
    base_short = list(range(114, 77, -1))
    short_rot = (day_seed * 5) % len(base_short)
    short_order = base_short[short_rot:] + base_short[:short_rot]

    def _pick_qari(s_num, key_prefix, start_idx):
        # Strictly try our 7 empirically proven Zero-Claim Qaris FIRST
        for pool in (PROVEN_ZERO_CLAIM_QARIS, qari_pool):
            for offset in range(len(pool)):
                cand_id, cand_name = pool[(start_idx + offset) % len(pool)]
                if cand_id in CLAIMED_QARIS_BLACKLIST:
                    continue
                ck_cand = f"{key_prefix}:{s_num}:{cand_id}:ar_en"
                if ck_cand in used_keys:
                    continue
                lookup = "archive.asad_attari" if cand_id == "qari_asad_attari" else cand_id
                test_url = verified_map.get(lookup, {}).get(str(s_num))
                if not test_url or _url_exists(test_url):
                    return cand_id, cand_name, ck_cand
        return None

    short_items = []
    long_items = []
    q_idx = day_seed % max(1, len(PROVEN_ZERO_CLAIM_QARIS))

    # 1. Build 14 Short candidates (Surahs 87..114)
    for s_num in short_order * 2:
        if len(short_items) >= 14:
            break
        s_info = surahs.get(str(s_num))
        if not s_info:
            continue
        s_ar, s_en = s_info[0], s_info[1].replace("SURAH ", "").title()
        chosen_q = _pick_qari(s_num, "short", q_idx)
        q_idx += 1
        if not chosen_q:
            continue
        qari_id, qari_name, ck = chosen_q
        used_keys.add(ck)
        short_items.append({
            "jobId": f"job_{active_date}_s{s_num:03d}_{qari_id.replace('.', '_')}_short",
            "time": f"Short #{len(short_items) + 1:02d}",
            "targetPublishTime": f"Batch Short #{len(short_items) + 1:02d}",
            "contentKey": ck,
            "tier": "power_short",
            "format": "short",
            "category": "Zero-Claim Quran Short (9:16)",
            "surahNumber": s_num,
            "surahEnglish": s_en,
            "surahArabic": s_ar,
            "ayahStart": 1,
            "ayahEnd": None,
            "pageNumber": None,
            "language": "ar_en",
            "qari": qari_id,
            "qariName": qari_name,
            "status": "pending",
            "progress": 0,
            "stage": "Queued (Local 9:16 MP4 + ZIP)"
        })

    # 2. Build 6 Long 25+ min Full Surahs
    for s_num in long_order:
        if len(long_items) >= 6:
            break
        s_info = surahs.get(str(s_num))
        if not s_info:
            continue
        s_ar, s_en = s_info[0], s_info[1].replace("SURAH ", "").title()
        chosen_q = _pick_qari(s_num, "full", q_idx)
        q_idx += 1
        if not chosen_q:
            continue
        qari_id, qari_name, ck = chosen_q
        used_keys.add(ck)
        t_disp, t_ist = LONG_TIMES[len(long_items) % len(LONG_TIMES)]
        long_items.append({
            "jobId": f"job_{active_date}_s{s_num:03d}_{qari_id.replace('.', '_')}_long",
            "time": t_disp,
            "targetPublishTime": t_ist,
            "contentKey": ck,
            "tier": "full_surah",
            "format": "long_form",
            "category": "Zero-Claim Full Surah (25+ Min)",
            "surahNumber": s_num,
            "surahEnglish": s_en,
            "surahArabic": s_ar,
            "ayahStart": 1,
            "ayahEnd": None,
            "pageNumber": None,
            "language": "ar_en",
            "qari": qari_id,
            "qariName": qari_name,
            "status": "pending",
            "progress": 0,
            "stage": "Queued (Local 25-Min MP4 + ZIP)"
        })

    # 3. Order Top 6 API Auto-Upload Slots as 3 Shorts + 3 Long interleaved, followed by remaining 14 ZIP slots
    slots = []
    for i in range(min(3, len(short_items), len(long_items))):
        slots.append(short_items[i])
        slots.append(long_items[i])
    used_top = min(3, len(short_items), len(long_items))
    slots.extend(short_items[used_top:])
    slots.extend(long_items[used_top:])

    for idx, item in enumerate(slots, start=1):
        item["slotIndex"] = idx
        item["preset"] = PRESETS[(idx - 1) % len(PRESETS)]
        if idx <= 6:
            t_disp, t_ist = TOP6_IST_TIMES[idx - 1]
            item["time"] = t_disp
            item["targetPublishTime"] = t_ist
            item["stage"] = "Queued (API Auto-Upload Slot)"
        q_idx += 1

    queue_data = {
        "activeDate": active_date,
        "autoScheduleYouTube": True,
        "maxDailyUploads": 6,
        "totalDailySlots": len(slots),
        "updatedAt": datetime.utcnow().isoformat() + "Z",
        "slots": slots,
    }

    if not dry_run:
        with open(QUEUE_PATH, "w", encoding="utf-8") as f:
            json.dump(queue_data, f, indent=2, ensure_ascii=False)
        print(f"✅ Built {len(slots)}-slot queue ({sum(1 for s in slots if s['format']=='long_form')} Long + {sum(1 for s in slots if s['format']=='short')} Shorts) -> {QUEUE_PATH}")
    else:
        print(f"[DRY RUN] Would build {len(slots)} slots")

    return queue_data


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=datetime.now(IST_TZ).strftime("%Y-%m-%d"))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true", help="Overwrite existing queue for the same date")
    args = parser.parse_args()
    build_daily_20_queue(args.date, dry_run=args.dry_run, force=args.force)
