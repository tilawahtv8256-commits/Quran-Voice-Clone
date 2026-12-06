import os
import sys
import json
import math
import urllib.request
import subprocess
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROBE_DIR = os.path.join(ROOT_DIR, "data", "quranicaudio_probe")
AUDIO_DIR = os.path.join(PROBE_DIR, "audio")
FRAMES_DIR = os.path.join(PROBE_DIR, "frames")
os.makedirs(AUDIO_DIR, exist_ok=True)
os.makedirs(FRAMES_DIR, exist_ok=True)

FFMPEG_EXE = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"
if not os.path.exists(FFMPEG_EXE):
    FFMPEG_EXE = "ffmpeg"

SEG_DUR = 20.0
BATCH_SIZE = 45

sys.path.insert(0, os.path.join(ROOT_DIR, "scripts"))
from youtube_uploader import get_authenticated_service, upload_video_file


def fetch_all_qaris():
    req = urllib.request.Request("https://quranicaudio.com/api/qaris", headers={"User-Agent": "Mozilla/5.0"})
    raw = urllib.request.urlopen(req, timeout=20).read().decode("utf-8")
    return json.loads(raw)


def download_qari_sample(q):
    qid = q["id"]
    rel = (q.get("relative_path") or "").strip("/")
    name = q.get("name") or f"Qari_{qid}"
    out_wav = os.path.join(AUDIO_DIR, f"q_{qid:03d}.wav")
    if os.path.exists(out_wav) and os.path.getsize(out_wav) > 10000:
        return {"id": qid, "name": name, "rel": rel, "wav": out_wav}

    raw_mp3 = os.path.join(AUDIO_DIR, f"q_{qid:03d}.mp3")
    for surah_file in ("001.mp3", "112.mp3"):
        url = f"https://download.quranicaudio.com/quran/{rel}/{surah_file}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as r:
                data = r.read(1200000)
            if len(data) > 5000:
                with open(raw_mp3, "wb") as f:
                    f.write(data)
                res = subprocess.run([
                    FFMPEG_EXE, "-y", "-i", raw_mp3,
                    "-af", f"aresample=44100,apad,atrim=0:{SEG_DUR}",
                    "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le", out_wav
                ], capture_output=True)
                try:
                    os.remove(raw_mp3)
                except Exception:
                    pass
                if res.returncode == 0 and os.path.exists(out_wav) and os.path.getsize(out_wav) > 10000:
                    return {"id": qid, "name": name, "rel": rel, "wav": out_wav}
        except Exception:
            continue
    return None


