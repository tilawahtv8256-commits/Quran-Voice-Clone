import { useGetTtsHistory } from "@workspace/api-client-react";
import { AudioPlayer } from "./audio-player";
import { Skeleton } from "@/components/ui/skeleton";

export function HistoryList() {
  const { data: history, isLoading, error } = useGetTtsHistory();

  if (isLoading) {
    return (
      <div className="space-y-4">
        <h3 className="text-lg font-medium">Recent Generations</h3>
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-32 w-full rounded-xl" />
          ))}
        </div>
      </div>
    );
  }

  if (error || !history) {
    return null;
  }

  if (history.length === 0) {
    return (
      <div className="text-center py-12 px-4 border border-dashed rounded-xl bg-muted/20">
        <p className="text-muted-foreground">No recent generations</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <h3 className="text-lg font-medium text-foreground">Recent Generations</h3>
      <div className="space-y-4">
        {history.map((record) => {
          let title = "Custom Text";
          if (record.surahNumber) {
            title = `Surah ${record.surahNumber}`;
            if (record.ayahRange) {
              title += `, Ayah ${record.ayahRange}`;
            }
          }

          return (
            <div key={record.id} className="flex flex-col gap-2">
              <AudioPlayer 
                src={record.audioUrl} 
                title={title}
                subtitle={new Date(record.createdAt).toLocaleDateString()}
              />
              <div 
                className="px-4 py-3 bg-muted/30 rounded-lg text-right font-arabic text-lg leading-loose"
                dir="rtl"
              >
                {record.text}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
