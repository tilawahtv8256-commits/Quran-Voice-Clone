import sys, os, subprocess, time
sys.path.insert(0, 'scripts')
from render_video_engine import FFMPEG_EXE

# Paths
video_bg = os.path.abspath('assets/video_bgs/nature_particles_loop.mp4')
slide = os.path.abspath('test_glass_slide.png')
soundbed = os.path.abspath('assets/audio/rain_soundbed.wav')
audio_in = os.path.abspath('data/jobs/job_slot_3_maryam/pure_surah_unclaimed.wav')
out_mp4 = os.path.abspath('scratch/test_v2_sample.mp4')

# Create a 6-second concat file
concat_txt = os.path.abspath('scratch/test_v2_concat.txt')
with open(concat_txt, 'w', encoding='utf-8') as f:
    f.write(f"file '{slide.replace(chr(92), '/')}'\nduration 6.0\n")
    f.write(f"file '{slide.replace(chr(92), '/')}'\n")

# Master 6s of audio with soundbed
audio_out = os.path.abspath('scratch/test_v2_audio.wav')
filter_audio = (
    "[0:a]aresample=44100,aformat=channel_layouts=stereo:sample_rates=44100,"
    "highpass=f=65,"
    "agate=threshold=0.018:ratio=4:range=0.08:attack=25:release=220,"
    "asplit=2[dry][wet_in];"
    "[wet_in]adelay=35|65,aecho=0.82:0.50:160|320:0.14|0.07,lowpass=f=9500,volume=0.28[wet];"
    "[dry][wet]amix=inputs=2:duration=first:dropout_transition=2,volume=1.4[voice_mixed];"
    "[1:a]aloop=loop=-1:size=2e+09,lowpass=f=2600,volume=0.05[bed_ambient];"
    "[voice_mixed][bed_ambient]amix=inputs=2:duration=first:dropout_transition=2[mixed];"
    "[mixed]loudnorm=I=-16:TP=-1.0:LRA=10[aout]"
)
cmd_audio = [
    FFMPEG_EXE, '-y',
    '-i', audio_in,
    '-i', soundbed,
    '-filter_complex', filter_audio,
    '-map', '[aout]',
    '-t', '6',
    '-c:a', 'pcm_s16le',
    audio_out
]
res_a = subprocess.run(cmd_audio, capture_output=True, text=True)
print("Audio master result:", res_a.returncode)

# Video mux with video background loop + transparent glass slide
cmd_video = [
    FFMPEG_EXE, '-y',
    '-stream_loop', '-1', '-i', video_bg,
    '-f', 'concat', '-safe', '0', '-i', concat_txt,
    '-i', audio_out,
    '-filter_complex', '[0:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080[bg];[bg][1:v]overlay=0:0[vout]',
    '-map', '[vout]',
    '-map', '2:a',
    '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p',
    '-c:a', 'aac', '-b:a', '192k',
    '-shortest',
    out_mp4
]
t0 = time.time()
res_v = subprocess.run(cmd_video, capture_output=True, text=True)
print("Video render result:", res_v.returncode, "Time:", round(time.time() - t0, 2), "s")
if os.path.exists(out_mp4):
    print("Rendered V2 Sample Size:", os.path.getsize(out_mp4), "bytes")
else:
    print("Stderr:", res_v.stderr[-300:])
