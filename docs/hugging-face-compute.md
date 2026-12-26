# Hugging Face compute through GitHub Actions

## Decision and status

Use the existing public ai-techniques repository as the control plane for bounded Hugging Face Jobs, not as a credential store. A manual or main-branch request triggers a GitHub-hosted CPU controller; the controller may submit a separate HF compute job only with explicit authorization. Direct HF connector currently provides account/catalog reads, but its OAuth grant did not include Jobs. No paid job is launched by this setup, and no GPU result is claimed.

The initial pilot is a short CUDA smoke test. It checks real GPU availability, VRAM and a deterministic integer calculation, not model quality or power. The initial request is dry-run only. Its estimate is $0.16 using 12 reserved minutes on a 24 GB L4, with ten minutes actual configured job timeout and two minutes conservative pricing allowance. Pricing is rechecked at submission. This is a per-request software estimate, not a hard provider spending cap or actual billed total. Host startup may differ; review billing and stop on an uncertain charge.

## Maintainer setup (one time)

1. At [HF billing](https://huggingface.co/settings/billing), confirm a positive compute credit balance or add only the budget you explicitly approve. GitHub Actions does not provide the GPU for free.
2. At [HF tokens](https://huggingface.co/settings/tokens), create a fine-grained personal access token with permission to start and manage Jobs. Do not grant unnecessary repo writes or inference access. Never paste the token into conversation, repository contents, or public logs.
3. At [GitHub Environments](https://github.com/tjonesy10/ai-techniques/settings/environments), create an environment named `hf-compute`. Restrict deployment branches to main, require your review before deployment, and prevent self-review if a separate trusted reviewer is available. Do not put the token into an unrestricted repository secret or enable paid execution before protecting the environment. Environment settings and secret presence require maintainer verification.
4. In that environment, add the secret `HF_TOKEN` and variable `HF_COMPUTE_ENABLED` with value `yes` only when ready to enable approved runs. The secret must remain isolated to the protected environment.
5. Inspect [Actions](https://github.com/tjonesy10/ai-techniques/actions) for the dry-run plan. Only after explicitly authorizing a paid smoke test, an agent can update `compute/request.json` to `mode: submit`, give it a new request ID, and push via the normal, non-force commit process. Review its published plan and approve the environment deployment. Do not approve a plan you did not authorize.

## Runner contract

- Main pushes changing the request/workflow, or manual dispatch on main, run a credential-free plan; pull requests and forks cannot trigger paid execution.
- The separate execute job needs a validated submit-mode request, a protected environment, a first workflow attempt, enabled variable, and scoped secret. The token is never forwarded to the remote workload.
- Only reviewed named smoke workloads and hardware are accepted. No arbitrary shell command, image, namespace, secret forwarding, schedule, or model download comes from the request. Maximum timeout 600 seconds, queue timeout 120 seconds, one attempt, per-request estimate at most $0.20. The runner rechecks the live catalog and account before submitting.
- A stable request label is checked against existing HF Jobs; a single workflow concurrency group prevents parallel launches. An ambiguous submission is never retried automatically. If connectivity fails, inspect the HF Jobs dashboard by request label before deciding on a new ID. GitHub reruns cannot execute. Provider API behavior, deleted jobs and out-of-band launches can defeat deduplication, so do not claim exactly-once billing.
- Status and small receipts are printed to public Actions logs; never put sensitive data in a workload or output. Provider timeout is the fallback if the GitHub runner dies; cancellation is best effort and must be verified in HF. A terminal completion is not proof the experimental result is correct.
- No recurring or unrestricted paid runs. Adding experiments requires a reviewed allowlisted workload, preregistration, estimated and actual cost reconciliation, and an appropriate output path. For larger artifacts use a private HF bucket with scoped access; hash and independently verify results before adding public evidence. Never infer whole-system power from cloud prices.

## Verification and extension

Local: `python tools/hf_compute.py` and `python -m unittest discover -s tests -p test_hf_compute.py -v`. The unit tests mock the remote provider; they exercise guardrails, submission shape, terminal states, and cancellation, not real GPU access. The SDK is pinned in `compute/requirements.txt`. First real smoke test is pending maintainer configuration and authorization. If no Jobs credit or permission, report it and continue free local research.

Sources: [HF Jobs configuration](https://huggingface.co/docs/hub/jobs-configuration), [Jobs pricing](https://huggingface.co/docs/hub/jobs-pricing), [GitHub protected environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments).
