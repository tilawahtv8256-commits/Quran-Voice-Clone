import urllib.request
import json

url = 'https://api.alquran.cloud/v1/edition?format=audio&type=versebyverse'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req) as resp:
    data = json.loads(resp.read().decode('utf-8'))

items = data.get('data', [])
print(f"Total verse-by-verse editions: {len(items)}\n")
for it in items:
    print(f"{it['identifier']:<28} | {it['englishName']:<35} | {it.get('bitrate', '')}")
