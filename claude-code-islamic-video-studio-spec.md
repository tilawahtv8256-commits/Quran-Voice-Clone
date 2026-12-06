# Claude Code Master Build Specification

**Project name:** Islamic Video Studio  
**Repo folder:** `islamic-video-studio` (new repo) **or** extend this existing `Quran-Voice-Clone` workspace  
**Primary user goal:** Upload own voice once → reusable private voice profile → generate original Zikr / Dua / selected Quran audio in that voice → assemble original videos for YouTube with a rights ledger so copyright **risk is minimized**.  
**Non-goal:** Converting another creator’s Zikrullah / recitation video into a cloned voice to dodge Content ID. That is **not** a copyright-safe shortcut and **must not** be implemented.

---

## Starting prompt (paste this into Claude Code)

```text
Read claude-code-islamic-video-studio-spec.md fully before writing any code.

You are building Islamic Video Studio.

Hard rules:
1. Never implement voice conversion of third-party recitation videos as a copyright workaround.
2. Never auto-publish Quran recitation without a human Tajweed/pronunciation review gate.
3. Never use So-VITS-SVC or any library whose license/terms restrict religious use.
4. Treat F5-TTS pretrained weights as CC-BY-NC unless we later swap to a commercially licensed model. Flag this in README and UI.
5. Build in phases. Complete Phase 0 + Phase 1 first. Do not generate the entire product in one pass.
6. Prefer local/open-source tools. Keep a rights ledger for every asset used in a video.

Start with Phase 0. After Phase 0 passes its acceptance checks, implement Phase 1.
After each phase, write a short PHASE-STATUS.md update with what was built, how to run it, and what is blocked.
```

---

## 0. Product truth (do not drift)

### What the user actually wants

1. Record / upload **their own** voice (even one Surah such as Al-Fatiha is enough to **start** a profile).
2. Create a **permanent reusable voice profile** (Voice ID).
3. Later select that profile and generate:
   - Zikrullah-style **original** videos
   - Dua / Islamic spoken content
   - Optional selected Quran audio
4. YouTube publish path where **copyright claims should be unlikely** because audio, visuals, and music are original or licensed — not because someone else’s video was voice-swapped.

### What is technically true

| Claim | Reality |
| --- | --- |
| One Surah Fatiha sample can seed a voice profile | Yes, as a **reference clip** for zero-shot cloning. Quality will be inconsistent. |
| That profile can generate other Arabic text in a similar voice | Often yes for **voice similarity**. Not guaranteed. |
| That profile copies the user’s Tajweed skill | **No.** Voice cloning ≠ recitation expertise. |
| Converting another channel’s audio to user’s voice avoids Content ID | **No.** Melody/recitation recording, video, nasheed, edit, and composition can still match. |
| Any tool can guarantee zero YouTube claims | **No.** The product reduces risk; it does not certify claim-free status. |

### Hard product rules

- **Allowed input audio:** recordings the user owns (their voice), or assets with documented license/permission stored in the rights ledger.
- **Forbidden workflow:** “download Zikrullah TV / other YouTube recitation → convert voice → re-upload.”
- **Quran publish gate:** generated Quran audio stays `draft` until a qualified reviewer marks `tajweed_approved`.
- **Commercial warning:** F5-TTS official pretrained weights are typically **CC-BY-NC**. Do not tell the user they can monetize YouTube with those weights. UI must show a license badge on the selected engine.

---

## 1. Recommended stack

### App

| Layer | Choice | Why |
| --- | --- | --- |
| Monorepo | pnpm + TypeScript (match existing Quran-Voice-Clone if extending) | Already in this workspace |
| API | Node/Express (existing) **or** FastAPI worker for Python ML | JS for product API; Python for inference |
| UI | React + Vite + existing shadcn components | Reuse `artifacts/quran-voice` |
| Jobs | SQLite or JSON-file job queue for MVP; later Redis | Local-first |
| Media | FFmpeg | Extract, loudnorm, concat, mux |
| Storage | `data/profiles`, `data/jobs`, `data/assets`, `data/exports` | Local disk MVP |

### Voice engines (priority order)

1. **F5-TTS Arabic (experimental, first to test)**  
   - Repo: https://github.com/SWivid/F5-TTS  
   - Use as **zero-shot TTS** with a reference WAV + reference transcript.  
   - Arabic-finetuned checkpoint if available; otherwise document fallback.  
   - License: pretrained weights **CC-BY-NC** — not assumed safe for monetized YouTube.

2. **XTTS v2** (second engine, optional adapter)  
   - Arabic listed; Coqui Public Model License has commercial restrictions. Gate behind license acknowledgement.

3. **GPT-SoVITS** (optional later)  
   - Few-shot training if user can provide 5–20+ minutes. Validate Arabic independently before exposing in UI.

