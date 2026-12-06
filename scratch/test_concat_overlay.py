import sys, os, subprocess, time
sys.path.insert(0, 'scripts')
from render_video_engine import FFMPEG_EXE

# Create a dummy concat file with our test_glass_slide.png repeated 3 times with durations 3s each (9s total)
slide = os.path.abspath('test_glass_slide.png').replace('\\', '/')
concat_txt = os.path.abspath('scratch_concat.txt')
with open(concat_txt, 'w', encoding='utf-8') as f:
    f.write(f"file '{slide}'\nduration 3.0\n")
    f.write(f"file '{slide}'\nduration 3.0\n")
    f.write(f"file '{slide}'\nduration 3.0\n")
    f.write(f"file '{slide}'\n")

img = os.path.abspath('assets/thumbnail_bgs/bg_night_stars.jpg')
out = os.path.abspath('test_concat_overlay.mp4')

# Background: 9s Ken burns; Foreground: Concat of slides
filter_complex = (
    "[0:v]scale=2160:1215,zoompan=z='min(zoom+0.0004,1.15)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=270:s=1920x1080:fps=30[bg];"
    "[bg][1:v]overlay=0:0[v]"
)

cmd = [
    FFMPEG_EXE, '-y',
    '-loop', '1', '-i', img,
    '-f', 'concat', '-safe', '0', '-i', concat_txt,
    '-filter_complex', filter_complex,
    '-map', '[v]',
    '-t', '9',
    '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p',
    out
]

t0 = time.time()
res = subprocess.run(cmd, capture_output=True, text=True)
print('Return code:', res.returncode, 'Time taken:', round(time.time() - t0, 2), 's')
if os.path.exists(out):
    print('Size:', os.path.getsize(out), 'bytes')
    os.remove(out)
else:
    print('Stderr:', res.stderr[-400:])
if os.path.exists(concat_txt):
    os.remove(concat_txt)
