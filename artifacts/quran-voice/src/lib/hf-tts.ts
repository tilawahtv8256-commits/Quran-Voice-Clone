export interface TtsGenerateOptions {
  text: string;
  hfToken: string;
}

export interface GeneratedAudio {
  blobUrl: string;
  blob: Blob;
}

export async function generateArabicTts(options: TtsGenerateOptions): Promise<GeneratedAudio> {
  const { text, hfToken } = options;

  const response = await fetch(
    "https://api-inference.huggingface.co/models/facebook/mms-tts-ara",
    {
      method: "POST",
      headers: {
        "Authorization": `Bearer ${hfToken}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ inputs: text }),
    }
  );

  if (response.status === 401) {
    throw new Error("Invalid token. Please check your Hugging Face token.");
  }

  if (response.status === 403) {
    throw new Error(
      'Token does not have access. Make sure you use a token with at least "Read" access at huggingface.co/settings/tokens.'
    );
  }

  if (response.status === 503) {
    const body = await response.json() as { estimated_time?: number };
    const secs = Math.ceil(body.estimated_time ?? 20);
    throw new Error(`Model is loading — please try again in ${secs} seconds.`);
  }

  if (!response.ok) {
    let msg = `API error ${response.status}`;
    try {
      const body = await response.json() as { error?: string };
      if (body.error) msg += `: ${body.error}`;
    } catch { /* ignore */ }
    throw new Error(msg);
  }

  const blob = await response.blob();
  const blobUrl = URL.createObjectURL(blob);
  return { blob, blobUrl };
}

export function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}

export interface HistoryRecord {
  id: string;
  blobUrl: string;
  text: string;
  surahNumber?: number;
  ayahRange?: string;
  createdAt: string;
  title: string;
}

const HISTORY_KEY = "quran-voice-history";

export function loadHistory(): HistoryRecord[] {
  try {
    return JSON.parse(localStorage.getItem(HISTORY_KEY) ?? "[]") as HistoryRecord[];
  } catch {
    return [];
  }
}

export function saveHistory(records: HistoryRecord[]): void {
  localStorage.setItem(HISTORY_KEY, JSON.stringify(records.slice(0, 20)));
}

export function addToHistory(record: HistoryRecord): HistoryRecord[] {
  const history = loadHistory();
  history.unshift(record);
  saveHistory(history);
  return history;
}
