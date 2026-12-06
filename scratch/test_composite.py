import sys, os, subprocess, time
sys.path.insert(0, 'scripts')
from render_video_engine import FFMPEG_EXE

img = os.path.abspath('assets/thumbnail_bgs/bg_night_stars.jpg')
slide = os.path.abspath('test_glass_slide.png')
out = os.path.abspath('test_composite_preview.mp4')

# 1. Background video with gentle cinematic Ken Burns motion
# 2. Transparent slide overlay with a 0.5s fade-in and 0.5s fade-out!
filter_complex = (
    "[0:v]scale=2160:1215,zoompan=z='min(zoom+0.0004,1.15)':x='iw/2-(iw/zoom/2)+sin(on/60)*15':y='ih/2-(ih/zoom/2)':d=180:s=1920x1080:fps=30[bg];"
    "[1:v]format=rgba,fade=in:st=0:d=0.5:alpha=1,fade=out:st=4.5:d=0.5:alpha=1[fg];"
    "[bg][fg]overlay=0:0[v]"
)

cmd = [
    FFMPEG_EXE, '-y',
    '-loop', '1', '-i', img,
    '-loop', '1', '-i', slide,
    '-filter_complex', filter_complex,
    '-map', '[v]',
    '-t', '5',
    '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
    out
]

t0 = time.time()
res = subprocess.run(cmd, capture_output=True, text=True)
print('Composite Return Code:', res.returncode, 'Time taken:', round(time.time() - t0, 2), 's')
if os.path.exists(out):
    print('Rendered Composite MP4 Size:', os.path.getsize(out), 'bytes')
else:
    print('Stderr:', res.stderr[-400:])
