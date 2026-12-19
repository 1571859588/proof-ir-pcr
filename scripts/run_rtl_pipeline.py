#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RTL = ROOT / "examples/rtl/simple_safe_counter.v"
ARTIFACT_ROOT = ROOT / "artifacts/rtl-pipeline"
YOSYS_IMAGE = "hdlc/yosys"
RIC3_IMAGE = "gipsyh/ric3:1.6"
CERTIFAIGER = ROOT / "external/certifaiger/bin/certifaiger"

sys.path.insert(0, str(ROOT / "src"))

from pcr_kernel.aiger import write_pcr_graph
from pcr_kernel.checker import verify_graph
from pcr_kernel.loader import graph_from_dict


def run(command: list[str], log_path: Path) -> tuple[int, str]:
    with log_path.open("w", encoding="utf-8") as stream:
        process = subprocess.run(
            command,
            cwd=ROOT,
            stdout=stream,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
        )
    return process.returncode, log_path.read_text(encoding="utf-8")


def docker_mount(command: list[str]) -> list[str]:
    return [
        "docker",
        "run",
        "--rm",
        "-v",
        f"{ROOT}:/work",
        "-w",
        "/work",
        *command,
    ]


def main() -> int:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = ARTIFACT_ROOT / timestamp
    run_dir.mkdir(parents=True, exist_ok=False)
    aig = run_dir / "simple_safe_counter.aig"
    witness = run_dir / "simple_safe_counter.aag"
    yosys_log = run_dir / "yosys.log"
    ric3_log = run_dir / "ric3.log"
    certifaiger_log = run_dir / "certifaiger.log"
    pcr_graph = run_dir / "pcr_graph.json"
    pcr_log = run_dir / "pcr_check.json"

    yosys_command = docker_mount(
        [
            YOSYS_IMAGE,
            "yosys",
            "-Q",
            "-p",
            "read_verilog examples/rtl/simple_safe_counter.v; "
            "hierarchy -top simple_safe_counter; "
            "proc; opt; memory; opt; techmap; opt; flatten; "
            "dfflegalize -cell $_DFF_P_ 01; aigmap; "
            f"write_aiger -symbols {aig.relative_to(ROOT)}",
        ]
    )
    yosys_code, _ = run(yosys_command, yosys_log)

    ric3_command = docker_mount(
        [
            RIC3_IMAGE,
            "check",
            str(aig.relative_to(ROOT)),
            "--cert",
            str(witness.relative_to(ROOT)),
            "ic3",
        ]
    )
    ric3_code, ric3_output = run(ric3_command, ric3_log)

    if witness.is_file():
        certifaiger_command = [
            str(CERTIFAIGER),
            str(aig),
            str(witness),
        ]
        certifaiger_code, _ = run(certifaiger_command, certifaiger_log)
    else:
        certifaiger_code = 1

    pcr_code = 1
    if witness.is_file():
        write_pcr_graph(aig, witness, pcr_graph)
        with pcr_graph.open(encoding="utf-8") as stream:
            graph_data = json.load(stream)
        graph = graph_from_dict(graph_data, run_dir)
        verdict = verify_graph(graph)
        pcr_log.write_text(
            json.dumps(verdict.to_dict(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        pcr_code = 0 if verdict.accepted else 1

    passed = (
        yosys_code == 0
        and aig.is_file()
        and ric3_code == 0
        and "UNSAT" in ric3_output
        and certifaiger_code == 0
        and pcr_code == 0
    )
    manifest = {
        "timestamp": timestamp,
        "rtl": str(RTL.relative_to(ROOT)),
        "aiger": str(aig.relative_to(ROOT)),
        "witness": str(witness.relative_to(ROOT)),
        "yosys_return_code": yosys_code,
        "ric3_return_code": ric3_code,
        "certifaiger_return_code": certifaiger_code,
        "pcr_graph": str(pcr_graph.relative_to(ROOT)),
        "pcr_return_code": pcr_code,
        "passed": passed,
    }
    manifest_path = run_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"{'PASS' if passed else 'FAIL'} RTL pipeline: {manifest_path}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
