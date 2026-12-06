import os
import urllib.request
import subprocess

def build_full_audio():
    job_dir = "data/jobs/job_4936868aa59a"
    audio_wav = os.path.join(job_dir, "audio.wav")
    
    # 1. Download Bismillah (1:1) and Surah An-Naas (114:1-6)
    audio_files = []
    
    # Bismillah is global ayah 1
    bismillah_url = "https://cdn.islamic.network/quran/audio/128/ar.alafasy/1.mp3"
    bismillah_file = os.path.join(job_dir, "seg_00_bismillah.mp3")
    if not os.path.exists(bismillah_file):
        urllib.request.urlretrieve(bismillah_url, bismillah_file)
    audio_files.append(bismillah_file)
    
    # An-Naas ayahs: 6231 to 6236
    for i, ayah_num in enumerate(range(6231, 6237), 1):
        url = f"https://cdn.islamic.network/quran/audio/128/ar.alafasy/{ayah_num}.mp3"
        dest = os.path.join(job_dir, f"seg_{i:02d}_ayah{i}.mp3")
        if not os.path.exists(dest):
            urllib.request.urlretrieve(url, dest)
        audio_files.append(dest)
        
    # Measure exact durations
    ffprobe_exe = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffprobe.exe"
    durations = []
    for f in audio_files:
        p = subprocess.run([
            ffprobe_exe, "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", f
        ], capture_output=True, text=True)
        dur = float(p.stdout.strip())
        durations.append(dur)
        print(f"Segment {os.path.basename(f)} duration: {dur:.3f}s")
        
    # Create concat list for audio in project root
    concat_audio_txt = "concat_audio_root.txt"
    with open(concat_audio_txt, "w", encoding="utf-8") as out:
        for audio_item in audio_files:
            f_rel = audio_item.replace("\\", "/")
            out.write(f"file '{f_rel}'\n")
            
    ffmpeg_exe = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"
    raw_combined = os.path.join(job_dir, "raw_combined.mp3")
    
    # Combine all segments
    subprocess.run([
        ffmpeg_exe, "-y", "-f", "concat", "-safe", "0",
        "-i", concat_audio_txt, "-c", "copy", raw_combined
    ], check=True)
    
    # Master audio with Tilawah TV / Zikrullah TV Studio Acoustic Chain
    filter_chain = (
        "volume=3.5dB,"
        "equalizer=f=160:width_type=q:width=1.2:g=2.5,"
        "equalizer=f=450:width_type=q:width=1.5:g=-2,"
        "equalizer=f=3200:width_type=q:width=1.8:g=1.5,"
        "equalizer=f=10000:width_type=q:width=1.0:g=2.5,"
        "aecho=0.82:0.65:45|90|160:0.3|0.18|0.1,"
        "alimiter=limit=-1.0dB"
    )
    
    subprocess.run([
        ffmpeg_exe, "-y", "-i", raw_combined,
        "-af", filter_chain,
        "-c:a", "pcm_s16le", "-ar", "24000", "-ac", "2",
        audio_wav
    ], check=True)
    
    print(f"Mastered audio saved with Bismillah: {audio_wav}")
    return durations

if __name__ == "__main__":
    build_full_audio()
