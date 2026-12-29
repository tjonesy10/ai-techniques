# Research ingestion workflow

## Retrieve

1. Choose a question and specify what would disconfirm the leading theory.
2. When authorized and available, use [alphaXiv MCP](https://www.alphaxiv.org/docs/mcp): `discover_papers`, `get_paper_content`, `answer_pdf_queries`, `get_paper_code`, and `read_files_from_github_repository` as appropriate. Inspect the returned tool schema before use. Record the search terms, date, retrieval method and paper revision.
3. Use the original paper for each factual claim, including negative results, comparison conditions, tables and sections. Keep paper-derived metadata and original paraphrases rather than complete source text. Deduplicate by arXiv identifier and version, DOI or canonical source.
4. If MCP is not available, use original arXiv/publisher sources, mark the actual route, and do not bypass access restrictions. Initial seed used original arXiv sources after an access denial. The official ChatGPT alphaXiv connector subsequently authenticated and discovery, PDF queries and implementation lookup succeeded. See data/discoveries.jsonl for search provenance. Do not retry denied access without corrected authorization.
5. Verify referenced code/model/data, pin commits or versions and licenses when available. A linked artifact is not a runnable artifact.

For difficult or unfamiliar targets, follow the [bounded source-discovery workflow](source-discovery-workflow.md): vary search paths, use primary-source link graphs, and compare unique verified findings rather than link counts.

## Extract and challenge

Write one record per mechanism and reported result as appropriate. Capture exact locator and conditions, metric units, baseline, sample size, measurement boundary, limitations and artifacts. Mark abstract-only screen versus selected full-text inspection. Missing numbers remain null. Separate what authors measured from estimated claims, our interpretation and hypotheses for combinations.

Review all quantitative claims against the original passage. Seek contradictory papers, simpler approaches, failed results, missing controls, overfit benchmarks and unclear costs. Prioritize first-party papers and independently replicated experiments; a new paper does not automatically overturn older evidence.

## Synthesize and act

Update the question coverage and relationship map for each meaningful contribution. Choose an experiment only when it would change an architecture decision. Freeze the baseline, held-out cases and independent acceptance mechanism before running. Report negative outcomes and whether the cheaper approach wins. Pin run logs and artifacts; only promote a technique when evidence warrants it. Review claims and IDs before adding an additive commit.

## Research intake

Seed coverage is intentionally broad rather than systematic; it is not a literature census. Candidate records now exist for small-model distillation, speculative decoding, quantization beyond BitNet, adaptive/test-time compute, retrieval-augmented generation and automatic prompt optimization; they have no local evidence. Remaining searches: post-2026-10 edge inference under measured 20–30 W, energy-aware routing, continual learning with verified symbolic models, memory privacy/deletion, creative transfer and robust persistent agents. Include foundational sources and recent counterexamples. Tag open gaps rather than fill them with speculation.

## Agent access and portable intake

- If the alphaXiv connector is already enabled, discover its available tools and read their live argument definitions. The connected discovery, PDF query, and code lookup paths were exercised on 2026-12-24; access varies by agent/environment.
- For ChatGPT, the [alphaXiv connector listing](https://chatgpt.com/plugins/plugin_asdk_app_6a69834b831c8191a0281d6aca1722f0) is the starting point. For Codex, the documented MCP server address is `https://api.alphaxiv.org/mcp/v1`; setup commands are `codex mcp add alphaxiv --url https://api.alphaxiv.org/mcp/v1` and `codex mcp login alphaxiv`. Confirm the current documentation/CLI and authorization in your environment. Do not commit credentials or ask users for raw tokens.
- If discovery or PDF tools are unavailable, continue with original permitted primary sources. Log inaccessible papers, and never invent retrieval results.

A bounded intake task: choose a question ID; query the discovery tool with the mechanism, intended capability, relevant budget, and alternative; save returned candidates in a Discovery record; screen the most relevant and disconfirming candidates; inspect exact PDF/HTML passages; look up implementations; create linked Paper/Technique/Result/Limitation/Artifact records; propose revisions to architecture edges or an experiment only if justified. Record which candidates were screened versus deferred. Preserve the paper version and search provenance so another agent can rerun the intake. Use the existing JSONL rows as examples of the required shape; do not copy their claims to unrelated papers.

Prioritize extracting mechanisms and reusable implementation ideas over rephrasing abstracts. A successful intake changes a decision, identifies an uncertainty, or supplies an actionable reproduction target. A paper with only theoretical or projected evidence is still useful if that distinction is maintained.
