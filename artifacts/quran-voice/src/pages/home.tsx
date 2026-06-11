import { useState } from "react";
import { GeneratorForm } from "@/components/generator-form";
import { HistoryList } from "@/components/history-list";
import { AudioPlayer } from "@/components/audio-player";

export default function Home() {
  const [currentGen, setCurrentGen] = useState<{ id: string, url: string, text: string } | null>(null);

  return (
    <div className="min-h-screen bg-background">
      <div className="max-w-4xl mx-auto px-4 py-12 md:py-20 flex flex-col gap-12">
        
        {/* Header */}
        <header className="text-center space-y-4">
          <h1 className="text-4xl md:text-5xl font-bold tracking-tight text-primary font-serif">
            Quran Voice Generator
          </h1>
          <p className="text-lg text-muted-foreground max-w-xl mx-auto">
            Create reverent, high-quality Quran recitations using AI. Copyright-free and perfectly paced for contemplation.
          </p>
        </header>

        {/* Main Generator Section */}
        <main className="grid md:grid-cols-[1fr] gap-8">
          <div className="max-w-2xl mx-auto w-full">
            <GeneratorForm onGenerated={(id, url, text) => setCurrentGen({ id, url, text })} />
          </div>

          {/* Current Generation Result */}
          {currentGen && (
            <div className="max-w-2xl mx-auto w-full space-y-4 animate-in fade-in slide-in-from-bottom-4 duration-500">
              <h3 className="text-xl font-medium text-foreground text-center">Your Generation</h3>
              <AudioPlayer 
                src={currentGen.url} 
                title="Generated Audio" 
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
          <HistoryList />
        </div>
        
      </div>
    </div>
  );
}
