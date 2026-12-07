import json
import os
import urllib.parse
import urllib.request

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THUMB_BGS_DIR = os.path.join(ROOT_DIR, "assets", "thumbnail_bgs")
HISTORY_PATH = os.path.join(ROOT_DIR, "data", "used_backgrounds.json")

ISLAMIC_QUERIES = [
    "islamic mosque architecture night",
    "masjid al haram kaaba mecca",
    "masjid an nabawi medina mosque",
    "islamic lantern ramadan mosque",
    "islamic calligraphy arch mosque interior",
    "grand mosque dome sunset islamic",
    "quran book mosque peaceful light",
    "blue mosque istanbul islamic architecture",
]


def _load_used_urls():
    if not os.path.exists(HISTORY_PATH):
        return set()
    try:
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            return set(json.load(f).get("usedUrls", []))
    except Exception:
        return set()


def _record_used_url(url):
    os.makedirs(os.path.dirname(HISTORY_PATH), exist_ok=True)
    data = {"recent": [], "jobMap": {}, "usedUrls": []}
    if os.path.exists(HISTORY_PATH):
        try:
            with open(HISTORY_PATH, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                data.update(loaded)
        except Exception:
            pass
    urls = data.setdefault("usedUrls", [])
    if url not in urls:
        urls.append(url)
    data["usedUrls"] = urls[-500:]
    with open(HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def _download_file(url, dest_path, headers=None):
    hdrs = {"User-Agent": "TilawahTV-Studio/1.0 (Islamic Quran Broadcast)"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = resp.read()
    if len(data) < 45_000:
        return False
    with open(dest_path, "wb") as f:
        f.write(data)
    return True


def _fetch_from_pexels_photos(query, api_key, used_urls):
    url = f"https://api.pexels.com/v1/search?query={urllib.parse.quote(query)}&per_page=15&orientation=landscape"
    req = urllib.request.Request(url, headers={"Authorization": api_key, "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=12) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    results = []
    for p in payload.get("photos", []):
        img_url = p.get("src", {}).get("large2x") or p.get("src", {}).get("original")
        if img_url and img_url not in used_urls:
            results.append((f"islamic_pexels_{p['id']}.jpg", img_url))
    return results


def _fetch_from_unsplash_api(query, access_key, used_urls):
    url = f"https://api.unsplash.com/search/photos?query={urllib.parse.quote(query)}&per_page=15&orientation=landscape"
    req = urllib.request.Request(url, headers={"Authorization": f"Client-ID {access_key}", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=12) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    results = []
    for p in payload.get("results", []):
        img_url = p.get("urls", {}).get("regular") or p.get("urls", {}).get("full")
        if img_url and img_url not in used_urls:
            results.append((f"islamic_unsplash_{p['id']}.jpg", img_url))
    return results


def _fetch_from_unsplash_public(query, used_urls):
    url = f"https://unsplash.com/napi/search/photos?query={urllib.parse.quote(query)}&per_page=15&orientation=landscape"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    with urllib.request.urlopen(req, timeout=12) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    results = []
    for p in payload.get("results", []):
        if p.get("premium") or p.get("plus"):
            continue
        img_url = p.get("urls", {}).get("regular") or p.get("urls", {}).get("full")
        if img_url and img_url not in used_urls:
            results.append((f"islamic_unsplash_{p['id']}.jpg", img_url))
    return results


def _fetch_from_wikimedia_commons(query, used_urls):
    params = urllib.parse.urlencode({
        "action": "query",
        "generator": "search",
        "gsrnamespace": "6",
        "gsrsearch": f"{query} filetype:bitmap",
        "gsrlimit": "20",
        "prop": "imageinfo",
        "iiprop": "url|mime|size",
        "iiurlwidth": "1920",
        "format": "json",
    })
    url = f"https://commons.wikimedia.org/w/api.php?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "TilawahTV-Studio/1.0 (contact@tilawahtv.local)"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    pages = payload.get("query", {}).get("pages", {})
    results = []
    for pid, page in pages.items():
        infos = page.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        if info.get("mime") not in ("image/jpeg", "image/png"):
            continue
        if (info.get("width") or 0) < 1200 or (info.get("height") or 0) < 720:
            continue
        if (info.get("width") or 0) < (info.get("height") or 0):
            continue
        img_url = info.get("thumburl") or info.get("url")
        if img_url and img_url not in used_urls:
            results.append((f"islamic_commons_{pid}.jpg", img_url))
    return results


def fetch_fresh_islamic_scenes(count=3, seed=0):
    """
    Dynamically download `count` never-before-used free Islamic Mosque/Kaaba/Sanctuary
    visuals into assets/thumbnail_bgs/ from Pexels/Unsplash/Wikimedia Commons.
    Returns list of downloaded filenames (may be empty if offline).
    """
    os.makedirs(THUMB_BGS_DIR, exist_ok=True)
    used_urls = _load_used_urls()
    pexels_key = os.environ.get("PEXELS_API_KEY", "").strip()
    unsplash_key = os.environ.get("UNSPLASH_ACCESS_KEY", "").strip()

    downloaded = []
    for q_offset in range(len(ISLAMIC_QUERIES)):
        if len(downloaded) >= count:
            break
        query = ISLAMIC_QUERIES[(seed + q_offset) % len(ISLAMIC_QUERIES)]
        candidates = []
        if pexels_key:
            try:
                candidates.extend(_fetch_from_pexels_photos(query, pexels_key, used_urls))
            except Exception:
                pass
        if unsplash_key and len(candidates) < count:
            try:
                candidates.extend(_fetch_from_unsplash_api(query, unsplash_key, used_urls))
            except Exception:
                pass
        if len(candidates) < count:
            try:
                candidates.extend(_fetch_from_unsplash_public(query, used_urls))
            except Exception:
                pass
        if len(candidates) < count:
            try:
                candidates.extend(_fetch_from_wikimedia_commons(query, used_urls))
            except Exception:
                pass

        for fname, img_url in candidates:
            if len(downloaded) >= count:
                break
            dest = os.path.join(THUMB_BGS_DIR, fname)
            if os.path.exists(dest) or img_url in used_urls:
                continue
            try:
                if _download_file(img_url, dest):
                    _record_used_url(img_url)
                    used_urls.add(img_url)
                    downloaded.append(fname)
            except Exception:
                continue
    return downloaded


if __name__ == "__main__":
    print("Fetched:", fetch_fresh_islamic_scenes(count=3, seed=1))
