import urllib.request
import urllib.parse
import json
import os

with open('data/dawateislami_qari_asad_map.json', 'r', encoding='utf-8') as f:
    d = json.load(f)

fn = d[str(32)]
quoted_fn = urllib.parse.quote(fn)
url = f"https://archive.org/download/RecitationQuranByQariAsadRazaAttariBestInTheWorldDawatEIslami/{quoted_fn}"
print("Checking URL:", url)

headers = {"User-Agent": "Mozilla/5.0"}
req = urllib.request.Request(url, headers=headers)
try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        size = int(resp.headers.get('Content-Length', 0))
        print("Success! HTTP", resp.status, "File size:", size, "bytes (~", round(size/(1024*1024), 2), "MB )")
except Exception as e:
    print("Failed:", e)
