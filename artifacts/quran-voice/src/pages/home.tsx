import { useState } from "react";
import { GeneratorForm } from "@/components/generator-form";
import { HistoryList } from "@/components/history-list";
import { AudioPlayer } from "@/components/audio-player";

export default function Home() {
  const [currentGen, setCurrentGen] = useState<{
    id: string;
    url: string;
    text: string;
    label: string;
  } | null>(null);

  return (
    <div className="min-h-screen bg-background">
      <div className="max-w-4xl mx-auto px-4 py-12 md:py-20 flex flex-col gap-12">

        <header className="text-center space-y-3">
          <div className="inline-flex items-center gap-2 text-primary/70 text-sm font-medium tracking-wide uppercase mb-2">
            <span className="font-arabic text-lg">بِسْمِ ٱللَّهِ</span>
          </div>
          <h1 className="text-4xl md:text-5xl font-bold tracking-tight text-primary font-serif">
            Quran Voice Generator
          </h1>
          <p className="text-lg text-muted-foreground max-w-xl mx-auto">
            Download real Quran recitations by world-renowned reciters. Copyright-safe for YouTube and social media.
          </p>
        </header>

        <main className="max-w-2xl mx-auto w-full flex flex-col gap-8">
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
        </main>

        <div className="max-w-2xl mx-auto w-full border-t pt-12">
          <HistoryList />
        </div>

      </div>
    </div>
  );
}
