# Runtime audit and GPU comparison, 2026-11-30

The model-free Windows demo installed cleanly on Python 3.13.7. OSV returned zero records for its 11 runtime packages and its installer. The calibrated CUDA profile still has advisory matches, so issue #1 remains open.

## Scope and execution paths

The new scanner walks installed distribution metadata from the two declared core requirements. The frozen model profile uses the original torch and transformers pins from requirements.lock. The updated profile uses the current project model extra. Both resolve dependency markers on the running platform and include the installed pip separately. It submits only public package names and versions. It strips the local CUDA suffix for PyPI matching and records both versions. Development-only tools are outside this inventory. Native libraries and driver advisories need a separate assessment.

| Dated installation | Packages including pip | Returned OSV records |
|---|---:|---:|
| Fresh demo wheel | 12 | 0 |
| Frozen optional model runtime | 32 | 60 |
| Updated Windows CUDA runtime | 50 | 0 |

All 60 IDs map to 46 rows in the [per-advisory classification](dependency-triage-2026-11-02.md). The additional torch GHSA is an alias of the existing checkpoint-loading finding. See the [live OSV record](https://api.osv.dev/v1/vulns/GHSA-63cw-57p8-fm3p). Scope by package:

- The 12 filelock records apply to 3.32.3. The setup downloader uses huggingface_hub's lock wrapper. Platform and local-filesystem preconditions vary across the mapped rows. The demo environment does not install filelock.
- The 25 torch and 11 transformers records apply to the optional text-origin environment. Litmus calls local-only Qwen loading and eager inference on safetensors weights. The model-loader advisory remains relevant to asset integrity. Trainer, generation, JIT compilation and pickle checkpoint loading are outside the inspected application calls.
- The 12 pip records apply to the original environment's 25.2 installer. The updated historical setup instructions bootstrap pip 26.3 in a separate venv before installing the archived lock. Runtime inference does not use pip.

These counts describe Python package version matches on this date. Both inventories retain individual IDs in [the evidence directory](../../eval/results/runtime-audit-v1/).

## Scientific comparison

The reference host used Windows, RTX 4060 Laptop GPU, driver 572.60 and torch 2.6.0+cu124. All 20 model and tokenizer files matched the two committed revision manifests. A fresh Python process originally stopped at torch's first Windows platform query because CPython tried to spawn a subprocess within the per-input guard. The scorer package now caches that standard-library query before guarded analysis begins.

On the constructed 512-token preflight fixture the cold CLI reproduced score 1.0038838386535645, both component statistics and the entire frozen profile exactly. The read-only verifier independently reconstructed the saved metrics from scores and draws for 3,361 rows in 675 source groups. Its metrics SHA-256 was `78e84cae8044d8bfec88c859fbfb245eb070d725e1a090d1d8691106330d02e5`. The original held-out clean-text AUROC remains 0.80358. No held-out texts were opened or rescored. See [the predeclared protocol](../../eval/results/runtime-audit-v1/protocol.md) and [comparison receipt](../../eval/results/runtime-audit-v1/comparison.json).

## Updated model dependencies

The optional model extra now selects torch 2.14.1, transformers 5.24.1 and filelock 4.3.2. The [Windows wheel lock](../../requirements-windows-cu126.txt) pins SHA-256 for all 49 runtime distributions including the official CUDA 12.6 torch wheel. The audit adds pip 26.3 to that inventory. On this driver's RTX 4060, the patched stack loaded the same Qwen revisions. It produced 1.003883719444275 on the constructed fixture, a difference of −0.00000011920928955078125 from the reference. Its different profile hash correctly produced an inconclusive result with no calibrated threshold applied.

The [candidate receipt](../../eval/results/runtime-audit-v1/candidate.json) records zero OSV matches among 50 installed distributions. The calibrated CUDA 12.4 path still has findings. Calibrated use of the updated profile requires a separately frozen development/calibration protocol and a fresh final evaluation. The R1 metrics above continue to describe the historical profile.

### CUDA 12.6 development calibration (frozen, not applied)

The R1-F development protocol was rerun on the candidate profile at implementation commit `8e32329`. Both preflights matched configuration hash `66790b4d…`. All 1,484 development rows scored with zero failures, and the repeat audit and verification passed. The freeze reassembled byte-identically ([freeze](../../eval/freezes/r1f_cu126_freeze.json), [run](../../eval/results/r1f/cu126/)). No test-split text was read.

| Measure (development split) | Historical CUDA 12.4 | CUDA 12.6 candidate |
|---|---|---|
| Threshold `threshold_c` | −0.9272342324256897 | −0.9272342920303345 |
| Human rows above threshold | 14 / 298 (0.0470) | 14 / 298 (0.0470) |
| Flagged attack / machine rows | 526 / 195 | 526 / 195 |

The [row comparison](../../eval/results/r1f/cu126/historical_comparison.json) found 0 flag disagreements across 1,484 rows. The largest absolute score difference was 8.94e-7, and 278 rows were identical. Produce it with `scripts/compare_r1f_runs.py`.

The freeze records `historical_transfer_compliance_proven: false`, and no held-out evaluation of this profile exists. The artifact is therefore stored in [`eval/calibrations-pending/`](../../eval/calibrations-pending/README.md), which Litmus does not read. The candidate keeps reporting inconclusive origin results until a separately approved R1-G evaluation promotes it.

## Reproduction

Use an LF checkout with full Git history and the setup instructions in [INSTALL.md](../../INSTALL.md). Save output in a fresh directory. From the repository root, in the environment being tested:

```powershell
python scripts/audit_runtime.py demo demo-audit.json
# In the frozen research environment:
python scripts/audit_runtime.py frozen model-audit.json
$env:PYTHONPATH = (Resolve-Path src).Path
python scripts/verify_r1_release.py --metrics
python -m litmus.cli analyze eval/inputs/r1b2/len512_00.txt --device cuda --models-dir models --text-origin binoculars -o constructed.json
python -m pytest -m slow tests/test_cold_origin_cli.py
python -m pytest -q
```

The model-free suite leaves out the same four torch-dependent test modules as the historical audit. `tests/conftest.py` skips them automatically when torch is not installed and names them in the pytest header, so plain `pytest` works in a core-only environment. `requirements-model-free.txt` hash-pins the verified model-free closure (runtime plus pytest); hosted CI installs from it after installing the hash-pinned pip 26.3 from `requirements-pip.txt`:

```powershell
python -m pip install --require-hashes --only-binary=:all: -r requirements-pip.txt
python -m pip install -r requirements-model-free.txt
python -m pip install --no-deps -e .
python -m pytest -q
```

The clean wheel also produced CLI reports for the constructed quality-text and signed-image fixtures. The pinned environment passed 885 default tests, and the new cold CUDA regression test passed separately. The clean selected suite passed 752 tests. The updated CUDA candidate also passed all 885 default tests and the cold-process GPU test after an editable install. Its initial four isolated-import failures occurred when the package had only been placed on PYTHONPATH. Query the updated model environment with `python scripts/audit_runtime.py candidate candidate-audit.json`.
