import sys, os, subprocess, time
sys.path.insert(0, 'scripts')
from render_video_engine import FFMPEG_EXE

img = os.path.abspath('assets/thumbnail_bgs/bg_night_stars.jpg')
out = os.path.abspath('test_kenburns.mp4')
vf_filter = "zoompan=z='min(zoom+0.0005,1.25)':x='iw/2-(iw/zoom/2)+sin(on/50)*20':y='ih/2-(ih/zoom/2)':d=150:s=1920x1080:fps=30"
cmd = [
    FFMPEG_EXE, '-y', '-loop', '1', '-i', img,
    '-vf', vf_filter,
    '-t', '5', '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', out
]
t0 = time.time()
res = subprocess.run(cmd, capture_output=True, text=True)
print('Return code:', res.returncode, 'Time taken:', round(time.time() - t0, 2), 's')
if os.path.exists(out):
    print('Size:', os.path.getsize(out), 'bytes')
    os.remove(out)
else:
    print('Stderr:', res.stderr[-400:])
