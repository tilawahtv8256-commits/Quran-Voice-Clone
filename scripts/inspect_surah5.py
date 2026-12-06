import urllib.request
import urllib.parse
import json
import os
import subprocess

FFMPEG_EXE = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"
FFPROBE_EXE = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffprobe.exe"

with open('data/dawateislami_qari_asad_map.json', 'r', encoding='utf-8') as f:
    d = json.load(f)

fn = d[str(5)]
quoted_fn = urllib.parse.quote(fn)
url = f"https://archive.org/download/RecitationQuranByQariAsadRazaAttariBestInTheWorldDawatEIslami/{quoted_fn}"

target_dir = "data/jobs/job_slot_2_al-maaida"
os.makedirs(target_dir, exist_ok=True)
raw_path = os.path.join(target_dir, "raw_recitation.mp3")

print(f"Checking Surah 5 from Archive.org: {url}")
headers = {"User-Agent": "Mozilla/5.0"}
req = urllib.request.Request(url, headers=headers)
with urllib.request.urlopen(req, timeout=30) as resp, open(raw_path, "wb") as out_f:
    out_f.write(resp.read())

print(f"Downloaded Surah 5: {raw_path} ({os.path.getsize(raw_path)} bytes)")

res = subprocess.run([
    FFPROBE_EXE, "-v", "error", "-show_entries", "format=duration", "-of", "json",
    raw_path
], capture_output=True, text=True)
print("Duration info:", res.stdout)
