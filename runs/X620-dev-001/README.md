# X620 — source identity passed; structural admission held

[Protocol](../../docs/order-log-source-admission.md) frozen in `c91e7798ba8b5d4ab6c324ea705d1ffe73179495` before source download. [Aggregate receipt](receipt.json).

The official Zenodo CSV was downloaded once and matches all 6,127,876 bytes and published MD5. SHA256 is recorded. The observed header matches the predeclared four bindings; the strict census stopped with a ValueError before returning aggregate counts. Under the frozen gate the identity passes and the remaining five gates stay false (not evaluated to completion). The implementation deliberately suppresses source content in exceptions, so the exact reason for the row-level failure is not yet known. Do not infer that the publisher's counts or timestamps are wrong. No rows, keys, labels or predictions published; no case/time partition or scoring. The synthetic source remains on HOLD.

The observed header is consistent with the documented schema: case, activity, start time, end time, resource, product, prod-price, quantity, address. Only the first four were used in the census; other columns were not interpreted.

Measured: 0.391 CPU s, 7.420 wall s, 78,572 KiB peak RSS; same-author four synthetic unit tests passed. Actual source replay did not occur because the first census failed. No power measurement.

Next preregister a **diagnostic-only** classification of row errors: blank case, unrecognized activity, row width, start/end timestamp syntax, mixed timezone awareness, reversed interval, malformed CSV; output only counts and timestamp grammar categories, never raw values. Re-open only this pinned source. Require a separate frozen change for any alternate timestamp grammar or allowed transformation; do not retrospectively turn this run into success. The BPI19 assessment remains untouched.
