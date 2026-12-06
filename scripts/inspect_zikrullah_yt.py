import urllib.request
import re
import json

headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
url = 'https://www.youtube.com/results?search_query=Zikrullah+TV+Surah'
req = urllib.request.Request(url, headers=headers)
with urllib.request.urlopen(req) as r:
    html = r.read().decode('utf-8')

video_ids = list(dict.fromkeys(re.findall(r'/watch\?v=([a-zA-Z0-9_-]{11})', html)))
print('Found video IDs:', video_ids[:6])

for vid in video_ids[:3]:
    v_url = f'https://www.youtube.com/watch?v={vid}'
    req_v = urllib.request.Request(v_url, headers=headers)
    try:
        with urllib.request.urlopen(req_v) as rv:
            v_html = rv.read().decode('utf-8')
        title_m = re.search(r'<title>(.*?)</title>', v_html)
        desc_m = re.search(r'"shortDescription":"(.*?)"', v_html)
        keywords_m = re.search(r'"keywords":(\[.*?\])', v_html)
        print("="*60)
        print("VIDEO ID:", vid)
        print("TITLE:", title_m.group(1) if title_m else "")
        if keywords_m:
            try:
                print("KEYWORDS/TAGS:", json.loads(keywords_m.group(1)))
            except:
                pass
        if desc_m:
            raw_desc = desc_m.group(1).encode('utf-8').decode('unicode_escape')
            print("DESCRIPTION (First 500 chars):\n", raw_desc[:500])
    except Exception as e:
        print("Error fetching video:", e)
