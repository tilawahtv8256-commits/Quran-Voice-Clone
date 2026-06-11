import { Router, type IRouter } from "express";
import healthRouter from "./health";
import ttsRouter from "./tts";
import quranRouter from "./quran";

const router: IRouter = Router();

router.use(healthRouter);
router.use(ttsRouter);
router.use(quranRouter);

export default router;
