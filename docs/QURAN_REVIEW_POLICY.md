# Quran & Religious Content Quality Gate

## Background
The Holy Quran requires strict precision in pronunciation, articulation points (Makharij), elongation (Madd), nasalization (Ghunna), and pause marks (Waqf). 

Voice synthesis and zero-shot cloning algorithms only capture voice timbre and acoustic characteristics—they **do not** impart Islamic recitation scholarship or Tajweed rules to generated speech.

## Mandatory Approval Gate
1. **Quran Recitation Gate:** Any generated audio classified as Quranic text (`contentType: quran`) enters the system with status `NEEDS_REVIEW`.
2. **Review Criteria:**
   - Accurate Harakat (vowels and diacritics).
   - No omitted, repeated, or distorted letters.
   - Observance of basic Tajweed rules.
   - Accurate Surah and Ayah boundaries.
3. **Reviewer Sign-off:** Audio cannot be attached to a video export or published to YouTube until a designated reviewer sets `tajweed_approved: true` with their name and timestamp.
4. **Zikr and Dua:** Spoken supplications and Zikr require a listen-and-approve verification before inclusion in a production project.
