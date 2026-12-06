import sys, os, subprocess, time
sys.path.insert(0, 'scripts')
from render_video_engine import FFMPEG_EXE

img = os.path.abspath('assets/thumbnail_bgs/bg_night_stars.jpg')
out_loop = os.path.abspath('test_seamless_loop.mp4')

# 30 seconds at 30 fps = 900 frames
# Sinusoidal breathing: z oscillates between 1.05 and 1.12; x and y oscillate smoothly
# At t=0 and t=30 (frame 0 and frame 900): sin(0)=sin(2*PI)=0, cos(0)=cos(2*PI)=1!
vf_seamless = (
    "scale=2160:1215,"
    "zoompan=z='1.06+0.04*cos(2*PI*on/900)':"
    "x='iw/2-(iw/zoom/2)+25*sin(2*PI*on/900)':"
    "y='ih/2-(ih/zoom/2)+15*sin(4*PI*on/900)':"
    "d=900:s=1920x1080:fps=30"
)

cmd = [
    FFMPEG_EXE, '-y',
    '-loop', '1', '-i', img,
    '-vf', vf_seamless,
    '-t', '30',
    '-c:v', 'libx264', '-preset', 'fast', '-pix_fmt', 'yuv420p',
    out_loop
]

t0 = time.time()
res = subprocess.run(cmd, capture_output=True, text=True)
print('Seamless loop generated code:', res.returncode, 'Time:', round(time.time() - t0, 2), 's')
if os.path.exists(out_loop):
    print('Size:', os.path.getsize(out_loop), 'bytes')
