# Latent space programming: programmable intermediate representations

**Source:** [CMU project page](https://latent-space-programming.github.io/), Shantanu Jaiswal, Anurag Bagchi, Martial Hebert and Deepak Pathak, December 29, 2026. Reviewed January 1, 2027 UTC. The page still says the full paper is forthcoming; author report, not peer review or replication. No upstream code run, no model downloaded.

## Evidence and scope

An LLM develops and revises runtime programs controlling intermediate representations while the underlying generative parameters remain frozen. The project shows edits to features, attention, denoising and temporal state; it also uses explicit external scene state to maintain consistency. Reported MiniMax-H3 Physics-IQ Verified image-to-video accuracy is 39.8% baseline, 61.1% with Sol 6.2 and 64.9% with Astra 6.3; video-to-video is 47.9%, 68.4%, 72.2% respectively. Both programmers use high effort and up to five iterations. On image editing, LSP overall score 4.19/5 trails the trained native editor's 4.28, though action edits lead 4.42 versus 3.52. Up to ten attempts and model judging apply. The computational cost of program discovery and repair matters; equal total-budget superiority is not established. Text reasoning transfer remains untested.

## Why it matters for our research

Weight-space programming changes durable parameters; latent-space programming changes intermediate computations while keeping the checkpoint fixed. The two are complementary, not interchangeable, and both differ from editing external memories. A fourth locus, orchestration, changes which computations occur. For the 20 W long-term goal, the promising question is whether a small persistent specialist can exploit a rare expensive discovery repeatedly, avoiding repeated large-model reasoning without compromising independent correctness.

Build on our existing [frozen-weight adaptation track](../frozen-weight-adaptation.md) and the X455–X480 looped weight-program experiments recorded in [status](../status.md). Instead of testing visual generation first, consider text and symbolic working state:

- Explicit state and constraint identities live outside the model, with source provenance and version. A neural representation may propose or refine a state; it cannot establish facts or authority.
- A small typed intervention program may transport selected internal state across iterations, restrict an update to designated representation coordinates, or restore a validated snapshot. Its scope, model revision, shape, numeric bounds and loop horizon must be explicit. Verify that intervention-off reproduces the original frozen model and that scoped intervention cannot silently change unrelated outputs.
- Program discovery is expensive. Freeze reusable intervention libraries on separate development tasks, then test on unseen task families. Distinguish discovery cost from per-call cost and report break-even reuse. Test transfer across seeds and architectures rather than assuming a latent coordinate has stable meaning.
- If competent and accessible, Dory2.0-4B is a later text-model candidate; use an ordinary small CPU recurrent model first. No unsupported hooks or pretrained changes without reviewing the actual runtime.

## Proposed bounded pilot (not yet preregistered)

After the current causal source cohort, complete the hard-problem research gate before design. Use innocuous synthetic text state-tracking and constraint satisfaction with independent exact transition oracles. Qualify a frozen base model on short sequences before testing long or counterfactual sequences. Compare a base pass, matched extra iterations or candidate search, external state correction plus ordinary decoding, an internal state intervention, and a deterministic interpreter. A hybrid adds internal intervention to the same external-state input so improvement cannot be attributed to privileged information. Match seed, context, observation access and total budget; include incorrect location, stale state, mismatched checkpoint and intervention-off controls. Evaluate whole trajectory correctness, unrelated-output preservation, failure/abstention, CPU time and memory; account for program synthesis and verification. Preserve cases that fail all neural arms and ordinary code wins. No claim that latent programming improves text models or achieves target power until tested.

Track the publication for full methods and artifacts; prioritize safe text/code applications. No implementation or testing on biological, real-world physical-control or other dual-use tasks.
