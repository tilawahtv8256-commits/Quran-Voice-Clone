import { useGetTtsHistory } from "@workspace/api-client-react";
import { AudioPlayer } from "./audio-player";
import { Skeleton } from "@/components/ui/skeleton";

const RECITER_NAMES: Record<string, string> = {
  "ar.alafasy": "Mishary Alafasy",
  "ar.abdulbasitmurattal": "Abdul Basit",
  "ar.abdurrahmaansudais": "As-Sudais",
  "ar.husary": "Al-Husary",
  "ar.shaatree": "Ash-Shaatree",
  "ar.minshawi": "El-Minshawi",
};

export function HistoryList() {
  const { data: history, isLoading } = useGetTtsHistory();

  if (isLoading) {
    return (
      <div className="space-y-4">
        <h3 className="text-lg font-medium">Recent Generations</h3>
        {[1, 2, 3].map((i) => (
          <Skeleton key={i} className="h-28 w-full rounded-xl" />
        ))}
      </div>
    );
  }

  if (!history || history.length === 0) {
    return (
      <div className="text-center py-12 px-4 border border-dashed rounded-xl bg-muted/20">
        <p className="text-muted-foreground">No recent generations — generate your first audio above</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <h3 className="text-lg font-medium text-foreground">Recent Generations</h3>
      <div className="space-y-5">
        {history.map((record) => {
          const surahLabel =
            record.surahNumber
              ? `Surah ${record.surahNumber}${record.ayahRange ? ` • Ayah ${record.ayahRange}` : ""}`
              : record.label ?? "Custom Text";
          const reciterLabel = record.reciter ? RECITER_NAMES[record.reciter] ?? record.reciter : null;
          const subtitle = [reciterLabel, new Date(record.createdAt).toLocaleDateString()].filter(Boolean).join(" • ");

          return (
            <div key={record.id} className="flex flex-col gap-2">
              <AudioPlayer src={record.audioUrl} title={surahLabel} subtitle={subtitle} />
              {record.text && (
                <div
                  className="px-4 py-3 bg-muted/30 rounded-lg text-right font-arabic text-lg leading-loose"
                  dir="rtl"
                >
                  {record.text.length > 200 ? record.text.slice(0, 200) + "…" : record.text}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
