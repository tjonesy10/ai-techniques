# X608: official compressed archive identity

**ADMIT release bytes only.** The official organizer gzip returned HTTP 200 from the pinned HTTPS URL, 16,901,365 bytes. Python gzip and an independently invoked system gzip both expanded exactly 728,558,522 bytes, SHA-256 af63bc687fc4152f2123b05c3af7772b37ef3fce2d3f67f812666c9e356baae7 and MD5 4eb909242351193a61e1c15b9c3cc814. The byte count and legacy MD5 match the original X607 publisher record. Compressed SHA-256 43edc7abe7b53c75f53f91b6720ba20878de8a3216b5202ae22a0442b92e9c9a. Acquisition plus replay took 11.18 s wall, 8.20 CPU s. Six gates pass; no source rows interpreted or published. The compressed temporary file was deleted automatically, and expanded bytes were never persisted.

The [frozen protocol](../../docs/trace-led-archive-admission.md), [aggregate receipt](identity.json) and [streaming acquisition code](../../tools/x608_archive.py) support independent replay. The test command below verifies byte cap, exact synthetic expansion, truncation and redirect controls. No dataset task results, no new model, no power measurements. The next run may independently preregister a streaming shape census with strict XML/entity handling, privacy-minimal aggregates, and exact revision verification first. Do not score or inspect target activities until the split and interpretation rules are frozen separately. A verified archive is not yet an evaluation dataset.

```sh
# This command obtains one official release and deletes temporary raw bytes.
timeout 120s python3 tools/x608_archive.py
python3 -m unittest discover -s tests -p test_x608_archive.py -v
```

Attribution: van Dongen, Boudewijn (2019), *BPI Challenge 2019*, 4TU.Centre for Research Data, [DOI](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1), CC BY 4.0. [Organizer source](https://icpmconference.org/2019/icpm-2019/contests-challenges/bpi-challenge-2019/), [metadata admission](../X607-dev-001/README.md).
