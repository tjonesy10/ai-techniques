# X546: durable text evidence with explicit source-span contracts

The numerical runtime in X545 only supports typed quantities; adding arbitrary
text as an encoded number would conflate domains. Reuse the transactional
grant/revision/receipt pattern with an explicit text observation type, bounded
Unicode character offsets, the full source digest, raw value digest, exact
signed benchmark contract and current grant epoch. The caller supplies the
issuer key. A benchmark issuer is not user authority and a matching string
is not proof of meaning. Store source and receipts only in a temporary local
database; publish aggregate counts and hashes, not dataset text.

Use the author-distributed QuAC train v0.2 JSON, SHA256
ff5cca5a2e4b4d1cb5b5ced68b9fce88394ef6d93117426d6d4baafbcc05c56a.
Preflight verified 11,567 paragraphs and 83,568 questions with answer_start.
Earlier lab X347/X348 used validation; train is a new file, not necessarily
unseen to pretrained models or annotators. Scan all questions. Exact offsets
must match all original/alternative author annotations. Remove only the
universal trailing CANNOTANSWER sentinel; exclude malformed, mixed,
non-singleton or overbound references. Count each rejection. The no-answer
sentinel is a benchmark condition for *withholding* a span contract, not
verified knowledge of absence.

Selection fixed: first 24 distinct normalized page titles by stable hash,
with at least two later (not first) eligible questions and one later
unanswerable. Source <=80,000 chars and eligible spans <=4096 chars. First
up to four eligible positive turns and first two negatives in dialogue
order. Thus this is a selected development slice, not representative
prevalence or end-to-end conversation performance. No model, no fitting.

Two revisions per document. Initially verify original span directly from
publisher offset and independent text equality. In revision 2, prepend
a synthetic notes block containing each accepted span once, shifting original
coordinates while preserving exact text. The trusted fixture explicitly
rebases the approved address; the runtime does not infer the new target.
For each observation verify raw/whole-source hash and exact value, reject
the newly constructed equal-text wrong address and prior stale receipt.
Count naturally duplicated spans in revision 1 separately. Recomputed
wrong digests with three mutations (value, contract, source) must hold.
Grant negative turns but issue no span contract; copied sibling receipts
must hold. One actual precommit and postcommit exit per document; verify
idempotent reuse, revoke/restore one task and preserve current siblings.
Reverse traversal must reproduce counts and receipt digest. Baseline:
exact-text equality would allow each constructed equal-text alternate.

Six gates: exact full 11,567/83,568 screen and 24 selected; >=96 positive
receipts and >=48 negative forgeries denied; all second-revision stale and
same-text alternate holds; three mutants per observation, all 24 scoped
revocations and all other siblings correct; exactly 48 child process exits
per replay; equal forward/reverse digest and counts, <=180s each. Report
parent CPU/wall per replay, not child-inclusive or economic advantage.
No automatic semantic authorization, end-to-end QA, formal proof or
production adoption.
