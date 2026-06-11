import { Router, type IRouter } from "express";
import { GetSurahParams } from "@workspace/api-zod";

const router: IRouter = Router();

type AlQuranSurah = {
  number: number;
  name: string;
  englishName: string;
  englishNameTranslation: string;
  numberOfAyahs: number;
};

type AlQuranAyah = {
  number: number;
  text: string;
  numberInSurah: number;
};

type AlQuranSurahDetail = AlQuranSurah & {
  ayahs: AlQuranAyah[];
};

let surahsCache: ReturnType<typeof mapSurah>[] | null = null;
let surahsCacheTime = 0;
const CACHE_TTL = 24 * 60 * 60 * 1000;

function mapSurah(s: AlQuranSurah) {
  return {
    number: s.number,
    name: s.name,
    englishName: s.englishName,
    arabicName: s.name,
    ayahCount: s.numberOfAyahs,
  };
}

router.get("/quran/surahs", async (req, res): Promise<void> => {
  const now = Date.now();
  if (surahsCache && now - surahsCacheTime < CACHE_TTL) {
    res.json(surahsCache);
    return;
  }

  try {
    const response = await fetch("https://api.alquran.cloud/v1/surah");
    if (!response.ok) {
      throw new Error(`AlQuran API error: ${response.status}`);
    }
    const data = await response.json() as { data: AlQuranSurah[] };
    surahsCache = data.data.map(mapSurah);
    surahsCacheTime = now;
    res.json(surahsCache);
  } catch (err) {
    req.log.error({ err }, "Failed to fetch surahs");
    res.status(500).json({ error: "Failed to fetch Quran data" });
  }
});

router.get("/quran/surah/:number", async (req, res): Promise<void> => {
  const params = GetSurahParams.safeParse(req.params);
  if (!params.success) {
    res.status(400).json({ error: params.error.message });
    return;
  }

  const { number } = params.data;

  try {
    const response = await fetch(
      `https://api.alquran.cloud/v1/surah/${number}`
    );

    if (response.status === 404) {
      res.status(404).json({ error: "Surah not found" });
      return;
    }

    if (!response.ok) {
      throw new Error(`AlQuran API error: ${response.status}`);
    }

    const data = await response.json() as { data: AlQuranSurahDetail };
    const s = data.data;

    res.json({
      number: s.number,
      name: s.name,
      englishName: s.englishName,
      arabicName: s.name,
      ayahCount: s.numberOfAyahs,
      ayahs: s.ayahs.map((a) => ({
        number: a.number,
        text: a.text,
        numberInSurah: a.numberInSurah,
      })),
    });
  } catch (err) {
    req.log.error({ err }, "Failed to fetch surah");
    const message = err instanceof Error ? err.message : "Unknown error";
    res.status(500).json({ error: message });
  }
});

export default router;
