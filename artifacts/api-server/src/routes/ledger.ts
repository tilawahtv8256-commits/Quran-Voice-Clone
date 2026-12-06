import { Router, type IRouter } from "express";
import { getLedgerEntries } from "../lib/ledger";

const router: IRouter = Router();

// GET /ledger
router.get("/ledger", async (_req, res) => {
  try {
    const entries = await getLedgerEntries();
    res.json(entries);
  } catch (err) {
    res.status(500).json({ error: (err as Error).message });
  }
});

export default router;
