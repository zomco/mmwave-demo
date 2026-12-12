"""Validate, compile and collect every catalog profile with one version."""

import argparse
from pathlib import Path
import subprocess
import sys

from release import ROOT, VERSION, catalog, collect, profiles


def build(version, output):
    if not VERSION.fullmatch(version):
        raise ValueError("Invalid version")
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True).strip():
        raise ValueError("Commit source changes before collecting reproducible build metadata")
    if output.exists() and any(output.iterdir()):
        raise ValueError(f"Output must be empty: {output}")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    subprocess.run([sys.executable, str(ROOT / "scripts/check_config.py"), "--version", version],
                   cwd=ROOT, check=True)
    for profile in profiles(catalog()):
        subprocess.run([sys.executable, "-m", "esphome", "-s", "firmware_version", version,
                        "compile", profile["config"]], cwd=ROOT, check=True)
        collect(profile["id"], version, commit, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts")
    args = parser.parse_args()
    build(args.version, args.output.resolve())
