import urllib.request
import json

url = 'https://api.alquran.cloud/v1/edition?format=audio'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req) as resp:
    data = json.loads(resp.read().decode('utf-8'))

items = data.get('data', [])
# Filter pure Arabic reciters
arabic = [it for it in items if it.get('language') == 'ar']

# Exclude the 5 over-commercialized ones registered by Salam Network/Rotana
claimed = {'ar.alafasy', 'ar.mahermuaiqly', 'ar.shaatree', 'ar.abdurrahmaansudais', 'ar.saoodshuraym', 'ar.ahmedajamy'}

safe_top = [it for it in arabic if it['identifier'] not in claimed]

print(f"Total safe Arabic editions: {len(safe_top)}\n")
for it in safe_top[:30]:
    print(f"{it['identifier']:<28} | {it['englishName']}")
