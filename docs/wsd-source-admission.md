# X575: independently annotated lexical context admission

After X574, test whether an independently written discourse can supply
a label-blind sense menu without including the very sentence being
disambiguated. Maru et al. (ACL 2022), [section 5 and appendix A](https://aclanthology.org/2022.acl-long.324.pdf)
describe 42D as British National Corpus paragraphs manually annotated
against WordNet 3.0, with a second linguist (79.6% raw agreement).
This is a rare-sense challenge, explicitly excluding first senses and
SemCor-seen target senses, not a balanced competence qualification.
ALLamended is the conventional revised comparison corpus; choose it
for a later competence gate if admitted. Neither is a secret test.

Use [publisher repo](https://github.com/SapienzaNLP/wsd-hard-benchmark/tree/74ff055519b3c426330df9974a6603a0e638a3db), CC BY-NC 4.0 as declared;
42D also inherits BNC fragment terms as stated in paper footnote 11.
Local noncommercial research only, metadata/digests publication only.
Acquire just LICENSE.txt, ALLamended.data.xml and 42D.data.xml from
the pinned revision, plus official [WordNet 3.0 dictionary](https://wordnetcode.princeton.edu/3.0/WNdb-3.0.tar.gz).
No gold files, predictions, model or upstream code. Record SHA256,
length, and Git blob hash of XMLs; dictionary regular-member hashes,
version/license header; bounded 40 MiB per input/member, 100 MiB archive
decompressed. No XML DTD/entities or tar extraction.

For each corpus validate unique document, sentence and instance IDs,
nonempty sentence/target, and target POS and lemma. Count all instances
and restrict to NOUN/VERB with at least two dictionary senses for
future qualification. Build complete menu from index.noun/verb and
verify membership/offset through data and index.sense (no sense labels
from the corpus). Count exact full sentence token-span exposure in
any candidate gloss and in the portion preceding first quote, using
NFKC casefold token normalization. Also count sentences sharing a
normalized hash across the two corpora. Future prompts use definition
prefixes only, never example quotes; any exact exposure holds the row.
No gold label is read; no accuracy claim.

Freeze 32 ALLamended eligible rows in hash-ranked order of documents,
one per document and lemma, with at most one row per normalized sentence;
if fewer than 32, hold instead of weakening the contract. 42D is
reserved as challenge, only aggregate metadata audited; neither its
inputs nor IDs are printed or individually persisted. ALL qualification
receipts store only ID, source/target hashes, candidate count and
exposure counts. Independent validation via separate SAX/Expat parsing
and scan of WordNet index.sense; exact candidate counts and document,
sentence, instance totals, verify order-independent cohort, reject
mutants (duplicate ID, changed input hash, incomplete menu, overlap).
Six integrity gates: pin/terms/version, complete strict XML structure,
menu consistency, exposure audit, disjoint cohort, independent recount
and negative controls. Any gate failure prevents scoring and is recorded.
Budget 120s per download, 120s per local process, CPU and RSS recorded.