### Explicitly do not use

- **So-VITS-SVC** — original project restricts religious-activity use.
- Any “voice convert this YouTube recitation” pipeline marketed as copyright protection.
- Singing-RVC as the **primary** Quran/Zikr engine. RVC may be researched later only for **user-owned** vocals, never as a Content ID bypass.

### Text sources (authorized)

- Quran Arabic: Quran Foundation / Tanzil / similar **documented** text API or local JSON with edition name stored in ledger (`quran_edition`).
- Zikr / Dua: user-typed text or a curated **in-repo** library of short adhkar the user confirms they have the right to use. No scraping other channels’ scripts from videos.

### Visuals / music

- User-uploaded original footage, or clearly licensed stock (Pexels/Pixabay/etc.) with URL + license saved.
- Background audio: silence, original recording, or licensed/CC tracks with attribution fields.
- Default templates: slow nature / Kaaba-free generic Islamic geometry **generated or user-owned** — do not bundle copyrighted channel footage.

---

## 2. Target architecture

```text
islamic-video-studio/
  CLAUDE.md                          # pointer to this spec + starting rules
  README.md
  PHASE-STATUS.md
  apps/
    web/                             # React dashboard
    api/                             # Node or FastAPI gateway
    worker/                          # Python inference worker
  packages/
    shared/                          # TS types, zod schemas
  data/
    profiles/{profileId}/
      meta.json
      reference.wav
      reference.txt
      consent.json
    jobs/{jobId}/
    assets/{assetId}/
    exports/{videoId}/
    ledger.sqlite                    # or ledger.jsonl for MVP
  models/                            # gitignored weights
  scripts/
    check-gpu.py
    download-f5tts-arabic.sh
```

### Voice profile object

```json
{
  "id": "vp_...",
  "name": "My Quran Voice",
  "engine": "f5tts_arabic",
  "status": "draft | validated | approved | rejected",
  "referenceAudioPath": "data/profiles/vp_.../reference.wav",
  "referenceTranscript": "بِسْمِ اللَّهِ ...",
  "language": "ar",
  "sampleSeconds": 42.1,
  "createdAt": "ISO-8601",
  "consent": {
    "isOwnVoice": true,
    "allowCloning": true,
    "signedAt": "ISO-8601"
  },
  "quality": {
    "snrEstimate": null,
    "clipping": false,
    "notes": ""
  },
  "licenseNotes": "F5-TTS weights CC-BY-NC; not for assumed commercial monetization"
}
```

### Generation job

```json
{
  "id": "job_...",
  "type": "tts | video_assemble",
  "profileId": "vp_...",
  "contentType": "zikr | dua | quran",
  "text": "...",
  "quran": { "surah": 1, "ayahStart": 1, "ayahEnd": 7, "edition": "tanzil-uthmani" },
  "status": "queued | running | needs_review | approved | failed",
  "tajweedReview": { "required": true, "state": "pending" },
  "outputAudio": null,
  "outputVideo": null,
  "rightsLedgerId": "led_..."
}
```

### Rights ledger entry (required before export)

Every export must list:

- Voice profile ID + consent timestamp  
- Text source + edition  
- Visual asset IDs + licenses  
- Background audio IDs + licenses  
- Engine name + model license  
- Statement: “No third-party recitation recording was used as conversion source”

If any field is missing, **block YouTube export**.

---

## 3. Voice cloning: what “1 Surah” can and cannot do

User constraint: they may only be able to record **one Surah** (e.g. Al-Fatiha).

### MVP (Phase 1) — zero-shot reference

1. User uploads Al-Fatiha (WAV/MP3), clean, no background nasheed.
2. User pastes or confirms the matching Arabic transcript.
3. Preprocess: resample 24 kHz mono, trim silence, reject if < 3 seconds or mostly noise.
4. Save as voice profile reference. **No full model fine-tune required.**
5. Test generate: same Surah first (identity check), then a **short Zikr** (`سُبْحَانَ اللَّهِ وَبِحَمْدِهِ`), then optionally Surah Al-Ikhlas.
6. User scores: similarity 1–5, pronunciation 1–5. Profile stays `draft` until they accept.

### Later (Phase 4 optional) — fine-tune

Only if user can add 10–30 minutes of varied, clean speech. GPT-SoVITS / F5-TTS finetune is **out of Phase 1**.

### Recitation quality

Even with a perfect voice match, Madd, Ghunna, Ikhfa, Idgham, Makharij, Waqf can be wrong. Quran jobs always require review. Zikr jobs require at least a **user listen-and-approve** checkbox.

---

## 4. Dashboard (Voice Profile Studio + Production)

