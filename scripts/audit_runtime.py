"""Query OSV for installed distributions reachable from Litmus's declared requirements."""

import argparse
import json
import platform
import tomllib
import urllib.request
from datetime import UTC, datetime
from importlib.metadata import distribution
from pathlib import Path

# pip is present in the documented installation. Its requirement parser handles
# platform markers and dependency extras without installing an audit tool.
from pip._vendor.packaging.requirements import Requirement
from pip._vendor.packaging.utils import canonicalize_name

OSV = "https://api.osv.dev/v1/querybatch"
ROOT = Path(__file__).resolve().parents[1]


def installed_closure(requirements):
    found = {}
    visited = set()
    pending = [Requirement(item) for item in requirements]
    while pending:
        req = pending.pop()
        name = canonicalize_name(req.name)
        extras = tuple(sorted(req.extras))
        if (name, extras) in visited:
            continue
        visited.add((name, extras))
        dist = distribution(name)
        if req.specifier and not req.specifier.contains(dist.version, prereleases=True):
            raise ValueError(f"{name} {dist.version} does not satisfy {req}")
        found[name] = dist.version
        for item in dist.requires or ():
            child = Requirement(item)
            if not child.marker or any(
                child.marker.evaluate({"extra": extra}) for extra in ("", *extras)
            ):
                pending.append(child)
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=["demo", "frozen", "candidate"])
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    core = installed_closure(project["dependencies"])
    model = {}
    if args.profile == "frozen":
        model_pins = (ROOT / "requirements.lock").read_text().splitlines()
        model = installed_closure([
            line.partition("#")[0].strip() for line in model_pins
            if line.startswith(("torch==", "transformers=="))
        ])
    elif args.profile == "candidate":
        model = installed_closure(project["optional-dependencies"]["models"])
    installer = {"pip": distribution("pip").version}
    packages = [
        {
            "name": name,
            "installed": version,
            "queried": version.partition("+")[0],
            "path": "demo and models" if name in core else (
                "installer" if name in installer else "optional models"
            ),
        }
        for name, version in sorted((model | core | installer).items())
    ]
    queries = [
        {"package": {"name": p["name"], "ecosystem": "PyPI"}, "version": p["queried"]}
        for p in packages
    ]
    request = urllib.request.Request(
        OSV, data=json.dumps({"queries": queries}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        results = json.load(response)["results"]
    for package, result in zip(packages, results, strict=True):
        if result.get("next_page_token"):
            raise ValueError("incomplete OSV results")
        package["matches"] = sorted(v["id"] for v in result.get("vulns", []))
    receipt = {
        "profile": args.profile, "retrieved_utc": datetime.now(UTC).isoformat(),
        "source": OSV, "python": platform.python_version(), "platform": platform.system(),
        "packages": packages,
    }
    args.output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
