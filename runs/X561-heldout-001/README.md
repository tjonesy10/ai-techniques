# X561: version-bound two-source acquisition — aborted

[Frozen protocol](../../docs/cldr-source-closure-protocol.md)
and implementation published at 49b1816709551a4fb40356e6e33f11f0e1a2e23a
before fetching files. All ten pinned CLDR files downloaded (URLs,
byte sizes and SHA256 in acquisition.log). The direct arm failed
before completing a release sweep. No completed scored replay or
independent audit, no accepted count or efficiency claim.

The precondition required the release identity inside both payloads.
CLDR 43–45 English identities contain version; 46–47 contain language
but omit the version member, while the supplemental files retain
release metadata. The exception (KeyError) is preserved in run-a.log.
This is an actual source-interface migration, not a wrong arithmetic
result. Failing closed is preferable to silently accepting a missing
authority field. All six gates unestablished; hold adoption.

Next: use externally pinned commit/path Git blob identities in addition
to the embedded version where available. Do not simply remove the
version check or silently rewrite X561. Reusing these already opened
sources for repair is development, not a pristine held-out result.
