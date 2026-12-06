import json
import os
import urllib.parse
import urllib.request
from PIL import Image

ROOT_DIR = r"c:\Huzeif Data\Quran-Voice-Clone\Quran-Voice-Clone"
BG_DIR = os.path.join(ROOT_DIR, "assets", "thumbnail_bgs")
os.makedirs(BG_DIR, exist_ok=True)

CATEGORY_QUERIES = {
    "morning": [
        "sunrise mountain peaks golden light landscape",
        "desert sand dunes sunrise golden",
        "misty valley sunrise morning light",
        "mosque silhouette sunrise dawn sky",
        "golden sunset clouds mountains panorama",
    ],
    "night": [
        "milky way night sky stars mountains",
        "aurora borealis northern lights night sky",
        "full moon night ocean clouds",
        "crescent moon twilight night sky",
        "starry night desert landscape canyon",
    ],
    "ocean": [
        "ocean waves sunset dramatic sea cliffs",
        "calm lake mountain reflection twilight",
        "waterfall canyon moss forest",
        "turquoise sea aerial coast waves",
        "fjord misty mountains water reflection",
    ],
    "rain": [
        "misty pine forest fog rain",
        "rainy forest green moss stream",
        "storm clouds dramatic sky landscape",
        "bamboo forest mist green serene",
        "autumn forest sunbeams mist",
    ],
    "nature": [
        "dramatic canyon sunset clouds",
        "lavender field sunset horizon",
        "snowy alpine peaks twilight alpenglow",
        "volcanic black sand beach mist",
        "sahara dunes twilight sky",
    ],
}

HEADERS = {"User-Agent": "TilawahStudioAssetFetcher/1.0 (contact@tilawahtv.local)"}

def search_commons(query, limit=12):
    url = (
        "https://commons.wikimedia.org/w/api.php?"
        + urllib.parse.urlencode({
            "action": "query",
            "generator": "search",
            "gsrnamespace": "6",
            "gsrsearch": f"{query} filetype:bitmap",
            "gsrlimit": str(limit),
            "prop": "imageinfo",
            "iiprop": "url|size|mime",
            "iiurlwidth": "1920",
            "format": "json",
        })
    )
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.loads(r.read().decode("utf-8"))
    results = []
    for p in data.get("query", {}).get("pages", {}).values():
        title = p.get("title", "")
        ii = (p.get("imageinfo") or [{}])[0]
        w = ii.get("width", 0)
        h = ii.get("height", 0)
        mime = ii.get("mime", "")
        if mime not in ("image/jpeg", "image/png"):
            continue
        if w < 1600 or h < 900 or w <= h:
            continue
        # Skip maps, diagrams, scans, people/portraits
        low_t = title.lower()
        if any(bad in low_t for bad in ("map", "diagram", "chart", "logo", "flag", "portrait", "crop", "stamp", "coin")):
            continue
        dl_url = ii.get("thumburl") or ii.get("url")
        if dl_url:
            results.append((title, w, h, dl_url))
    return results

def main():
    downloaded = {}
    seen_titles = set()
    for cat, queries in CATEGORY_QUERIES.items():
        cat_count = 0
        for q in queries:
            if cat_count >= 5:
                break
            try:
                cands = search_commons(q, limit=10)
            except Exception as e:
                print(f"Search error ({q}): {e}")
                continue
            for title, w, h, dl_url in cands:
                if title in seen_titles:
                    continue
                fname = f"bg_{cat}_{cat_count + 1:02d}.jpg"
                out_path = os.path.join(BG_DIR, fname)
                if os.path.exists(out_path) and os.path.getsize(out_path) > 50000:
                    seen_titles.add(title)
                    downloaded.setdefault(cat, []).append(fname)
                    cat_count += 1
                    break
                try:
                    req = urllib.request.Request(dl_url, headers=HEADERS)
                    with urllib.request.urlopen(req, timeout=20) as resp:
                        raw = resp.read()
                    tmp_path = out_path + ".tmp"
                    with open(tmp_path, "wb") as f:
                        f.write(raw)
                    with Image.open(tmp_path) as im:
                        im = im.convert("RGB")
                        # Center crop/resize to exact 1920x1080 16:9
                        tw, th = 1920, 1080
                        iw, ih = im.size
                        target_ratio = tw / th
                        cur_ratio = iw / ih
                        if cur_ratio > target_ratio:
                            new_w = int(ih * target_ratio)
                            left = (iw - new_w) // 2
                            im = im.crop((left, 0, left + new_w, ih))
                        else:
                            new_h = int(iw / target_ratio)
                            top = (ih - new_h) // 2
                            im = im.crop((0, top, iw, top + new_h))
                        im = im.resize((tw, th), Image.Resampling.LANCZOS)
                        im.save(out_path, "JPEG", quality=92)
                    os.remove(tmp_path)
                    seen_titles.add(title)
                    downloaded.setdefault(cat, []).append(fname)
                    cat_count += 1
                    print(f"Saved {fname} <- {title} ({w}x{h})")
                    break
                except Exception as e:
                    print(f"Download failed for {title}: {e}")
                    if os.path.exists(out_path + ".tmp"):
                        os.remove(out_path + ".tmp")
    print("\nSummary:", json.dumps(downloaded, indent=2))

if __name__ == "__main__":
    main()
