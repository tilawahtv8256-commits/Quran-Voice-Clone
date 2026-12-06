import urllib.request

reciters = [
    'Yasser_Ad-Dussary_128kbps',
    'Nasser_Alqatami_128kbps',
    'Muhammad_Al-Luhaidan_128kbps',
    'Salah_Al_Budair_128kbps',
    'Ali_Jaber_64kbps',
    'Abdullaah_3awwaad_Al-Juhaynee_128kbps'
]

print("Testing EveryAyah CDN availability for Top Safe Reciters:\n")
for r in reciters:
    url = f"https://everyayah.com/data/{r}/111001.mp3"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            print(f"{r:<40} : OK (Status {resp.status}, {resp.headers.get('Content-Length')} bytes)")
    except Exception as e:
        print(f"{r:<40} : FAILED ({e})")
