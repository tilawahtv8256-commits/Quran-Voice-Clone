import hashlib
import json
import os

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THUMB_BGS_DIR = os.path.join(ROOT_DIR, "assets", "thumbnail_bgs")
HISTORY_PATH = os.path.join(ROOT_DIR, "data", "used_backgrounds.json")

PRESET_PREFIX_MAP = {
    "morning_barakah": ("bg_morning_", "bg_golden_peaks", "bg_nature_"),
    "night_moon": ("bg_night_", "bg_night_stars"),
    "two_oceans": ("bg_ocean_", "bg_deep_ocean"),
    "rain_sleep": ("bg_rain_", "bg_ocean_mountains", "bg_ocean_"),
    "nature_particles": ("bg_nature_", "bg_morning_", "bg_ocean_"),
}


# Strict Islamic & Serene Sanctuary allowlist (no off-theme/random images allowed)
STRICT_ISLAMIC_ALLOWLIST = {
    "zikrullah_fatiha_sanctuary.png",
    "bg_tulip_broadcast.png",
    "bg_golden_peaks.jpg",
    "bg_deep_ocean.jpg",
    "bg_ocean_mountains.jpg",
    "bg_night_stars.jpg",
    "bg_morning_01.jpg", "bg_morning_02.jpg", "bg_morning_03.jpg", "bg_morning_04.jpg", "bg_morning_05.jpg",
    "bg_nature_01.jpg", "bg_nature_02.jpg", "bg_nature_03.jpg",
    "bg_night_01.jpg", "bg_night_02.jpg", "bg_night_03.jpg", "bg_night_05.jpg",
    "bg_ocean_01.jpg", "bg_ocean_02.jpg", "bg_ocean_03.jpg", "bg_ocean_04.jpg",
    "bg_rain_01.jpg", "bg_rain_02.jpg", "bg_rain_03.jpg",
}


def list_all_backgrounds():
    if not os.path.exists(THUMB_BGS_DIR):
        return []
    files = [
        f for f in sorted(os.listdir(THUMB_BGS_DIR))
        if f.lower().endswith((".jpg", ".jpeg", ".png"))
        and (f in STRICT_ISLAMIC_ALLOWLIST or f.startswith("islamic_"))
        and os.path.getsize(os.path.join(THUMB_BGS_DIR, f)) > 40000
    ]
    return files


def get_mood_candidates(preset_key):
    all_bgs = list_all_backgrounds()
    if not all_bgs:
        return []
    prefixes = PRESET_PREFIX_MAP.get(preset_key, ())
    primary = [f for f in all_bgs if any(f.startswith(p) for p in prefixes)]
    # Always include full pool as fallback so we never repeat before exhausting all images
    others = [f for f in all_bgs if f not in primary]
    return primary + others


def _load_history():
    if not os.path.exists(HISTORY_PATH):
        return {"recent": [], "jobMap": {}}
    try:
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return {"recent": [], "jobMap": {}}
        data.setdefault("recent", [])
        data.setdefault("jobMap", {})
        return data
    except Exception:
        return {"recent": [], "jobMap": {}}


def _save_history(hist):
    os.makedirs(os.path.dirname(HISTORY_PATH), exist_ok=True)
    # Keep last 60 entries in recent ring
    hist["recent"] = hist.get("recent", [])[-60:]
    with open(HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(hist, f, indent=2, ensure_ascii=False)


def pick_unique_background(preset_key="nature_particles", job_id=None, surah_num=None, slot_idx=None, exclude=None):
    """
    Pick a unique, non-repeating background image filename from assets/thumbnail_bgs.
    Prioritizes mood-matching images that have NOT been used recently.
    Persists jobId -> bg mapping so video and thumbnail for the same job stay matched
    while consecutive jobs NEVER repeat the same image.
    """
    all_bgs = list_all_backgrounds()
    if not all_bgs:
        return None

    hist = _load_history()
    job_map = hist["jobMap"]
    recent = hist["recent"]
    exclude_set = set(exclude or [])

    if job_id and job_id in job_map and job_map[job_id] in all_bgs and job_map[job_id] not in exclude_set:
        return job_map[job_id]

    candidates = get_mood_candidates(preset_key)
    pool = [c for c in candidates if c not in exclude_set] or all_bgs

    # Deterministic rotation seed from job_id / surah_num / slot_idx
    seed_str = f"{job_id or ''}:{surah_num or 1}:{slot_idx or 0}:{preset_key}"
    seed_idx = int(hashlib.md5(seed_str.encode("utf-8")).hexdigest(), 16)

    # Prefer mood-matching images not in recent history (last len(all_bgs)-1 picks)
    window = max(1, len(all_bgs) - 2)
    recent_set = set(recent[-window:])
    prefixes = PRESET_PREFIX_MAP.get(preset_key, ())
    mood_only = [c for c in pool if any(c.startswith(p) for p in prefixes)]

    fresh_mood = [c for c in mood_only if c not in recent_set]
    fresh_any = [c for c in pool if c not in recent_set]

    if fresh_mood:
        chosen = fresh_mood[seed_idx % len(fresh_mood)]
    elif fresh_any:
        chosen = fresh_any[seed_idx % len(fresh_any)]
    else:
        # Pick the least-recently-used image from pool
        last_pos = {img: i for i, img in enumerate(recent)}
        chosen = min(pool, key=lambda img: last_pos.get(img, -1))

    recent.append(chosen)
    if job_id:
        job_map[job_id] = chosen
    _save_history(hist)
    return chosen


def pick_scene_sequence(preset_key="nature_particles", job_id=None, surah_num=None, slot_idx=None, count=3):
    """Return a list of distinct background images for multi-scene video transitions."""
    all_bgs = list_all_backgrounds()
    if not all_bgs:
        return []
    first = pick_unique_background(preset_key=preset_key, job_id=job_id, surah_num=surah_num, slot_idx=slot_idx)
    scenes = [first] if first else []
    candidates = [c for c in get_mood_candidates(preset_key) if c not in scenes]
    seed_str = f"{job_id or ''}:{surah_num or 1}:{slot_idx or 0}"
    offset = int(hashlib.md5(seed_str.encode("utf-8")).hexdigest(), 16)
    for i in range(max(0, count - len(scenes))):
        if not candidates:
            break
        pick = candidates[(offset + i * 3) % len(candidates)]
        scenes.append(pick)
        candidates.remove(pick)
    return scenes
