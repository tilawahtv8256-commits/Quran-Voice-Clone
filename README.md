# Islamic Video Studio & Quran Voice Platform

An ethical, locally-run Islamic production studio designed to help creators produce original Islamic YouTube & social media videos using their own authorized voice profiles, verified Arabic texts (Tanzil Uthmani), rights-cleared visuals, and mandatory religious quality review.

---

## Key Principles & Guardrails

1. **Zero Third-Party Swapping:** The platform explicitly forbids downloading third-party recitation videos and re-voicing them to evade Content ID or copyright strikes. A changed voice does not grant rights to source recordings, video footage, or translations.
2. **Mandatory Voice Consent:** Voice profiles require explicit confirmation: *"This is my own voice. I authorize cloning for private production use."*
3. **Mandatory Quran Tajweed Review:** Quran recitation cannot be published or rendered without qualified human verification of Harakat, Makharij, Madd, Ghunna, and Waqf.
4. **Rights Ledger:** Every audio and video asset has an auditable entry in `data/ledger.jsonl` tracking ownership, license, engine, and review sign-off.
5. **Model Licensing Disclosures:** Pretrained weights under CC-BY-NC (such as F5-TTS) are flagged with commercial warnings.

---

## Getting Started

### Prerequisites
- Node.js 20+ & pnpm
- Python 3.10+
- FFmpeg (automatically detected in PATH or configured in `.env`)

### Installation & Run

1. **Install dependencies:**
   ```bash
   pnpm install
   ```

2. **Run Hardware Diagnostics (detects CUDA GPU vs. CPU):**
   ```bash
   python scripts/check-gpu.py
   ```

3. **Start API Server (Port 5000):**
   ```bash
   pnpm --filter @workspace/api-server run build
   pnpm --filter @workspace/api-server run start
   ```

4. **Start Web Frontend Dashboard (Port 3000):**
   ```bash
   pnpm --filter @workspace/quran-voice run dev
   ```

5. **Run Integration Tests:**
   ```bash
   npx tsx scripts/test-api.ts
   ```

---

## Studio Workflows

- **🎙️ Voice Profiles:** Create a reusable private voice profile using a clean recording of Surah Al-Fatiha or short speech. Test zero-shot synthesis on sample phrases.
- **✍️ Studio & Compose:** Pick your profile, choose between Zikr, Dua, or Quran recitation, select verified Uthmani text or curated presets, and customize 1080p video templates.
- **📋 Jobs & Religious Review:** Quran recitation jobs enter a mandatory religious review gate where a qualified reviewer checks pronunciation and Tajweed before video export.
- **📜 Rights Ledger:** Audit rights compliance, licensing assertions, and review timestamps.
- **🎧 Reference Reciters:** Personal study listening feature downloading world-renowned reciter audio from public CDNs.
