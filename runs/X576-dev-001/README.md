# X576: binary discourse qualification cohort

[Protocol](../../docs/wsd-binary-qualification.md) froze locally as
36a6c74 before source acquisition; published as
[893e6f5](https://github.com/tjonesy10/ai-techniques/commit/893e6f5baf55fbec59e89269abffa7a5b0d03cae)
after label-blind measurement. Cohort froze locally as 4259529 before
gold acquisition; the corresponding remote commit
[0bc18ae](https://github.com/tjonesy10/ai-techniques/commit/0bc18aef70ce1213d85494930cd8e4609434497e)
was published after local gold acquisition, before results publication.
Pinned source and noncommercial terms as in [X575](../X575-dev-001/README.md).
No raw text or sense keys published.

From 630 eligible exact binary menus, hash ordering selected 16 distinct
XML documents, lemmas and normalized sentences. No exact full-gloss
exposure or cross-source sentence overlap. Complete definitions with
example quotations removed; target marked by position, not occurrence
search. Both answer orders preserve the same sentence and target.
Separate Expat parser, full dictionary scan and WordNet sense-number
index reconstructed all 16 rows and 32 prompt hashes; five corrupted
cohort receipts rejected, forward/reverse exact. No 42D labels opened.

The pinned publisher ALLamended gold blob de5bbff78a903817b67291ee1cbdfa7048d24231
(231,738 bytes) matched the independently fetched Git tree. All 4,917
instance IDs present once; every supplied key exists in WordNet 3.0.
All selected keys belong to exact target and binary menu. No selected
row has multiple accepted senses. Separate gold audit reproduced
16 outcomes and rejected two further mutations.

| Control | Correct (both orders) |
|---|---:|
| First sense, fixed source order | 14/16 |
| Definition word overlap, ties first | 9/16 |

All six integrity gates passed. The first-sense baseline is so strong
that the preregistered model gate requires 16/16 both orders. This is
a small competence diagnostic, not an assessment or balanced rare-sense
benchmark. Do not relax the gate or select non-first-sense examples based
on these observed labels. No model result yet, no learned specialist,
autonomous semantic approval, speedup or power claim.

Reproduce X575 pinned source acquisition, plus the same pinned ALLamended
gold file and Git tree (acquire gold only after cohort freeze):

```sh
python3 -m tools.x576_wsd_cohort prepare /tmp/x576 /tmp/x576/cohort.json
python3 -m tools.x576_wsd_cohort prepare /tmp/x576 /tmp/x576/reverse.json --reverse
python3 -m tools.audit_x576 /tmp/x576 /tmp/x576/cohort.json /tmp/x576/reverse.json
# Freeze cohort; then obtain publisher gold file and tree.
python3 -m tools.x576_wsd_cohort gold /tmp/x576 /tmp/x576/gold.json /tmp/x576/cohort.json
python3 -m unittest tests.test_x576_wsd_cohort -v
```

[Local source-bound cohort](cohort.json), [separate reconstruction](cohort-audit.json),
[gold metadata and derived choices](gold-audit.json), [separate gold recount](gold-independent.json),
[measured timings](timing.json). Inference prompts remain local. Acquisition
and installation costs not measured; CPU/RSS for local processing only.
Next: fixed Dory one/two-loop A/B restricted readouts in the exact
frozen menu; reserve 42D, avoid any tuning or weight edits.

Repository verification: all seven validator/build checks and
`git diff --check` passed; full offline suite 705 tests (704 passed,
one skipped).
