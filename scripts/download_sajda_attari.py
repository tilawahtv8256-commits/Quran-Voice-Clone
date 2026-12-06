import urllib.request
import urllib.parse
import json
import os
import soundfile as sf
import subprocess

FFMPEG_EXE = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"

with open('data/dawateislami_qari_asad_map.json', 'r', encoding='utf-8') as f:
    d = json.load(f)

fn = d[str(32)]
quoted_fn = urllib.parse.quote(fn)
url = f"https://archive.org/download/RecitationQuranByQariAsadRazaAttariBestInTheWorldDawatEIslami/{quoted_fn}"

target_dir = "data/jobs/job_slot_5_as-sajda"
os.makedirs(target_dir, exist_ok=True)
raw_path = os.path.join(target_dir, "raw_recitation.mp3")

print("Downloading authentic Qari Asad Attari Surah 32...")
headers = {"User-Agent": "Mozilla/5.0"}
req = urllib.request.Request(url, headers=headers)
with urllib.request.urlopen(req, timeout=30) as resp, open(raw_path, "wb") as out_f:
    out_f.write(resp.read())

print(f"Downloaded: {raw_path} ({os.path.getsize(raw_path)} bytes)")

# Probe duration
cmd = [
    r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffprobe.exe",
    "-v", "error", "-show_entries", "format=duration", "-of", "json",
    raw_path
]
res = subprocess.run(cmd, capture_output=True, text=True)
print("ffprobe info:", res.stdout)
