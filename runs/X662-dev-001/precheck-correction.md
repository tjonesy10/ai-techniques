Initial X662 execution completed actual tokenizer precheck (exit 0);
Python failed decoding unrelated non-UTF-8 model metadata at byte 4214.
No inference or answer logits ran. Repair reads the log as bytes and
strictly ASCII decodes only the precheck records; malformed or duplicate
markers fail closed. No prompt, options, model, metric, budget or
threshold changed. Re-run the full precheck before inference. Initial
process receipt retained; additional regression for non-UTF8 metadata.