Reuse the existing Quran Voice UI look (serif header, Arabic font, calm Islamic palette). Add routes:

| Route | Purpose |
| --- | --- |
| `/` | Home: create audio or video |
| `/voices` | List profiles |
| `/voices/new` | Create profile: name, upload, engine, consent |
| `/voices/:id` | Test sentences, status, license badge |
| `/compose` | Pick profile + content type + text or surah range |
| `/jobs` | Queue + player + review actions |
| `/studio` | Attach licensed visuals/music, preview, export |
| `/ledger` | Rights records for each export |

### Create profile form (must-have fields)

- Profile name  
- Upload WAV/MP3 (max e.g. 50 MB)  
- Reference transcript (Arabic)  
- Checkbox: “This is my own voice. I authorize cloning for my private use.”  
- Engine select: `F5-TTS Arabic (experimental, CC-BY-NC)` default  
- Status display: Awaiting validation  

Do **not** include a “convert YouTube URL” field.

---

## 5. Phased build (Claude Code must follow this order)

### Phase 0 — Foundations (do this first)

**Goal:** runnable repo, GPU report, license warnings, empty ledger, no ML yet.

Tasks:

1. Scaffold monorepo (or map folders onto existing `artifacts/quran-voice` + `artifacts/api-server`).
2. `README.md`: setup, GPU vs CPU, CC-BY-NC warning, “no third-party recitation conversion.”
3. `scripts/check-gpu.py` (or Node equivalent): detect NVIDIA / AMD / CPU; write `data/gpu.json`.
4. Create `data/` directories and `.gitignore` for uploads, models, exports.
5. SQLite or JSONL rights ledger module with `append` + `getByExportId`.
6. Health endpoint already exists — keep `/api/healthz`.
7. Env template: `PORT`, `WORKER_URL`, `MODELS_DIR`, `F5TTS_CHECKPOINT`, `ALLOW_QURAN_EXPORT=false`.

Acceptance:

- `pnpm install` / documented Python venv works.
- GPU script runs without crash on CPU-only machines.
- README states monetization/license limits in plain language.

### Phase 1 — Voice Profile Studio (no video yet)

**Goal:** upload own voice → profile ID → generate a short Arabic test clip with F5-TTS **if weights are present**, else a **stub engine** that fails with a clear “model not downloaded” message (do not silently use Google Translate TTS for Quran).

Tasks:

1. API: `POST /api/voices` (multipart), `GET /api/voices`, `GET /api/voices/:id`, `POST /api/voices/:id/validate`.
2. Audio preprocess with FFmpeg.
3. Python worker: F5-TTS infer `(ref_wav, ref_text, gen_text) -> wav`.
4. If CUDA missing, run CPU with a UI warning that it will be slow / maybe impractical.
5. UI: `/voices/new` and test-generate panel.
6. Store consent JSON with profile.
7. Replace or isolate the current Google `translate.googleapis.com` TTS path so it is **not** the Quran production engine.

Acceptance:

- User can create a profile from Al-Fatiha-length audio.
- Test job produces WAV **or** an explicit model-missing error with download instructions.
- History lists profile-based jobs.
- No YouTube URL ingest.

### Phase 2 — Compose original Islamic audio

**Goal:** generate Zikr / Dua / selected Quran from **text**, using saved profile.

Tasks:

1. Curated starter library (plain text, user-editable): short adhkar (tasbih, istighfar, salawat) — not scraped from a channel.
2. Quran text from existing `/api/quran/surahs` + `/api/quran/surahs/{n}` (already in this repo).
3. `POST /api/jobs` with `contentType`, `profileId`, text or surah range.
4. Chunk long text (ayah-by-ayah or sentence-by-sentence), concat with short silence, loudnorm.
5. Review UI: play, thumbs, `approve_for_video` / `reject`.
6. Quran jobs cannot move to `approved` if `ALLOW_QURAN_EXPORT` is false, unless reviewer role sets `tajweed_approved`.

Acceptance:

- Generate a 15–60s Zikr clip from a saved profile.
- Generate Surah Al-Ikhlas only after Fatiha identity test exists.
- Review states persist.

### Phase 3 — Original video assembly

**Goal:** mux approved audio with **user/licensed** visuals. Not a clone of another channel’s edit.

Tasks:

1. Asset library: upload video/image/audio + license URL + notes.
2. Simple template: fullscreen video or Ken Burns on image + optional lower-third Arabic text (assumed CSS/canvas or FFmpeg `drawtext` with an Arabic-capable font bundled legally).
3. FFmpeg: `-shortest` / pad audio, AAC + H.264, 1080p default.
4. Export blocked unless ledger is complete.
5. Output folder `data/exports/{id}/video.mp4` + `ledger.json`.

Acceptance:

