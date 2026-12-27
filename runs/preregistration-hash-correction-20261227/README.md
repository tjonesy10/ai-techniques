# Pre-score canonical hash repair: X369 and X370

Canonical ledger validation caught incorrect frozen_hash fields while registering X371. Neither X369 nor X370 has been scored, and X370 evidence has not been prepared. Both original entries and document hashes are preserved in [originals.json](originals.json), along with canonical hashes. The original protocol text equals the unchanged analysis_plan exactly. Only frozen_hash fields are repaired to the canonical structured-payload digest required by tools/validate_prereg.py; selection, gates, source, dates, and all analysis fields unchanged. The published original entries remain in Git history. No X368 preregistration changed.

The X369 working protocol also repairs a broken historical X245 Markdown link (dev rather than heldout directory); the frozen analysis_plan retains its original text. No experimental rule changes.
