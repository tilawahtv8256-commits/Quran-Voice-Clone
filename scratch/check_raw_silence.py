import sys, os, subprocess
sys.path.insert(0, 'scripts')
from render_video_engine import FFMPEG_EXE

cmd = [
    FFMPEG_EXE, '-i', 'data/jobs/job_slot_1_yaseen/raw_recitation.mp3',
    '-t', '35',
    '-af', 'silencedetect=noise=-30dB:d=0.2',
    '-f', 'null', '-'
]
res = subprocess.run(cmd, capture_output=True, text=True)
for line in res.stderr.splitlines():
    if 'silencedetect' in line:
        print(line)