def make_label_frame(idx_in_batch, q, start_sec, end_sec, batch_num):
    img_path = os.path.join(FRAMES_DIR, f"b{batch_num}_q{q['id']:03d}.png")
    im = Image.new("RGB", (640, 360), (10, 12, 16))
    draw = ImageDraw.Draw(im)
    try:
        font_lg = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 26)
        font_sm = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 20)
    except Exception:
        font_lg = ImageFont.load_default()
        font_sm = ImageFont.load_default()

    sm, ss = int(start_sec // 60), int(start_sec % 60)
    em, es = int(end_sec // 60), int(end_sec % 60)
    draw.text((36, 90), f"Batch {batch_num} | #{idx_in_batch:02d} | ID: {q['id']}", fill=(250, 204, 21), font=font_sm)
    draw.text((36, 135), q["name"][:36], fill=(255, 255, 255), font=font_lg)
    draw.text((36, 185), f"Path: {q['rel']}", fill=(160, 175, 195), font=font_sm)
    draw.text((36, 235), f"Window: {sm:02d}:{ss:02d} - {em:02d}:{es:02d}", fill=(110, 231, 183), font=font_lg)
    im.save(img_path, "PNG")
    return img_path


def main():
    print("1. Fetching complete Qari catalog from quranicaudio.com...")
    qaris = fetch_all_qaris()
    print(f"   Found {len(qaris)} Qaris! Downloading 20s samples in parallel...")

    valid_samples = []
    with ThreadPoolExecutor(max_workers=24) as ex:
        for res in ex.map(download_qari_sample, qaris):
            if res:
                valid_samples.append(res)

    valid_samples.sort(key=lambda x: x["id"])
    print(f"   Downloaded {len(valid_samples)}/{len(qaris)} valid Qari samples.")

    batches = [valid_samples[i:i + BATCH_SIZE] for i in range(0, len(valid_samples), BATCH_SIZE)]
    print(f"2. Building {len(batches)} Multi-Qari Probe Videos ({BATCH_SIZE} Qaris/video, {SEG_DUR}s each)...")

    service, err = get_authenticated_service()
    if err or not service:
        print("YouTube Auth notice (videos will still be saved locally):", err)
        service = None

    manifest = []
    for b_idx, batch in enumerate(batches, 1):
        vid_list_txt = os.path.join(PROBE_DIR, f"vid_b{b_idx}.txt")
        aud_list_txt = os.path.join(PROBE_DIR, f"aud_b{b_idx}.txt")
        out_mp4 = os.path.join(PROBE_DIR, f"quranicaudio_probe_batch_{b_idx}.mp4")

        t_cursor = 0.0
        ts_lines = []
        batch_records = []
        with open(vid_list_txt, "w", encoding="utf-8") as vf, open(aud_list_txt, "w", encoding="utf-8") as af:
            for i, q in enumerate(batch, 1):
                start_s = t_cursor
                end_s = t_cursor + SEG_DUR
                t_cursor = end_s
                frame_p = make_label_frame(i, q, start_s, end_s, b_idx)
                vf.write(f"file '{frame_p.replace(chr(92), '/')}'\nduration {SEG_DUR}\n")
                af.write(f"file '{q['wav'].replace(chr(92), '/')}'\n")
                sm, ss = int(start_s // 60), int(start_s % 60)
                em, es = int(end_s // 60), int(end_s % 60)
                ts_lines.append(f"{sm:02d}:{ss:02d} - {em:02d}:{es:02d} | ID={q['id']} | {q['name']} ({q['rel']})")
                batch_records.append({"window": f"{sm:02d}:{ss:02d}-{em:02d}:{es:02d}", "id": q["id"], "name": q["name"], "rel": q["rel"]})
            vf.write(f"file '{frame_p.replace(chr(92), '/')}'\n")

        cmd = [
            FFMPEG_EXE, "-y",
            "-f", "concat", "-safe", "0", "-i", vid_list_txt,
            "-f", "concat", "-safe", "0", "-i", aud_list_txt,
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28", "-r", "2", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
            "-shortest", out_mp4
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not os.path.exists(out_mp4):
            print(f"❌ Batch {b_idx} encode failed:", res.stderr[-300:])
            continue
        print(f"✅ Built {out_mp4} ({os.path.getsize(out_mp4)/(1024*1024):.2f} MB, {len(batch)} Qaris)")

        vid_id = None
        if service:
            desc = f"QuranicAudio.com Content ID Scanner - Batch {b_idx}/{len(batches)} ({len(batch)} Qaris)\n\n" + "\n".join(ts_lines)
            try:
                vid_id = upload_video_file(
                    service=service,
                    video_path=out_mp4,
                    title=f"QuranicAudio Content ID Scanner Batch {b_idx}/{len(batches)} ({len(batch)} Qaris)",
                    description=desc[:4900],
                    tags=["quranicaudio", "content id test"],
                    category_id="22",
                    privacy="unlisted",
                )
            except Exception as ue:
                print(f"Upload notice Batch {b_idx}:", ue)

        manifest.append({
            "batch": b_idx,
            "qariCount": len(batch),
            "mp4": out_mp4,
            "videoId": vid_id,
            "watchUrl": f"https://youtu.be/{vid_id}" if vid_id else None,
            "studioUrl": f"https://studio.youtube.com/video/{vid_id}/edit" if vid_id else None,
            "qaris": batch_records,
        })

    manifest_path = os.path.join(PROBE_DIR, "probe_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as mf:
        json.dump(manifest, mf, indent=2, ensure_ascii=False)
    print("\n=== PROBE SCANNER SUMMARY ===")
    for m in manifest:
        print(f"Batch {m['batch']} ({m['qariCount']} Qaris): {m['mp4']} | Watch: {m['watchUrl']} | Studio: {m['studioUrl']}")
    print("Manifest saved:", manifest_path)


if __name__ == "__main__":
    main()
