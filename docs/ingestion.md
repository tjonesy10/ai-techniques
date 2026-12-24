# Research ingestion workflow

## Retrieve

1. Choose a question and specify what would disconfirm the leading theory.
2. When authorized and available, use [alphaXiv MCP](https://www.alphaxiv.org/docs/mcp): `discover_papers`, `get_paper_content`, `answer_pdf_queries`, `get_paper_code`, and `read_files_from_github_repository` as appropriate. Inspect the returned tool schema before use. Record the search terms, date, retrieval method and paper revision.
3. Use the original paper for each factual claim, including negative results, comparison conditions, tables and sections. Keep paper-derived metadata and original paraphrases rather than complete source text. Deduplicate by arXiv identifier and version, DOI or canonical source.
4. If MCP is not available, use original arXiv/publisher sources, mark the actual route, and do not bypass access restrictions. Initial seed used original arXiv sources after an access denial. The official ChatGPT alphaXiv connector subsequently authenticated and discovery, PDF queries and implementation lookup succeeded. See data/discoveries.jsonl for search provenance. Do not retry denied access without corrected authorization.
5. Verify referenced code/model/data, pin commits or versions and licenses when available. A linked artifact is not a runnable artifact.

## Extract and challenge

Write one record per mechanism and reported result as appropriate. Capture exact locator and conditions, metric units, baseline, sample size, measurement boundary, limitations and artifacts. Mark abstract-only screen versus selected full-text inspection. Missing numbers remain null. Separate what authors measured from estimated claims, our interpretation and hypotheses for combinations.

Review all quantitative claims against the original passage. Seek contradictory papers, simpler approaches, failed results, missing controls, overfit benchmarks and unclear costs. Prioritize first-party papers and independently replicated experiments; a new paper does not automatically overturn older evidence.

## Synthesize and act

Update the question coverage and relationship map for each meaningful contribution. Choose an experiment only when it would change an architecture decision. Freeze the baseline, held-out cases and independent acceptance mechanism before running. Report negative outcomes and whether the cheaper approach wins. Pin run logs and artifacts; only promote a technique when evidence warrants it. Review claims and IDs before adding an additive commit.

## Research intake

Seed coverage is intentionally broad rather than systematic; it is not a literature census. Next searches: post-2026-10 edge inference under measured 20–30 W, efficient small-model distillation and speculative decoding, energy-aware routing, continual learning with verified symbolic models, memory privacy/deletion, creative transfer and robust persistent agents. Include foundational sources and recent counterexamples. Tag open gaps rather than fill them with speculation.
