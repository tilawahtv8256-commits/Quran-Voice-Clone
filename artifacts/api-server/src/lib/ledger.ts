import fs from "fs/promises";
import path from "path";
import { v4 as uuidv4 } from "uuid";

const workspaceRoot = process.cwd().endsWith(path.join("artifacts", "api-server"))
  ? path.resolve(process.cwd(), "../..")
  : process.cwd();

const dataDir = path.resolve(workspaceRoot, "data");
const ledgerFile = path.resolve(dataDir, "ledger.jsonl");

export type LedgerRecord = {
  id: string;
  timestamp: string;
  jobId: string | null;
  exportType: string;
  voiceProfileId: string;
  voiceProfileName: string | null;
  textSource: string;
  rightsBasis: "OWNED" | "LICENSED" | "PERMISSION_GRANTED";
  visualLicense: string | null;
  audioLicense: string | null;
  engineName: string;
  engineLicense: string;
  tajweedApproved: boolean;
  reviewerName: string | null;
  complianceAssertion: string;
};

export async function appendLedgerEntry(entry: Omit<LedgerRecord, "id" | "timestamp">): Promise<LedgerRecord> {
  await fs.mkdir(dataDir, { recursive: true });
  const record: LedgerRecord = {
    ...entry,
    id: `led_${uuidv4().replace(/-/g, "").slice(0, 12)}`,
    timestamp: new Date().toISOString(),
  };

  const line = JSON.stringify(record) + "\n";
  await fs.appendFile(ledgerFile, line, "utf-8");
  return record;
}

export async function getLedgerEntries(): Promise<LedgerRecord[]> {
  try {
    const content = await fs.readFile(ledgerFile, "utf-8");
    const lines = content.trim().split("\n").filter(Boolean);
    const records = lines.map((line) => JSON.parse(line) as LedgerRecord);
    return records.reverse();
  } catch {
    return [];
  }
}
