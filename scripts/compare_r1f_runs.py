"""Compare two frozen R1-F development runs row by row (development data only).

Reads only committed development score files and calibration artifacts. It
never opens test-split data. Usage:

    python scripts/compare_r1f_runs.py \
        --reference eval/results/r1f/primary \
        --reference-artifact calibrations/r1f_<hash>_alpha005.json \
        --candidate eval/results/r1f/cu126 \
        --candidate-artifact eval/calibrations-pending/r1f_<hash>_alpha005.json \
        -o eval/results/r1f/cu126/historical_comparison.json
"""

import argparse
import collections
import hashlib
import json
import pathlib


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_scores(run_dir):
    rows = {}
    for line in (run_dir / "scores.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row.get("split") != "dev":
            raise SystemExit("non-development row in " + str(run_dir))
        rows[row["id"]] = row
    return rows


def flags(rows, threshold_c):
    # transform negate_raw, comparison '>': flagged when -score > threshold_c
    return {
        key: row["status"] == "valid" and -row["stats"]["score"] > threshold_c
        for key, row in rows.items()
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=pathlib.Path, required=True)
    parser.add_argument("--reference-artifact", type=pathlib.Path, required=True)
    parser.add_argument("--candidate", type=pathlib.Path, required=True)
    parser.add_argument("--candidate-artifact", type=pathlib.Path, required=True)
    parser.add_argument("-o", "--output", type=pathlib.Path, required=True)
    args = parser.parse_args(argv)

    ref, cand = load_scores(args.reference), load_scores(args.candidate)
    if set(ref) != set(cand):
        raise SystemExit("row identity mismatch")
    for key in ref:
        for field in ("raw_text_sha256", "scored_window_sha256", "role"):
            if ref[key][field] != cand[key][field]:
                raise SystemExit("input mismatch for " + key + ": " + field)

    ref_art = json.loads(args.reference_artifact.read_text(encoding="utf-8"))["payload"]
    cand_art = json.loads(args.candidate_artifact.read_text(encoding="utf-8"))["payload"]
    deltas = [
        abs(ref[k]["stats"]["score"] - cand[k]["stats"]["score"]) for k in sorted(ref)
    ]
    ref_flags = flags(ref, ref_art["threshold_c"])
    cand_flags = flags(cand, cand_art["threshold_c"])
    disagreements = sorted(k for k in ref if ref_flags[k] != cand_flags[k])
    by_role = lambda fl, rows: dict(
        sorted(collections.Counter(rows[k]["role"] for k in rows if fl[k]).items())
    )
    result = {
        "schema_version": "r1f-run-comparison-v1",
        "scope": "development split only; no test-split data read",
        "reference": {
            "scores_sha256": sha(args.reference / "scores.jsonl"),
            "artifact_file_sha256": sha(args.reference_artifact),
            "scoring_config_hash": ref_art["scoring_config_hash"],
            "threshold_c": ref_art["threshold_c"],
            "flagged_by_role": by_role(ref_flags, ref),
        },
        "candidate": {
            "scores_sha256": sha(args.candidate / "scores.jsonl"),
            "artifact_file_sha256": sha(args.candidate_artifact),
            "scoring_config_hash": cand_art["scoring_config_hash"],
            "threshold_c": cand_art["threshold_c"],
            "flagged_by_role": by_role(cand_flags, cand),
        },
        "rows": len(ref),
        "rows_with_identical_score": sum(1 for d in deltas if d == 0.0),
        "max_abs_score_delta": max(deltas),
        "mean_abs_score_delta": sum(deltas) / len(deltas),
        "threshold_delta": cand_art["threshold_c"] - ref_art["threshold_c"],
        "flag_disagreements": len(disagreements),
        "flag_disagreement_ids": disagreements,
        "held_out_performance_established": False,
    }
    args.output.write_text(
        json.dumps(result, indent=1, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps({k: result[k] for k in (
        "rows", "rows_with_identical_score", "max_abs_score_delta",
        "flag_disagreements")}))


if __name__ == "__main__":
    main()
