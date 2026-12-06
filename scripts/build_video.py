import os
import sys
import subprocess

def build_zikrullah_video():
    job_dir = "data/jobs/job_4936868aa59a"
    audio_path = os.path.join(job_dir, "audio.wav")
    output_video = os.path.join(job_dir, "video.mp4")
    
    concat_file = os.path.join(job_dir, "concat.txt")
    with open(concat_file, "w", encoding="utf-8") as f:
        f.write("file 'data/jobs/job_4936868aa59a/frames/frame_01_intro.png'\nduration 7.0\n")
        f.write("file 'data/jobs/job_4936868aa59a/frames/frame_02_part1.png'\nduration 16.0\n")
        f.write("file 'data/jobs/job_4936868aa59a/frames/frame_03_part2.png'\nduration 18.2\n")
        f.write("file 'data/jobs/job_4936868aa59a/frames/frame_03_part2.png'\n")
        
    ffmpeg_exe = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"
    
    cmd = [
        ffmpeg_exe,
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", concat_file,
        "-i", audio_path,
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        output_video
    ]
    
    print("Running FFmpeg video render...")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode == 0:
        print(f"Video created successfully: {output_video}")
    else:
        print("FFmpeg error:", res.stderr)
        sys.exit(1)

if __name__ == "__main__":
    build_zikrullah_video()
