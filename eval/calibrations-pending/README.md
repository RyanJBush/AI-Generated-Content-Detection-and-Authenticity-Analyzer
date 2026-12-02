# Pending calibration artifacts

Files here are frozen development calibrations that are **not applied** by
Litmus. `find_calibration` reads only `calibrations/`, so a profile whose
artifact sits here reports raw scores with an inconclusive origin result.

| Artifact | Profile | Freeze | Status |
|---|---|---|---|
| `r1f_66790b4d…_alpha005.json` | CUDA 12.6 candidate (torch 2.14.1, transformers 5.24.1) | [`eval/freezes/r1f_cu126_freeze.json`](../freezes/r1f_cu126_freeze.json) | Development calibration frozen; no held-out (R1-G) evaluation |

Promote an artifact by moving it, unchanged, into `calibrations/` only after
a separately approved held-out evaluation of that profile. The freeze binds
the file by SHA-256, so the move does not change the evidence.
