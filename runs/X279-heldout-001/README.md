# X279: aborted at the prespecified sampling gate

The registered minimum of 200 distinct table IDs in each condition stratum
cannot be satisfied in the restricted WikiSQL scope. The no-condition
stratum has only **119 distinct tables**; equality has 4,079 and their union
4,098. Selection with the frozen procedure reached 119/300 and 300/300.
The assertion stopped evaluation before candidate scoring. No test accuracy,
candidate recall, gate verdict or model comparison was measured.

The fixed X61 lightweight specialist fit completed, and the locally generated
model hash is `1ca10b8e8d24aa3abf13140a58f5255b697ca0a7d11fc25af4a9d397e4d77f62`
(861,076 bytes). [Fit receipt](fit.json) contains training and calibration
metadata; this is not test evidence. Original preregistration and code are
preserved at published freeze `02ffbea74719195d97cc70b421fc57af2d599198`.

Separate prospectively registered follow-up: sample 100 distinct tables per
stratum with the same candidate ranking methods, no changes based on
candidate recall, and reuse the exact fitted artifact after checking its
hash. The smaller sample is a structural correction, not an outcome-based
exclusion. No paid computing, no energy measurement.
