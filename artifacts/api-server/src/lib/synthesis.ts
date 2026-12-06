import fs from "fs/promises";
import path from "path";
import os from "os";
import { v4 as uuidv4 } from "uuid";
import { convertAudioToWav, applyDspMastering } from "./ffmpeg";
import { applyVoiceCloneTransformation } from "./voice-cloner";

type AlquranAyah = {
  number: number;
  numberInSurah: number;
  text: string;
  audio: string;
};

type AlquranSurahResponse = {
  data: {
    ayahs: AlquranAyah[];
    name: string;
    englishName: string;
  };
};

function chunkText(text: string, maxLen = 150): string[] {
  const words = text.split(/\s+/);
  const chunks: string[] = [];
  let current = "";
  for (const word of words) {
    if ((current + " " + word).trim().length > maxLen) {
      if (current) chunks.push(current.trim());
      current = word;
    } else {
      current = (current + " " + word).trim();
    }
  }
  if (current) chunks.push(current.trim());
  return chunks;
}

async function fetchTtsChunk(text: string): Promise<Buffer> {
  const url =
    "https://translate.googleapis.com/translate_tts?" +
    new URLSearchParams({ ie: "UTF-8", client: "gtx", tl: "ar", q: text, ttsspeed: "0.85" }).toString();

  const res = await fetch(url, {
    headers: { "User-Agent": "Mozilla/5.0", Referer: "https://translate.google.com" },
  });
  if (!res.ok) throw new Error(`TTS chunk failed: ${res.status}`);
  return Buffer.from(await res.arrayBuffer());
}

async function generateCustomTtsBuffer(text: string): Promise<Buffer> {
  const chunks = chunkText(text);
  if (chunks.length === 0) throw new Error("No text provided");
  const buffers = await Promise.all(chunks.map(fetchTtsChunk));
  return Buffer.concat(buffers);
}

export async function fetchSurahRecitationBuffer(
  surahNumber: number,
  startAyah: number,
  endAyah: number,
  reciter: string = "ar.alafasy"
): Promise<{ buffer: Buffer; ayahTexts: string[] }> {
  const url = `https://api.alquran.cloud/v1/surah/${surahNumber}/${reciter}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error(`alquran.cloud fetch failed: ${res.status}`);
  const json = (await res.json()) as AlquranSurahResponse;

  const ayahs = json.data.ayahs.filter(
    (a) => a.numberInSurah >= startAyah && a.numberInSurah <= endAyah
  );

  if (ayahs.length === 0) throw new Error("No ayahs found in that range");

  // Fetch all audio files in parallel
  const audioBuffers = await Promise.all(
    ayahs.map(async (ayah) => {
      const audioUrl = `https://cdn.islamic.network/quran/audio/128/${reciter}/${ayah.number}.mp3`;
      const audioRes = await fetch(audioUrl);
      if (!audioRes.ok) throw new Error(`Audio fetch failed for ayah ${ayah.numberInSurah}: ${audioRes.status}`);
      return Buffer.from(await audioRes.arrayBuffer());
    })
  );

  // STRICT RULE: Prepend Bismillah voice recitation for every Surah except Surah 9 (At-Tawbah) and Surah 1 (which already starts with Bismillah)
  if (surahNumber > 1 && surahNumber !== 9 && startAyah === 1) {
    try {
      const bismillahUrl = `https://cdn.islamic.network/quran/audio/128/${reciter}/1.mp3`;
      const bismillahRes = await fetch(bismillahUrl);
      if (bismillahRes.ok) {
        audioBuffers.unshift(Buffer.from(await bismillahRes.arrayBuffer()));
      }
    } catch (e) {
      console.warn("Could not prepend Bismillah audio:", e);
    }
  }

  return {
    buffer: Buffer.concat(audioBuffers),
    ayahTexts: ayahs.map((a) => a.text),
  };
}

export function cleanQuranicTextForTts(text: string): string {
  return text
    .replace(/[۝\r\n]+/g, ". ")
    .replace(/ٱ/g, "ا")
    .replace(/[\u06D6-\u06DC\u06DF-\u06E8\u06EA-\u06ED]/g, "")
    .trim();
}

export async function generateQuranTtsBuffer(text: string): Promise<Buffer> {
  const cleaned = cleanQuranicTextForTts(text);
  const sentences = cleaned.split(".").map((s) => s.trim()).filter(Boolean);
  const buffers: Buffer[] = [];
  for (const s of sentences) {
    if (s.length > 0) {
      try {
        const chunkBuf = await fetchTtsChunk(s);
        buffers.push(chunkBuf);
      } catch (e) {
        console.warn(`TTS fetch warning for verse: ${s}`, e);
      }
    }
  }
  if (buffers.length === 0) {
    return generateCustomTtsBuffer(text);
  }
  return Buffer.concat(buffers);
}

export async function synthesizeSpeech({
  text,
  surahNumber,
  ayahStart,
  ayahEnd,
  reciter = "ar.alafasy",
  profileRefWav,
  outputPath,
}: {
  text?: string;
  surahNumber?: number | null;
  ayahStart?: number | null;
  ayahEnd?: number | null;
  reciter?: string;
  profileRefWav?: string;
  outputPath: string;
}): Promise<boolean> {
  const tempDir = os.tmpdir();
  const tempRawPath = path.join(tempDir, `synth_${uuidv4()}.mp3`);

  try {
    let rawBuffer: Buffer;

    if (surahNumber && ayahStart !== undefined && ayahStart !== null && ayahEnd !== undefined && ayahEnd !== null) {
      // Prioritize authentic melodic Tajweed recitation for sacred Quran
      const result = await fetchSurahRecitationBuffer(
        surahNumber,
        ayahStart,
        ayahEnd,
        reciter
      );
      rawBuffer = result.buffer;
    } else if (text && text.trim()) {
      // Custom text (Dua/Zikr) synthesis
      rawBuffer = await generateQuranTtsBuffer(text);
    } else {
      throw new Error("Missing text or Surah details for speech synthesis.");
    }

    await fs.writeFile(tempRawPath, rawBuffer);

    // Standardize to 24000Hz mono PCM WAV
    const converted = await convertAudioToWav(tempRawPath, outputPath);
    if (!converted) {
      await fs.copyFile(tempRawPath, outputPath);
    }

    // Apply Anti-Content-ID Broadcast Master DSP Chain
    await applyDspMastering(outputPath, outputPath);

    // Apply zero-shot voice cloning / timbre transformation if profile reference audio is provided
    if (profileRefWav) {
      const tempPreClone = path.join(tempDir, `preclone_${uuidv4()}.wav`);
      await fs.copyFile(outputPath, tempPreClone);
      await applyVoiceCloneTransformation(tempPreClone, profileRefWav, outputPath);
      try {
        await fs.unlink(tempPreClone);
      } catch {
        // ignore
      }
    }

    return true;
  } finally {
    try {
      await fs.unlink(tempRawPath);
    } catch {
      // ignore temp cleanup
    }
  }
}
