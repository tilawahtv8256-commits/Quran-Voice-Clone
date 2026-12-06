import argparse
import json
import os
import sys
from datetime import datetime, timedelta

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, "data")
QUEUE_PATH = os.path.join(DATA_DIR, "autopilot_queue.json")
CATALOG_PATH = os.path.join(DATA_DIR, "master_catalog_5000.json")
LEDGER_PATH = os.path.join(DATA_DIR, "published_ledger.json")

DAILY_TIME_SLOTS_25 = [
    "05:00 AM", "05:45 AM", "06:30 AM", "07:15 AM", "08:00 AM",
    "08:45 AM", "09:30 AM", "10:15 AM", "11:00 AM", "11:45 AM",
    "12:30 PM", "01:15 PM", "02:00 PM", "02:45 PM", "03:30 PM",
    "04:15 PM", "05:00 PM", "05:45 PM", "06:30 PM", "07:15 PM",
    "08:00 PM", "08:45 PM", "09:30 PM", "10:30 PM", "11:45 PM",
]

TIER_LABELS = {
    "full_surah": "The 114 Canonical Series (Full Surah)",
    "mushaf_page": "Mushaf Page Sanctuary (8-12 Min)",
    "power_short": "High-Impact Quran Short (30-59s)",
}


def load_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


MOOD_PREFS = {
    "morning": {"surahs": {36, 1, 56, 55, 78, 87, 93, 94}, "presets": {"morning_barakah", "nature_particles"}},
    "midday": {"surahs": {12, 19, 20, 14, 24, 31, 39, 48, 50, 13, 15, 16, 17, 21, 23, 25}, "presets": {"two_oceans", "nature_particles", "morning_barakah"}},
    "evening": {"surahs": {67, 55, 56, 73, 49, 59, 71, 64, 68, 76, 89}, "presets": {"two_oceans", "night_moon", "nature_particles"}},
    "night": {"surahs": {67, 2, 18, 32, 97, 112, 113, 114, 109}, "presets": {"rain_sleep", "night_moon"}},
}


def build_time_slots(count):
    if count <= len(DAILY_TIME_SLOTS_25):
        if count == len(DAILY_TIME_SLOTS_25):
            return list(DAILY_TIME_SLOTS_25)
        # Evenly sample across 05:00 AM .. 11:45 PM
        step = (len(DAILY_TIME_SLOTS_25) - 1) / max(1, count - 1)
        return [DAILY_TIME_SLOTS_25[round(i * step)] for i in range(count)]
    return [DAILY_TIME_SLOTS_25[i % len(DAILY_TIME_SLOTS_25)] for i in range(count)]


def get_slot_mood(time_label):
    dt = datetime.strptime(time_label, "%I:%M %p")
    h = dt.hour
    if 5 <= h < 10:
        return MOOD_PREFS["morning"]
    if 10 <= h < 17:
        return MOOD_PREFS["midday"]
    if 17 <= h < 21:
        return MOOD_PREFS["evening"]
    return MOOD_PREFS["night"]


def pick_balanced_batch(items, published_keys, count, time_labels):
    available = [
        it for it in items
        if it.get("status") != "published" and it.get("contentKey") not in published_keys
    ]
    if not available:
        return []

    by_tier = {
        "full_surah": [it for it in available if it.get("tier") == "full_surah"],
        "mushaf_page": [it for it in available if it.get("tier") == "mushaf_page"],
        "power_short": [it for it in available if it.get("tier") == "power_short"],
    }

    picked = []
    picked_keys = set()
    used_surahs_today = set()
    last_qari = None
    tier_order = ["full_surah", "mushaf_page", "power_short"]

    for slot_idx in range(count):
        tier = tier_order[slot_idx % len(tier_order)]
        pool = by_tier[tier]
        if not pool:
            # Fallback to any non-empty tier
            pool = next((by_tier[t] for t in tier_order if by_tier[t]), [])
        if not pool:
            break

        pref = get_slot_mood(time_labels[slot_idx])
        best = None

        # Pass 1: Ideal time-of-day Surah + preset + fresh Surah today + different Qari from previous slot
        # Pass 2: Fresh Surah today + different Qari from previous slot
        # Pass 3: Different Qari from previous slot
        # Pass 4: Any unused item
        for pass_level in (1, 2, 3, 4):
            for cand in pool:
                k = cand["contentKey"]
                if k in picked_keys:
                    continue
                q = cand.get("qari")
                s = cand.get("surahNumber")
                p = cand.get("preset")
                if pass_level == 1:
                    if q != last_qari and s not in used_surahs_today and s in pref["surahs"] and p in pref["presets"]:
                        best = cand
                        break
                elif pass_level == 2:
                    if q != last_qari and s not in used_surahs_today:
                        best = cand
                        break
                elif pass_level == 3:
                    if q != last_qari:
                        best = cand
                        break
                else:
                    best = cand
                    break
            if best:
                break

        if not best:
            break
        picked.append(best)
        picked_keys.add(best["contentKey"])
        used_surahs_today.add(best.get("surahNumber"))
        last_qari = best.get("qari")

    return picked


