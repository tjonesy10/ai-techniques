# X556: frozen compact intent specialist before weight editing

Motivated by the [22:00 review](research-scans/2026-12-30-2200.md):
test whether ordinary output calibration captures the useful improvement
without editing any backbone weights. New source: [SNIPS external intent
benchmark](https://github.com/snipsco/nlu-benchmark/tree/b86ac7f1577868c42158d0dec77db50956046696/2017-06-custom-intent-engines), CC0
(license blob 670154e3538863b2d9891fd5483160fbdfc89164). Public data,
not secret or guaranteed unknown in pretraining. Use all seven intent
files, small train and validate splits (not full training). Pin exact blobs
in code before fetching outcomes. Join text segments without modification,
exclude normalized duplicate text across labels or across splits, select
20 unique training and 40 unique validation utterances per class by
SHA256 of normalized text with distinct fixed salts. If fewer than the
required counts, stop. No slot/entity information provided to any arm.
Label is a proposal, never permission to book, purchase or play anything.

Frozen [NLI checkpoint](https://huggingface.co/cross-encoder/nli-deberta-v3-xsmall/tree/a150876415327c80daeff35ca6f68f5ed8cf5c24),
Apache-2.0 model card, ONNX avx2 uint8 file
21b14751a95520953bfcc607ceeb617de7cbeaeb6d60f4c8966716c743985337,
87,377,068 bytes. Config/tokenizer pinned git blobs. Built-in runtime
only, no remote code, 4 CPU threads, batch 32, max 128 tokens, stop
if inputs exceed cap, logits finite, output shape 3. No Dory/Inkling
performance inference. For each utterance score all seven separately
using the literal hypothesis "The user wants to {description}." with
fixed descriptions in code, score = entailment logit minus max(other
two logits). Native choose largest score (ties label order). Calibration
uses 20 training labels per class, estimating additive class offsets by
two coordinate-descent sweeps in label order over offsets -3,-2,-1,0,1,2,3
maximizing training accuracy, ties smallest absolute then signed value.
Compare a trained character 2–5 gram TF-IDF logistic regression,
C=4, same 140 labels. No learned backbone or weight edit.
Report raw and calibrated top1, top2, per-class accuracy, ranking AUC
over all true-versus-other candidate comparisons, and lexical top1/2.
Report fit/load/inference CPU, wall, process peak RSS, artifact size,
and complete per-correct cost (shared inference counted in both neural
arms). Offline only, no actions. Second independent process repeats
the frozen inference and predictions, audit all source hash IDs and
scores independently against raw input labels and arithmetic, including
mutated claimed predictions and reordered candidate scores. The
independent audit cannot establish correctness of model internals.
Six integrity gates: source pins; disjoint 140/280 unique records; all
actual scores finite and complete; exact repeat predictions with logits
max abs delta <=1e-5; independently checked metrics; all wrong predicted
label receipt mutants detected. Competence gate native top1 >=80%;
calibration adoption gate >=5pp top1 over native, no class drops >10pp,
and >= lexical top1 at <=2x full CPU per correct. Zero-shot versus
supervised arms reported separately. Fail any gate honestly. Max 300s
per replay, no paid compute, power deferred. If competent but costs more,
keep lexical router and qualify neural only on hard residuals next;
require fresh independent transfer before weight-space edits.

Source Git blob pins:

- `2017-06-custom-intent-engines/AddToPlaylist/train_AddToPlaylist.json`: `ce905086b6f7d811903e7ec391367c4f06433c9e`
- `2017-06-custom-intent-engines/AddToPlaylist/validate_AddToPlaylist.json`: `2b92bb09182bbb253ff8282afa69ac62d1167b90`
- `2017-06-custom-intent-engines/BookRestaurant/train_BookRestaurant.json`: `8ae74d3d990ccc6ec30a53e345e3955f5b075ce1`
- `2017-06-custom-intent-engines/BookRestaurant/validate_BookRestaurant.json`: `74c37e372facdff494e0dcb900cef2c9721dde2c`
- `2017-06-custom-intent-engines/GetWeather/train_GetWeather.json`: `394cdc91c5087f2cb944e5f5d0848d7770d2b78a`
- `2017-06-custom-intent-engines/GetWeather/validate_GetWeather.json`: `0dceb1a008d7e52c0b51cd4e5d5b23136624b5ca`
- `2017-06-custom-intent-engines/PlayMusic/train_PlayMusic.json`: `e605ffc451904bd67fa4464ca34cdc19a2fe2658`
- `2017-06-custom-intent-engines/PlayMusic/validate_PlayMusic.json`: `d041130c5a4080a45449a357430f01241c3fb593`
- `2017-06-custom-intent-engines/RateBook/train_RateBook.json`: `1a2a94acdf0719b16b8823aa8e3b33a87bf08df1`
- `2017-06-custom-intent-engines/RateBook/validate_RateBook.json`: `1bf3c57098d1388387982cab156dfcd281745129`
- `2017-06-custom-intent-engines/SearchCreativeWork/train_SearchCreativeWork.json`: `835aaf745f9d58d1de1649a30b3cb3ef379c9493`
- `2017-06-custom-intent-engines/SearchCreativeWork/validate_SearchCreativeWork.json`: `d9fb087d5be5590db61ae733fa261b541f01f3e6`
- `2017-06-custom-intent-engines/SearchScreeningEvent/train_SearchScreeningEvent.json`: `58b2852f9a238d20d57e536224593c43ce745848`
- `2017-06-custom-intent-engines/SearchScreeningEvent/validate_SearchScreeningEvent.json`: `76d0d098b2c33282993bbd8b299d04e88df4cc92`
- `LICENSE`: `670154e3538863b2d9891fd5483160fbdfc89164`

Model config blob `855bc825dc75ef9bc0a33ca9619d2870531d4274`; tokenizer `12cc2e86bad0e731393847b017b32a7405ebd4f8`.

Fixed descriptions in alphabetical intent order: add a song to a playlist; book a restaurant reservation; get a weather forecast; play music; rate a book; find a creative work; find a movie screening.
