import { Router, type IRouter } from "express";
import { v4 as uuidv4 } from "uuid";
import path from "path";
import fs from "fs/promises";
import { GenerateTtsBody } from "@workspace/api-zod";

const router: IRouter = Router();

const workspaceRoot = process.cwd().endsWith(path.join("artifacts", "api-server"))
  ? path.resolve(process.cwd(), "../..")
  : process.cwd();

const uploadsDir = path.resolve(workspaceRoot, "artifacts/api-server/uploads");
const historyFile = path.resolve(uploadsDir, "history.json");

type HistoryRecord = {
  id: string;
  audioUrl: string;
  text: string | null;
  label: string | null;
  surahNumber: number | null;
  ayahRange: string | null;
  reciter: string | null;
  createdAt: string;
};

async function readHistory(): Promise<HistoryRecord[]> {
  try {
    const data = await fs.readFile(historyFile, "utf-8");
    return JSON.parse(data) as HistoryRecord[];
  } catch {
    return [];
  }
}

async function writeHistory(records: HistoryRecord[]): Promise<void> {
  await fs.writeFile(historyFile, JSON.stringify(records.slice(0, 20), null, 2), "utf-8");
}

// --- Surah mode: real human recitation from alquran.cloud CDN ---

type AlquranAyah = {
  number: number;        // global ayah number (1-6236)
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

async function fetchSurahRecitation(
  surahNumber: number,
  startAyah: number,
  endAyah: number,
  reciter: string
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

  return {
    buffer: Buffer.concat(audioBuffers),
    ayahTexts: ayahs.map((a) => a.text),
  };
}

// --- Custom text mode: Google Translate TTS ---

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

async function generateCustomTts(text: string): Promise<Buffer> {
  const chunks = chunkText(text);
  if (chunks.length === 0) throw new Error("No text provided");
  const buffers = await Promise.all(chunks.map(fetchTtsChunk));
  return Buffer.concat(buffers);
}

// --- Route ---

router.post("/tts/generate", async (req, res): Promise<void> => {
  const parsed = GenerateTtsBody.safeParse(req.body);
  if (!parsed.success) {
    res.status(400).json({ error: "Invalid request" });
    return;
  }

  const { surahNumber, ayahRange, reciter, customText } = parsed.data;

  try {
    await fs.mkdir(uploadsDir, { recursive: true });

    let audioBuffer: Buffer;
    let labelText: string | null = null;
    let ayahTexts: string[] | null = null;
    let label: string | null = null;

    if (surahNumber && ayahRange && reciter) {
      // Surah/reciter mode
      const [startStr, endStr] = ayahRange.split("-");
      const start = parseInt(startStr, 10);
      const end = parseInt(endStr ?? startStr, 10);
      const result = await fetchSurahRecitation(surahNumber, start, end, reciter);
      audioBuffer = result.buffer;
      ayahTexts = result.ayahTexts;
      labelText = result.ayahTexts.join(" ").slice(0, 300);
      label = `Surah ${surahNumber}, Ayah ${ayahRange}`;
    } else if (customText) {
      // Custom text mode — TTS fallback
      audioBuffer = await generateCustomTts(customText);
      labelText = customText.slice(0, 300);
      label = "Custom Text";
    } else {
      res.status(400).json({ error: "Provide either (surahNumber + ayahRange + reciter) or customText" });
      return;
    }

    const id = uuidv4();
    const filename = `${id}.mp3`;
    const filePath = path.resolve(uploadsDir, filename);
    await fs.writeFile(filePath, audioBuffer);

    const audioUrl = `/api/audio/${filename}`;
    const createdAt = new Date().toISOString();

    const record: HistoryRecord = {
      id,
      audioUrl,
      text: labelText,
      label,
      surahNumber: surahNumber ?? null,
      ayahRange: ayahRange ?? null,
      reciter: reciter ?? null,
      createdAt,
    };

    const history = await readHistory();
    history.unshift(record);
    await writeHistory(history);

    res.json({ id, audioUrl, text: labelText ?? undefined, reciter: reciter ?? undefined, createdAt });
  } catch (err) {
    req.log.error({ err }, "Audio generation failed");
    const message = err instanceof Error ? err.message : "Unknown error";
    res.status(500).json({ error: message });
  }
});

router.get("/tts/history", async (_req, res): Promise<void> => {
  const history = await readHistory();
  res.json(history);
});

export default router;
