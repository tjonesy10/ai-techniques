"""Fixed paired development tasks. No model-generated data or external benchmark."""
BASE = (
 ("Bob isn't cold. Bob is red, if Bob is not cold $query$ Bob is red.","true"),
 ("Anne is cold. Whenever Anne is cold, Anne is not red $query$ Anne is red.","false"),
 ("Dave is cold $query$ Dave is red.","unknown"),
 ("Fiona is green. If someone is green then they are quiet $query$ Fiona is quiet.","true"),
)
CASES = ("clean","irrelevant_note","invented_same_label","wrong_label","wrong_proof",
         "source_change","same_value_revision","aba","cancel","renew","pipeline",
         "unsupported_current","reissued","unknown_job")
# Separate scope includes trusted issuance, exact source, revision, goal epoch, and pipeline.
EXPECTED = {"clean","irrelevant_note","reissued"}
