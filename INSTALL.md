# Install and run Litmus R1

Litmus is a single-user local application. Start with Windows and Python 3.13
(the verified environment); other platforms and hardware are not certified.
Git is needed to clone the repository and verify the historical evidence.

## Basic installation: no model weights required

In PowerShell, from the directory where you keep projects:

```powershell
git clone https://github.com/RyanJBush/AI-Generated-Content-Detection-and-Authenticity-Analyzer.git litmus
cd litmus
py -3.13 -m venv .venv-ui
.venv-ui\Scripts\python.exe -m pip install --only-binary=:all: pip==26.2.2
.venv-ui\Scripts\python.exe -m pip install .
.venv-ui\Scripts\python.exe -m litmus.local_ui
```

Use a new `.venv-ui` for this model-free demo; preserve the frozen research
`.venv`. For a hash-locked install of the same closure (plus pytest), run
`pip install --require-hashes --only-binary=:all: -r requirements-pip.txt`,
then `pip install -r requirements-model-free.txt` and `pip install --no-deps .`
instead of the plain `pip install .`; hosted CI uses this lock. The isolated demo and pip 26.2.2 were checked on 2026-11-02. Its 12
third-party packages returned no OSV advisory matches that day; this does not
clear the optional model stack. See [verification](docs/ISSUE-VERIFICATION.md).

The repository is public; no GitHub account is needed to clone it. Installation
downloads the declared package dependencies from the configured package index.
Open http://127.0.0.1:8765. Upload `tests/fixtures/inputs/quality.txt`, enable
content observations, and analyze. Download JSON to retain the report. Image
credentials also work without language-model weights; try the constructed
`tests/fixtures/c2pa/active_ai_declared.jpg` with C2PA enabled. Its signer trust
is unknown under the intentionally empty production anchor list.

All analysis options initially remain off. Leave text origin off until the model
setup below is complete. A missing model or unsupported input is not evidence
that content is human-made. Ctrl+C stops the server and waits for active work.
Use `--port 8767` if 8765 is occupied. Never expose the service through a public
proxy. Double-click `Start-Litmus-Demo.cmd` for this model-free environment.
`Start-Litmus.cmd` uses the separate research `.venv`.

## Optional text-origin setup

### Updated GPU candidate (uncalibrated)

On Windows AMD64 with CPython 3.13, install the hash-pinned CUDA 12.6
candidate wheels in a new environment. This profile can report raw scores.
The historical decision threshold is unavailable because the runtime identity
changed. The tested PyTorch wheel is about 2.6 GB.
A development-only calibration for this profile is frozen in
`eval/calibrations-pending/` and is not applied; see
`docs/security/runtime-audit-v1.md`.

```powershell
py -3.13 -m venv .venv-updated
.venv-updated\Scripts\python.exe -m pip install --only-binary=:all: pip==26.3
.venv-updated\Scripts\python.exe -m pip install -r requirements-windows-cu126.txt
.venv-updated\Scripts\python.exe -m pip install --no-deps -e .
.venv-updated\Scripts\python.exe -m pip check
.venv-updated\Scripts\python.exe -m litmus.cli analyze eval/inputs/r1b2/len512_00.txt --models-dir models --text-origin binoculars --device cuda
```

Use local model files matching the manifest; the setup section below covers
acquisition. See [compatibility results and remaining gate](docs/security/runtime-audit-v1.md).
The model extra selects the updated libraries. On Windows, use the wheel lock above
to select the CUDA build. The original requirements.lock remains available for
calibrated historical reproduction.

### Calibrated historical reproduction

The accepted profile uses an NVIDIA GeForce RTX 4060 Laptop GPU, NVIDIA driver
572.60, PyTorch 2.6.0+cu124, Windows, and the pinned model/tokenizer revisions.
The full exact profile is recorded in `eval/freezes/r1f_freeze.json`. CPU
fallback is not supported. Matching only the GPU name is not enough to apply
the accepted calibration; Litmus checks the complete scoring configuration.

For historical reproduction, start with an empty virtual environment. Upgrade its
installer before resolving the frozen packages. The research dependency lock
retains the accepted numerical environment and still has advisory matches.

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install --only-binary=:all: pip==26.3
.venv\Scripts\python.exe -m pip install -r requirements.lock
.venv\Scripts\python.exe -m pip install --no-deps -e .
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe scripts\download_models.py
```

The model setup command downloads the two pinned Qwen models and verifies
their weight hashes. Model licenses apply separately. It writes
`models.manifest.json`; retain the committed original and inspect any diff
before proceeding. This command is for a new user's setup, not a prerequisite
to republish an already provisioned checkout. The publication verification
used existing local weights and made no model or dataset downloads.

Restart the UI after setup. The synthetic fixture
`eval/inputs/r1b2/len512_00.txt` can exercise text origin. Calibration flags
require an exact match to the accepted configuration. A different machine may
produce an uncalibrated/inconclusive result; this release does not authorize
recalibration or reuse of the held-out evaluation texts.

## Verify the installation

```powershell
.venv\Scripts\python.exe -m litmus.cli analyze tests/fixtures/inputs/quality.txt --quality on
.venv\Scripts\python.exe -m litmus.cli analyze tests/fixtures/c2pa/active_ai_declared.jpg --c2pa on
```

The CLI prints JSON. Origin evidence and quality observations remain separate.
To verify the saved scientific record from a full Git clone, without models or
raw dataset texts, clone with line-ending conversion off. The verifier hashes
source and evidence bytes; Git for Windows' default `core.autocrlf=true`
rewrites some files to CRLF and makes it report `source_or_evidence_changed`.

```powershell
git clone -c core.autocrlf=false https://github.com/RyanJBush/AI-Generated-Content-Detection-and-Authenticity-Analyzer.git litmus-verify
```

From that clone, with an editable install (as above) or `$env:PYTHONPATH = "src"`:

```powershell
.venv\Scripts\python.exe scripts\verify_r1_release.py --metrics
```

A regular `pip install .` resolves evidence paths inside the environment instead.

Do not use the retired evaluation scoring/recovery commands. A source ZIP lacks
the Git history needed by the scientific verifier. The dataset and weights are
deliberately absent from GitHub. See README for scientific limitations.

## What has actually been verified

The publication checks use a fresh source snapshot and an isolated installation
of its newly built wheel, with existing pinned dependencies supplied locally.
They verify package imports, UI upload/poll/report, content observations and
the default image report. Dependency downloads on a new machine have not been
tested. Synthetic CUDA reuse and native C2PA were checked through the real HTTP
interface on the accepted local machine, not on alternate hardware.
