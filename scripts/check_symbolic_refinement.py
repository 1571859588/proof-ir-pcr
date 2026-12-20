#!/usr/bin/env python3
from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
YOSYS_IMAGE = "hdlc/yosys"
MARKER = "PCR_SYMBOLIC_REFINEMENT_PASS"


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: check_symbolic_refinement.py MITER.v")
        return 2
    miter = Path(sys.argv[1]).resolve()
    if not miter.is_file() or ROOT not in miter.parents:
        print("miter must be a file inside the repository")
        return 2
    relative_miter = miter.relative_to(ROOT)
    yosys_script = (
        f"read_verilog {relative_miter}; "
        "prep -top pcr_projection_refinement_miter; "
        "sat -prove init_violation 0 -verify; "
        "sat -prove step_violation 0 -verify; "
        "sat -prove bad_violation 0 -verify; "
        "sat -prove violation 0 -verify"
    )
    command = [
        "docker",
        "run",
        "--rm",
        "-v",
        f"{ROOT}:/work",
        "-w",
        "/work",
        YOSYS_IMAGE,
        "yosys",
        "-Q",
        "-p",
        yosys_script,
    ]
    result = subprocess.run(
        command,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )
    if result.stdout.strip():
        print(result.stdout.strip())
    if result.returncode == 0:
        print(MARKER)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
