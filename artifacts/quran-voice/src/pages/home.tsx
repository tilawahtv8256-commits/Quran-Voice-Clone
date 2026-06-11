import { useState } from "react";
import { GeneratorForm } from "@/components/generator-form";
import { HistoryList } from "@/components/history-list";
import { AudioPlayer } from "@/components/audio-player";
import { type HistoryRecord } from "@/lib/hf-tts";

export default function Home() {
  const [currentGen, setCurrentGen] = useState<HistoryRecord | null>(null);
  const [historyKey, setHistoryKey] = useState(0);

  const handleGenerated = (record: HistoryRecord) => {
    setCurrentGen(record);
    setHistoryKey((k) => k + 1);
  };

  return (
    <div className="min-h-screen bg-background">
      <div className="max-w-4xl mx-auto px-4 py-12 md:py-20 flex flex-col gap-12">

        <header className="text-center space-y-4">
          <h1 className="text-4xl md:text-5xl font-bold tracking-tight text-primary font-serif">
            Quran Voice Generator
          </h1>
          <p className="text-lg text-muted-foreground max-w-xl mx-auto">
            Create reverent, high-quality Quran recitations using AI. Copyright-free and perfectly paced for contemplation.
          </p>
        </header>

        <main className="grid md:grid-cols-[1fr] gap-8">
          <div className="max-w-2xl mx-auto w-full">
            <GeneratorForm onGenerated={handleGenerated} />
          </div>

          {currentGen && (
            <div className="max-w-2xl mx-auto w-full space-y-4 animate-in fade-in slide-in-from-bottom-4 duration-500">
              <h3 className="text-xl font-medium text-foreground text-center">Your Generation</h3>
              <AudioPlayer
                src={currentGen.blobUrl}
                title={currentGen.title}
              />
              <div
                className="px-6 py-4 bg-muted/30 border border-muted rounded-xl text-right font-arabic text-2xl leading-loose"
                dir="rtl"
              >
                {currentGen.text}
              </div>
            </div>
          )}
        </main>

        <div className="max-w-2xl mx-auto w-full border-t pt-12">
          <HistoryList refreshKey={historyKey} />
        </div>

      </div>
    </div>
  );
}
