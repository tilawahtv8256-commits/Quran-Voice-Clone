import urllib.request
import json

# Check top candidate qaris for Surah 111 (5 ayahs)
candidates = [
    'ar.abdullahawadaljuhani',
    'ar.nasseralqatami',
    'ar.muhammadalluhaidan',
    'ar.salahalbudair',
    'ar.hanirifai',
    'ar.abdulazizazzahrani',
    'ar.hudhaify',
    'ar.ibrahimakhbar',
    'ar.muhammadayyoub',
    'ar.muhammadjibreel',
    'ar.abdullahbasfar',
    'ar.abdulbasitmurattal',
    'ar.minshawi',
    'ar.husary'
]

print("Verifying Ayah Audio URL for candidates:\n")
for c in candidates:
    url = f"https://api.alquran.cloud/v1/surah/111/{c}"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            d = json.loads(resp.read().decode('utf-8'))
            ayahs = d.get('data', {}).get('ayahs', [])
            has_audio = ayahs and ayahs[0].get('audio') is not None
            sample_url = ayahs[0].get('audio') if has_audio else "NO_AUDIO_FIELD"
            print(f"{c:<26} : {'OK' if has_audio else 'NO AUDIO':<10} | {sample_url}")
    except Exception as e:
        print(f"{c:<26} : ERROR ({e})")