def advance_daily_queue(count=20, dry_run=False):
    if not os.path.exists(CATALOG_PATH):
        print(f"Error: {CATALOG_PATH} not found. Run generate_master_catalog_5000.py first.")
        return False

    queue_data = load_json(QUEUE_PATH, {"activeDate": datetime.utcnow().strftime("%Y-%m-%d"), "autoScheduleYouTube": True})
    catalog = load_json(CATALOG_PATH, {"items": []})
    ledger = load_json(LEDGER_PATH, {"publishedKeys": []})
    published_keys = set(ledger.get("publishedKeys", []))

    curr_date_str = queue_data.get("activeDate", datetime.utcnow().strftime("%Y-%m-%d"))
    tomorrow = datetime.utcnow().date() + timedelta(days=1)
    try:
        next_date = max((datetime.strptime(curr_date_str, "%Y-%m-%d") + timedelta(days=1)).date(), tomorrow)
    except Exception:
        next_date = tomorrow
    next_date_str = next_date.strftime("%Y-%m-%d")

    time_labels = build_time_slots(count)
    batch = pick_balanced_batch(catalog.get("items", []), published_keys, count, time_labels)
    if not batch:
        print("No unpublished unique items left in master_catalog_5000.json!")
        return False

    new_slots = []
    for i, item in enumerate(batch):
        slot_idx = i + 1
        time_label = time_labels[i]
        surah_slug = item["surahEnglish"].lower().replace(" ", "-").replace("'", "")
        new_slots.append({
            "slotIndex": slot_idx,
            "time": time_label,
            "targetPublishTime": f"{time_label} IST",
            "contentKey": item["contentKey"],
            "tier": item["tier"],
            "format": item["format"],
            "category": TIER_LABELS.get(item["tier"], item["tier"]),
            "surahNumber": item["surahNumber"],
            "surahEnglish": item["surahEnglish"],
            "surahArabic": item["surahArabic"],
            "ayahStart": item.get("ayahStart"),
            "ayahEnd": item.get("ayahEnd"),
            "pageNumber": item.get("pageNumber"),
            "language": item.get("language", "ar_en"),
            "preset": item.get("preset", "nature_particles"),
            "qari": item["qari"],
            "qariName": item["qariName"],
            "status": "pending",
            "progress": 0,
            "stage": "Pending Zero-Repeat Render",
            "jobId": f"job_slot_{slot_idx}_{surah_slug}_{next_date_str}",
            "youtubeUpload": None,
        })

    queue_data["activeDate"] = next_date_str
    queue_data["updatedAt"] = datetime.utcnow().isoformat() + "Z"
    queue_data["totalDailySlots"] = len(new_slots)
    queue_data["slots"] = new_slots

    if not dry_run:
        with open(QUEUE_PATH, "w", encoding="utf-8") as f:
            json.dump(queue_data, f, indent=2, ensure_ascii=False)

    print(f"{'[DRY-RUN] ' if dry_run else ''}Daily Queue advanced to {next_date_str} ({len(new_slots)} unique slots, {len(published_keys)} already published):")
    for s in new_slots:
        print(f"  Slot {s['slotIndex']:02d} [{s['time']}] ({s['tier']}): {s['contentKey']} | {s['surahEnglish']}")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=20, help="Daily slots count (15-25 supported, default: 20)")
    parser.add_argument("--dry-run", action="store_true", help="Preview without writing autopilot_queue.json")
    args = parser.parse_args()
    ok = advance_daily_queue(count=args.count, dry_run=args.dry_run)
    sys.exit(0 if ok else 1)
