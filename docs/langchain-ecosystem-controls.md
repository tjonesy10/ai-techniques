# LangChain ecosystem: reusable controls for agent research

User-supplied [GitHub organization](https://github.com/langchain-ai), reviewed December 27, 2026. This is a focused software survey, not a review of every repository or evidence that a framework beats another. Public HEAD revisions were resolved; publisher documentation and READMEs were screened. No package installed, agent executed, account connected, or cloud resource provisioned.

| Component | Pinned source | Role in this lab |
|---|---|---|
| LangChain | [fa7da1c](https://github.com/langchain-ai/langchain/tree/fa7da1c8db821b751c5a32814e9e89b2cba6ec54) | Model/tool adapters and basic agent control; compare against our minimal model loop rather than migrate the harness. |
| LangGraph | [b792412](https://github.com/langchain-ai/langgraph/tree/b792412387b682fae4e5468f39e197d6bafccd52) | Typed state transitions, checkpoints, interrupts and mixed deterministic/model nodes. Closest reusable runtime for long-running work. |
| Deep Agents | [bce64ec](https://github.com/langchain-ai/deepagents/tree/bce64ec515c4e0bf5136706ede2e508aa665be1d) | Higher-level control with planning, context compression, filesystem-backed skills and isolated delegated tasks. Compare whole-harness costs and ablate features. |
| OpenWiki | [a4c3d67](https://github.com/langchain-ai/openwiki/tree/a4c3d673659239fa8a77f7022b3bd153d7e712b5) | Maintain source-linked repository knowledge; incremental change detection, page checkpoints and reviewed claim revision. Strong analogue for our evidence ledger. |
| Open SWE / Robin | [ce57f18](https://github.com/langchain-ai/open-swe/tree/ce57f18cbc6037d6b58360d9af488c0ecc472c74) | Asynchronous coding, persistent sandboxes and work intake; reference for long-running software factory design. |
| Agent Protocol | [a74ea42](https://github.com/langchain-ai/agent-protocol/tree/a74ea425c6380bfc5e46d5d30d25b5cc764ab9c5) | Proposed cross-framework runs, threads, state revisions and schema discovery. Compare with our typed task/lease contracts. |
| LangChain skills | [87f84f4](https://github.com/langchain-ai/langchain-skills/tree/87f84f40e7d7954720e1fa7658054e7c3f8afd0f) | Candidate on-demand procedural documentation; inspect before using, not a trusted instruction authority. |

The Python core repositories, OpenWiki, Open SWE and Agent Protocol are listed as MIT on GitHub. Review exact revision licenses and dependencies before reuse. LangSmith is the commercial observability/deployment layer; it is optional for local evaluation. No hosted traces or private data uploads are needed.

## Mechanisms worth testing

- [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence): distinguish run/thread state checkpoints from application-managed cross-thread knowledge. A recoverable checkpoint does not prove that an external operation happened exactly once or remains authorized. Keep independently verified effects and revision-bound receipts.
- [Deep Agents](https://docs.langchain.com/oss/python/deepagents/overview): compare compression, selective skills, planning and delegation under one context/call budget. Subagent isolation is a context-management mechanism, not proof of authority separation or independent verification.
- [OpenWiki](https://docs.langchain.com/oss/openwiki/overview): versioned source evidence and resumable page-level work are directly relevant to maintaining truth as code changes. A source pointer alone cannot establish entailment. Test corrections, retractions, changed code, misleading near matches and the cost of keeping the wiki fresh. Include exact retrieval and deterministic extraction baselines.
- [Open SWE](https://github.com/langchain-ai/open-swe): publisher describes persistent per-thread sandboxes, recurring work and PR follow-up. Its README explicitly warns broad GitHub access may be present, and workflow-file approvals do not cover every possible external write. Do not deploy as-is with repository-wide credentials; use local mock repositories with inert tools and deny network/mutations by default.
- [Agent Protocol](https://github.com/langchain-ai/agent-protocol): model-independent state and concurrency interfaces may help heterogeneous groups cooperate, but do not establish shared semantics, authoritative state or safety. Verify stale leases, replay and conflicting updates separately.

## Proposed staged comparisons (not executed)

1. **Single agent:** compare the [minimal workshop-style loop](minimal-coding-agent-harness.md), LangChain basic agent and LangGraph state machine with the same model, tool semantics and budgets. Inject restarts and ambiguous tool receipts. Test with a deterministic backend first, then Dory/Inkling adapters if available.
2. **Long-running context:** compare raw evidence retrieval, change-aware source-derived wiki, and wiki plus on-demand raw lookup on later repository revisions. Hold information access constant; measure complete evidence, unsupported claims, indexing CPU/bytes, query CPU/bytes and obsolete claims after changes.
3. **Compound agents:** compare Deep Agents-style planning/delegation against one agent and a deterministic scheduler using the [swarm engineering plan](swarm-engineering-review.md). Separate context isolation from model count; share a fixed total inference budget. Compare final independent acceptance, restart recovery, duplicate work, stale updates and human review.

Do not choose the framework by feature count. Preserve the lab's vendor-independent evidence formats and independently verified acceptance. Adopt a reusable component only if the measured result justifies its dependency and operational cost. Keep all experiments local, use approved dependencies, exclude live external effects, and record failures.