- One Zikr video exported from approved audio + a user-uploaded or documented stock clip.
- Export fails closed if license fields empty.

### Phase 4 — Quality, GPU, optional fine-tune

- Better VAD / noise reduction (open-source, e.g. silero-vad or ffmpeg afftdn) on **user** uploads only.
- Optional second engine adapter (XTTS) behind license checkbox.
- Document fine-tune data collection (10–30 min) — do not train in MVP unless GPU + data exist.
- Evaluation sheet: similarity, pronunciation, Tajweed (human).

### Phase 5 — YouTube packaging (not auto-upload unless asked)

- Title/description/tags templates.
- Chapters from ayah timestamps if Quran.
- Export checklist PDF/Markdown from ledger.
- **Do not** implement YouTube upload API until user explicitly asks in a later phase.
- Never claim “Content ID proof.”

---

## 6. Existing Quran-Voice-Clone code (if extending this repo)

Current state (do not blindly keep as production Quran TTS):

- `artifacts/quran-voice`: React UI “Quran Voice Generator”.
- `artifacts/api-server/src/routes/tts.ts`: Surah mode downloads **real reciter audio from islamic.network / alquran.cloud**. Custom text uses **Google Translate TTS**.
- Reciter downloads are **other people’s recordings**. Using them in YouTube videos can still trigger claims. Do not market this as copyright-safe original content.
- Keep reciter-download as an optional **personal listening** feature, clearly labeled, **not** as the YouTube production pipeline.

When extending this repo:

- Add voice-profile routes beside existing TTS.
- Do not delete reciter CDN mode without asking; quarantine it behind a “reference listening only” label.
- OpenAPI: extend `lib/api-spec/openapi.yaml` then regenerate client (`orval`).

---

## 7. API sketch (Phase 1–3)

```text
POST   /api/voices                 multipart: name, engine, audio, transcript, consent
GET    /api/voices
GET    /api/voices/:id
POST   /api/voices/:id/test        { text }
POST   /api/jobs                   { profileId, contentType, text?, surah? }
GET    /api/jobs
GET    /api/jobs/:id
POST   /api/jobs/:id/review        { action: approve|reject, notes }
POST   /api/assets                 multipart + license fields
POST   /api/videos                 { jobId, visualAssetIds, musicAssetId? }
GET    /api/videos/:id
GET    /api/ledger/:exportId
GET    /api/system/gpu
```

Return JSON errors with `code` + `message`. Never swallow FFmpeg/Python stderr — log it.

---

## 8. Worker contract (Python)

```text
POST /infer
{
  "engine": "f5tts_arabic",
  "ref_wav": "...",
  "ref_text": "...",
  "gen_text": "...",
  "out_wav": "..."
}
```

- Timeout: long (10–30 min CPU). Jobs must be async from the Node API.
- Isolate models under `models/` gitignored.
- Pin versions in `worker/requirements.txt`.
- Provide `worker/README.md` with exact F5-TTS Arabic checkpoint download commands and license text.

---

## 9. Security & ethics

- Local-only by default. No uploading user voice to third-party SaaS clones.
- Consent required; reject uploads if `isOwnVoice` is false.
- Do not add “clone this celebrity qari” features.
- Do not scrape YouTube.
- Rate-limit generate endpoints.
- Sanitize FFmpeg paths (no user-controlled shell interpolation).

---

## 10. Test plan (minimum)

Phase 0: GPU script; healthz; empty ledger write/read.  
Phase 1: upload fixture WAV + transcript → profile; test infer stub; consent missing → 400.  
Phase 2: zikr job chunks concat; quran job cannot export without review.  
Phase 3: missing license on visual → export 400; happy path mp4 exists.  
Manual: listen to Fatiha clone vs original (user). Short Zikr pronunciation check.

---

## 11. README sections Claude Code must write

1. What this is / what this is not  
2. License matrix (app MIT vs model NC)  
3. Hardware: NVIDIA recommended; CPU possible but slow  
4. Phase 0–1 setup commands  
5. How to record a good reference (quiet room, no music, 10–30s minimum, 1–5 min better)  
6. Tajweed review policy  
7. Copyright policy: original/licensed assets only  

---

## 12. Out of scope until user asks

- Multi-tenant SaaS  
- Auto YouTube upload  
- Full Quran overnight generation  
- Training on other reciters’ commercial recordings  
- Voice conversion of third-party videos  
- Mobile apps  

---

## 13. Definition of done for the MVP the user can run

User records Surah Al-Fatiha → profile `vp_*` exists → generates a 20-second original Zikr in that voice → reviews it → attaches a licensed/self-shot clip → exports `video.mp4` + `ledger.json`. Quran remaining behind review flag.

That is the product. Build that, phase by phase.
)
