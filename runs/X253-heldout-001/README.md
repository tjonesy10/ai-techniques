# X253: bound clarification helps numeric retrieval; strict source gates are still incomplete

[Protocol](../../docs/clarification-table-cell-protocol.md). PACIFIC official validation reused from X251/X252, new numeric outcome+year scope target. All1,982 turns processed by the same policies; 85 qualify for a narrow evaluable numeric table-span contract (single numeric gold, single explicit gold year, at least one matching raw cell). The model sees none of those current gold fields. Only11 of 130 temporal clarification turns qualify; other turns include arithmetic, text, multiple values and other unsupported tasks. This narrow exact match is not semantic row identity or full financial answer/scale verification.

| Policy | Correct value and year (of 85) | Wrong | Hold | Unsupported/unscored routes (of 1,897) |
|---|---:|---:|---:|---:|
| Whole history eager | 50 | 26 | 9 | 502 |
| Current only eager | 61 | 15 | 9 | 502 |
| Pending question+reply eager | **65** | 11 | 9 | 501 |
| Pending strict source/row guard | 53 | **3** | 29 | **127** |

On all85 eligible questions, pending beats current by4.71 points (76.47% vs71.76%). On 11 eligible temporal-pending turns specifically, pending recovers9/11 vs current5/11 and history7/11; strict6/11. Strict precision94.64% (53/56), coverage65.88% (56/85). It cuts wrong known proposals11→3, but loses12 correct known. **Crucially, another127 strict proposals fall outside the verified task contract.** They are not certified correct or necessarily incorrect in reality: the executor cannot establish applicability. Four strict correct proposals have duplicate equal numeric values in their source table, so value/explicit-year match alone does not identify row semantics. On all183 strict outputs, only53 are established correct under the narrow proxy. Do not use this gate to release answers autonomously.

5/5 gates: census, pending improvement, strict precision/coverage/known errors, independent outcome check, exact repeat. Separate raw-source parser and scorer verified 1,982 receipts/7,928 decisions, six changed receipts rejected, receipts byte-identical on repeat. Candidate in-memory process CPU .1421s, peak RSS19,096 KiB. Excludes data parsing/acquisition, receipt disk write and separate audit/repeat; no power measurement.

Next: explicitly gate applicability of a one-cell executor to reduce unsupported outputs, then address remaining missing semantic roles and repeated-value ambiguity. A typed year + row + column candidate can be computed cheaply, but authority remains separate. The dataset's author answer and scale are not validated accounting claims. Source [PACIFIC](https://aclanthology.org/2022.emnlp-main.469/); no raw source rows or receipts published.
