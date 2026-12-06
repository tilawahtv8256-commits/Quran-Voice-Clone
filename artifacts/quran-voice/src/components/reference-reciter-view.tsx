import { useState } from "react";
import { GeneratorForm } from "./generator-form";
import { HistoryList } from "./history-list";
import { AudioPlayer } from "./audio-player";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Headphones, Info } from "lucide-react";

export function ReferenceReciterView() {
  const [currentGen, setCurrentGen] = useState<{
    id: string;
    url: string;
    text: string;
    label: string;
  } | null>(null);

  return (
    <div className="space-y-8 max-w-2xl mx-auto">
      <Alert className="bg-blue-500/10 border-blue-500/30 text-blue-900 dark:text-blue-200">
        <Info className="h-4 w-4 text-blue-600" />
        <AlertTitle className="text-xs font-semibold flex items-center gap-1.5">
          <Headphones className="h-3.5 w-3.5" /> Personal Reference Listening Only
        </AlertTitle>
        <AlertDescription className="text-xs leading-relaxed mt-1">
          This mode accesses real human Quran recitations (Mishary Alafasy, Abdul Basit, Al-Husary, Sudais, etc.) from public CDNs for your personal study and listening. 
          <strong> Note:</strong> These are copyrighted third-party performances; do not re-upload them to YouTube as derivative content.
        </AlertDescription>
      </Alert>

      <GeneratorForm
        onGenerated={(id, url, text, label) => setCurrentGen({ id, url, text, label })}
      />

      {currentGen && (
        <div className="space-y-4 animate-in fade-in slide-in-from-bottom-4 duration-500">
          <AudioPlayer src={currentGen.url} title={currentGen.label} />
          {currentGen.text && (
            <div
              className="px-6 py-4 bg-muted/30 border border-muted rounded-xl text-right font-arabic text-2xl leading-loose"
              dir="rtl"
            >
              {currentGen.text.length > 300 ? currentGen.text.slice(0, 300) + "…" : currentGen.text}
            </div>
          )}
        </div>
      )}

      <div className="border-t pt-8">
        <HistoryList />
      </div>
    </div>
  );
}
