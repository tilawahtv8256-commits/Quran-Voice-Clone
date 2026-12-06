import { Router, type IRouter } from "express";
import healthRouter from "./health";
import ttsRouter from "./tts";
import quranRouter from "./quran";
import voicesRouter from "./voices";
import jobsRouter from "./jobs";
import ledgerRouter from "./ledger";
import systemRouter from "./system";
import autopilotRouter from "./autopilot";
import youtubeRouter from "./youtube";

const router: IRouter = Router();

router.use(healthRouter);
router.use(ttsRouter);
router.use(quranRouter);
router.use(voicesRouter);
router.use(jobsRouter);
router.use(ledgerRouter);
router.use(systemRouter);
router.use(autopilotRouter);
router.use(youtubeRouter);

export default router;
