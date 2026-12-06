import subprocess
import os

ffmpeg = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"
ffprobe = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffprobe.exe"

slides = [
    {"id": "sl_00_bismillah", "duration": 6.03},
    {"id": "sl_01", "duration": 6.645},
    {"id": "sl_02", "duration": 4.65},
    {"id": "sl_03", "duration": 5.75},
    {"id": "sl_04", "duration": 5.6},
    {"id": "sl_05", "duration": 6.699}
]

cfile = r"C:\Users\Huzeif\Downloads\Quran-Voice-Clone\Quran-Voice-Clone\data\jobs\job_test_falaq_anti_claim\test_concat_drift.txt"
frame = r"C:\Users\Huzeif\Downloads\Quran-Voice-Clone\Quran-Voice-Clone\data\jobs\job_test_falaq_anti_claim\test_visual_frame.png".replace("\\", "/")

with open(cfile, "w", encoding="utf-8") as f:
    for _ in range(14):
        for s in slides:
            f.write(f"file '{frame}'\nduration {s['duration']}\n")
    f.write(f"file '{frame}'\n")

out_v = r"C:\Users\Huzeif\Downloads\Quran-Voice-Clone\Quran-Voice-Clone\data\jobs\job_test_falaq_anti_claim\test_v_drift.mp4"
cmd = [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", cfile, "-c:v", "libx264", "-pix_fmt", "yuv420p", out_v]
subprocess.run(cmd, capture_output=True)

res = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", out_v], capture_output=True, text=True)
print("Slides sum * 14:", 35.374 * 14)
print("FFmpeg Video Concat Output duration:", res.stdout.strip())
