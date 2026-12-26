# X133: source-grounded dependency repair planning

Turn a real software-maintenance question into executable world-model work: given two required root versions, a Python version, and an existing finite lock inventory, propose the least-disruptive compatible replacement and cite the exact source metadata. This is a read-only planning tool, not a package installer, vulnerability scanner, or complete package resolver.

## Frozen source and cases

Use PyPI version-specific JSON from https://pypi.org/pypi/{name}/{version}/json and the lexicographically first non-yanked wheel's PEP 658 metadata endpoint (wheel URL plus .metadata). No package is installed or executed. Pin SHA-256 of both responses, identity, file name and URL. Compare active Requires-Dist and Requires-Python against the wheel metadata independently. Source mismatch, unsupported active dependency, unavailable bytes or malformed metadata must hold the analysis rather than invent a repair. No extras, URLs, prereleases, platform wheel matching, hashes of installation artifacts, security, actual execution or transitive dependencies outside the catalog. Declared metadata is not a guarantee software works.

Fixed finite catalog (not asserted newest or comprehensive):
- requests: 2.27.1, 2.31.0, 2.32.5
- httpx: 0.24.1, 0.27.2, 0.28.1
- urllib3: 1.26.18, 2.0.7, 2.2.3
- charset-normalizer: 2.0.12, 2.1.1, 3.3.2
- idna: 2.10, 3.4, 3.10
- certifi: 2023.7.22, 2025.8.3
- httpcore: 0.17.3, 1.0.5, 1.0.9
- h11: 0.14.0, 0.16.0
- anyio: 3.7.1, 4.4.0, 4.8.0
- sniffio: 1.3.0, 1.3.1
- exceptiongroup: 1.2.2
- typing-extensions: 4.12.2

All packages are included in the inventory, even if not required by roots. Evaluate Linux CPython 3.10.0, 3.11.0, 3.12.0 with full explicit marker environment and empty extra. All 9 root target pairs with 8 seeded inventories (random.Random(133), sorted package names and fixed versions in listed order): 216 goals. Inventories are synthetic and not necessarily currently compatible. Objective: fewest altered package versions (including roots); ties prefer lexicographically smallest tuple of version ranks in sorted package-name order. A no-repair result only means no solution in the frozen catalog. Compare root-only plan, newest-inventory plan with fixed roots, full independent exhaustive enumeration, and constraint-propagating branch and bound. A plan is an advisory draft with source hashes, goal, changes and verification; no external action.

## Independent verification and gates

Candidate reads JSON; independent evaluator reads wheel metadata via email parser, uses packaging specifier/marker library separately and enumerates the full product subject to root pins. Shared common dependency grammar is a limitation. Check all goals for identical exact best assignment/cost or catalog-unsatisfiable state; check each selected source hash and each active edge. Enumerate once per Python version / root pair for independent reusable valid sets, count assignments and amortized time including setup. Compare baseline valid outcome/changes, candidate search operations, wall time including parsing, repeat deterministic non-timing outputs; report setup and verifier separately. Corrupt/missing API or wheel source, swapped package identity, incorrect goal version, forged source hash and invalid plan must fail closed. No source instructions executed. Gates: all 216 goals match independent optimization; every proposed plan is valid and source-linked; at least one baseline invalid or more disruptive; all controls rejected; candidate <=50% of independent full-product assignment checks, report time separately with no speed guarantee. Local CPU only, <=180s per run and <=1GiB. If source missing/unsupported, preserve failure without changing catalog or cases.
