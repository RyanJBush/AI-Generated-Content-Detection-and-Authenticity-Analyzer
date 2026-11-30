"""Exercise model imports in the same fresh interpreter as a real CLI launch."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.slow
def test_cold_cuda_cli_scores_constructed_input(tmp_path):
    root = Path(__file__).resolve().parents[1]
    output = tmp_path / "report.json"
    models = os.environ.get("LITMUS_TEST_MODELS", str(root / "models"))
    subprocess.run(
        [
            sys.executable, "-m", "litmus.cli", "analyze",
            str(root / "eval/inputs/r1b2/len512_00.txt"), "--device", "cuda",
            "--text-origin", "binoculars", "--models-dir", models, "-o", str(output),
        ],
        check=True, timeout=300,
    )
    report = json.loads(output.read_text())
    origin = report["segments"][0]["origin"][0]
    assert report["offline"]["subprocess_guard"] == "blocked"
    assert isinstance(origin["raw_score"], float)
    reference = json.loads((root / "eval/results/r1f/preflight_a.json").read_text())
    if origin["details"]["scoring_config_hash"] == reference["scoring_config_hash"]:
        assert origin["raw_score"] == reference["synthetic_result"]["stats"]["score"]
    else:
        assert origin["calibration"] is None
