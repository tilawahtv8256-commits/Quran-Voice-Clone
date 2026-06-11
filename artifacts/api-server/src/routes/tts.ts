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
  text: string;
  surahNumber: number | null;
  ayahRange: string | null;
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

async function fetchChunkAudio(text: string): Promise<Buffer> {
  const url =
    "https://translate.googleapis.com/translate_tts?" +
    new URLSearchParams({
      ie: "UTF-8",
      client: "gtx",
      tl: "ar",
      q: text,
      ttsspeed: "0.85",
    }).toString();

  const res = await fetch(url, {
    headers: {
      "User-Agent": "Mozilla/5.0",
      "Referer": "https://translate.google.com",
    },
  });

  if (!res.ok) {
    throw new Error(`TTS request failed: ${res.status}`);
  }

  return Buffer.from(await res.arrayBuffer());
}

async function generateAudio(text: string): Promise<Buffer> {
  const chunks = chunkText(text);
  if (chunks.length === 0) throw new Error("No text provided");

  const buffers = await Promise.all(chunks.map(fetchChunkAudio));
  return Buffer.concat(buffers);
}

router.post("/tts/generate", async (req, res): Promise<void> => {
  const parsed = GenerateTtsBody.safeParse(req.body);
  if (!parsed.success) {
    res.status(400).json({ error: "Invalid request" });
    return;
  }

  const { text, surahNumber, ayahRange } = parsed.data;

  try {
    await fs.mkdir(uploadsDir, { recursive: true });

    const audioBuffer = await generateAudio(text);

    const id = uuidv4();
    const filename = `${id}.mp3`;
    const filePath = path.resolve(uploadsDir, filename);
    await fs.writeFile(filePath, audioBuffer);

    const audioUrl = `/api/audio/${filename}`;
    const createdAt = new Date().toISOString();

    const record: HistoryRecord = {
      id,
      audioUrl,
      text: text.length > 200 ? text.slice(0, 200) + "…" : text,
      surahNumber: surahNumber ?? null,
      ayahRange: ayahRange ?? null,
      createdAt,
    };

    const history = await readHistory();
    history.unshift(record);
    await writeHistory(history);

    res.json({ id, audioUrl, text: record.text, createdAt });
  } catch (err) {
    req.log.error({ err }, "TTS generation failed");
    const message = err instanceof Error ? err.message : "Unknown error";
    res.status(500).json({ error: message });
  }
});

router.get("/tts/history", async (_req, res): Promise<void> => {
  const history = await readHistory();
  res.json(history);
});

export default router;
