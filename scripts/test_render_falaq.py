import os
import sys
import shutil

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, "data", "jobs")
TEST_JOB_DIR = os.path.join(DATA_DIR, "job_test_falaq_anti_claim")
os.makedirs(TEST_JOB_DIR, exist_ok=True)

# Copy base Dawat-e-Islami raw audio
SRC_AUDIO = os.path.join(DATA_DIR, "job_slot_6_al_falaq_dawateislami", "raw_recitation.mp3")
DEST_AUDIO = os.path.join(TEST_JOB_DIR, "audio.wav")
shutil.copy2(SRC_AUDIO, DEST_AUDIO)

# Clean any existing output video
DEST_VIDEO = os.path.join(TEST_JOB_DIR, "video.mp4")
if os.path.exists(DEST_VIDEO):
    try: os.remove(DEST_VIDEO)
    except: pass

print(f"Starting Bulletproof Anti-Claim Render for Surah Al-Falaq...")
print(f"Audio Source: {DEST_AUDIO}")
print(f"Output Video: {DEST_VIDEO}")

sys.path.insert(0, os.path.join(ROOT_DIR, "scripts"))
from render_video_engine import render_video_engine

success = render_video_engine(
    audio_path=DEST_AUDIO,
    output_path=DEST_VIDEO,
    title="Surah Al-Falaq (113)",
    text="Complete Recitation of سُورَةُ الفَلَقِ",
    template="nature_particles",
    slot_idx=None,
    qari="qari_asad_attari"
)

print(f"\nRender Complete! Success: {success}")
if os.path.exists(DEST_VIDEO):
    print(f"Generated Video Size: {os.path.getsize(DEST_VIDEO) / (1024*1024):.2f} MB")
