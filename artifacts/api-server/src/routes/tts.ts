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
  const latest = records.slice(0, 20);
  await fs.writeFile(historyFile, JSON.stringify(latest, null, 2), "utf-8");
}

function stripHtml(html: string): string {
  return html.replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim().slice(0, 200);
}

async function callHuggingFace(text: string, hfToken?: string | null): Promise<Buffer> {
  if (!hfToken) {
    throw new Error(
      "A Hugging Face token is required. Get your free token at huggingface.co/settings/tokens (Read access is enough)."
    );
  }

  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    "Accept": "audio/wav,audio/flac,audio/*",
    "Authorization": `Bearer ${hfToken}`,
  };

  let attempt = 0;
  const maxAttempts = 3;

  while (attempt < maxAttempts) {
    const response = await fetch(
      "https://router.huggingface.co/hf-inference/models/facebook/mms-tts-ara",
      {
        method: "POST",
        headers,
        body: JSON.stringify({ inputs: text }),
      }
    );

    if (response.status === 503) {
      const body = await response.json() as { estimated_time?: number };
      const waitMs = ((body.estimated_time ?? 20) + 5) * 1000;
      await new Promise((r) => setTimeout(r, Math.min(waitMs, 30000)));
      attempt++;
      continue;
    }

    if (response.status === 401) {
      throw new Error(
        "Invalid Hugging Face token. Please check your token at huggingface.co/settings/tokens."
      );
    }

    if (response.status === 403) {
      throw new Error(
        'Token is missing "Inference Providers" permission. Create a new Fine-grained token at huggingface.co/settings/tokens and enable "Make calls to serverless Inference Providers".'
      );
    }

    if (!response.ok) {
      const errText = await response.text();
      const clean = errText.trim().startsWith("<")
        ? `Hugging Face API error ${response.status}`
        : `Hugging Face API error ${response.status}: ${stripHtml(errText)}`;
      throw new Error(clean);
    }

    const arrayBuffer = await response.arrayBuffer();
    return Buffer.from(arrayBuffer);
  }

  throw new Error("Hugging Face model is still loading. Please try again in a moment.");
}

router.post("/tts/generate", async (req, res): Promise<void> => {
  const parsed = GenerateTtsBody.safeParse(req.body);
  if (!parsed.success) {
    res.status(400).json({ error: parsed.error.message });
    return;
  }

  const { text, hfToken, surahNumber, ayahRange } = parsed.data;

  try {
    await fs.mkdir(uploadsDir, { recursive: true });

    const audioBuffer = await callHuggingFace(text, hfToken);

    const id = uuidv4();
    const filename = `${id}.wav`;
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

    res.json({
      id,
      audioUrl,
      text: record.text,
      createdAt,
    });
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
