import urllib.request
import json

url = 'https://api.alquran.cloud/v1/edition?format=audio'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req) as resp:
    data = json.loads(resp.read().decode('utf-8'))
all_ids = {it['identifier']: it['englishName'] for it in data.get('data', [])}

targets = [
    'ar.abdullahawadaljuhani',
    'ar.yasseraldossari',
    'ar.nasseralqatami',
    'ar.muhammadalluhaidan',
    'ar.salahalbudair',
    'ar.hanirifai',
    'ar.khalidaljaleel',
    'ar.idreesabkar',
    'ar.wadihalyamani',
    'ar.bandarbaleela',
    'ar.abdulazizazzahrani',
    'ar.salahbaothman'
]

print("Target Reciters CDN Availability:\n")
for t in targets:
    name = all_ids.get(t)
    status = "AVAILABLE" if name else "NOT FOUND"
    print(f"{t:<28} : {status:<12} | {name or ''}")
