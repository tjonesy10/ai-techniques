# X658: label-blind TimeQA panel

[Protocol](../../docs/timeqa-qualification-panel.md) frozen in 63d506dd3f53aae7633b45b97fab8239a49acb6f.
All six gates passed. Six easy and six hard questions from twelve distinct
qualification documents, with context lengths 500–1177 words; both source identities verified.
The selection uses only idx/context/question projections, never target fields.
Reserve source rows are included in input-only census, but none selected or scored.
The [panel](panel.json) contains only hashes, counts and years, no upstream prose.
Repeat output is byte-identical. CPU 2.330 s and wall 2.335 s for two
selection processes combined; peak child RSS 174248 KiB. Download time not
separately measured; this is not an end-to-end efficiency benchmark.
Four synthetic regressions passed. No answer verification, model scoring,
or claim of uncontaminated testing. Next independently check evidence and
answer-span alignment in the selected panel without replacing any item.

Reproduce after acquiring both publisher files as in X656:

    python3 -m tools.x658_timeqa_panel /tmp/x656
    python3 -m unittest tests.test_x658_timeqa_panel -v
