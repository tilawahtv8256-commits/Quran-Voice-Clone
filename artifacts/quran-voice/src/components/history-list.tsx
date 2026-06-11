import { useState, useEffect } from "react";
import { AudioPlayer } from "./audio-player";
import { loadHistory, type HistoryRecord } from "@/lib/hf-tts";

export function HistoryList({ refreshKey }: { refreshKey?: number }) {
  const [history, setHistory] = useState<HistoryRecord[]>([]);

  useEffect(() => {
    setHistory(loadHistory());
  }, [refreshKey]);

  if (history.length === 0) {
    return (
      <div className="text-center py-12 px-4 border border-dashed rounded-xl bg-muted/20">
        <p className="text-muted-foreground">No recent generations — generate your first audio above</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <h3 className="text-lg font-medium text-foreground">Recent Generations</h3>
      <div className="space-y-4">
        {history.map((record) => (
          <div key={record.id} className="flex flex-col gap-2">
            <AudioPlayer
              src={record.blobUrl}
              title={record.title}
              subtitle={new Date(record.createdAt).toLocaleDateString()}
            />
            <div
              className="px-4 py-3 bg-muted/30 rounded-lg text-right font-arabic text-lg leading-loose"
              dir="rtl"
            >
              {record.text}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
