import urllib.request

endpoints = {
    "ar.alafasy": "https://server8.mp3quran.net/afs/001.mp3",
    "ar.hudhaify": "https://server9.mp3quran.net/hthfi/001.mp3",
    "ar.yasseraldossari": "https://server11.mp3quran.net/yasser/001.mp3",
    "ar.abdullahjuhany": "https://server13.mp3quran.net/jhn/001.mp3",
    "ar.mahermuaiqly": "https://server12.mp3quran.net/maher/001.mp3",
    "ar.husary": "https://server13.mp3quran.net/husr/001.mp3"
}

for name, url in endpoints.items():
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            print(f"{name}: OK status={resp.status} length={resp.getheader('Content-Length')}")
    except Exception as e:
        print(f"{name}: ERROR ({e})")
