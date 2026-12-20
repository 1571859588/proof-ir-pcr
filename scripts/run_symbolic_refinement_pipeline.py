#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ROOT = ROOT / "artifacts" / "symbolic-refinement"
CONCRETE_RTL = ROOT / "examples/rtl/pcr_projection_concrete.v"
ABSTRACT_RTL = ROOT / "examples/rtl/pcr_projection_abstract.v"
MITER = ROOT / "examples/rtl/pcr_projection_refinement_miter.v"
YOSYS_IMAGE = "hdlc/yosys"
RIC3_IMAGE = "gipsyh/ric3:1.6"
CERTIFAIGER = ROOT / "external/certifaiger/bin/certifaiger"

sys.path.insert(0, str(ROOT / "src"))

from pcr_kernel.aiger import file_sha256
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


def docker_command(image: str, command: list[str]) -> list[str]:
    return [
        "docker",
        "run",
        "--rm",
        "-v",
        f"{ROOT}:/work",
        "-w",
        "/work",
        image,
        *command,
    ]


def yosys_command(rtl: Path, top: str, output: Path) -> list[str]:
    script = (
        f"read_verilog {rtl.relative_to(ROOT)}; "
        f"hierarchy -top {top}; "
        "proc; opt; memory; opt; techmap; opt; flatten; "
        "dfflegalize -cell $_DFF_P_ 01; aigmap; "
        f"write_aiger -symbols {output.relative_to(ROOT)}"
    )
    return docker_command(YOSYS_IMAGE, ["yosys", "-Q", "-p", script])


def build_graph(
    concrete: Path,
    abstract: Path,
    witness: Path,
    miter: Path,
    output: Path,
) -> dict[str, object]:
    concrete_hash = file_sha256(concrete)
    abstract_hash = file_sha256(abstract)
    miter_hash = file_sha256(miter)
    return {
        "models": {
            concrete_hash: {
                "format": "aiger",
                "path": str(concrete.relative_to(output.parent)),
                "sha256": concrete_hash,
            },
            abstract_hash: {
                "format": "aiger",
                "path": str(abstract.relative_to(output.parent)),
                "sha256": abstract_hash,
            },
        },
        "root": "symbolic_refinement",
        "nodes": {
            "symbolic_refinement": {
                "rule": "SIMULATION_SYMBOLIC",
                "obligation": {
                    "model": concrete_hash,
                    "property": "aiger:bad",
                    "assumptions": [],
                    "depth": {"kind": "U"},
                },
                "children": ["abstract_leaf"],
                "refinement": {
                    "source_model": concrete_hash,
                    "target_model": abstract_hash,
                    "pairs": [],
                },
                "symbolic_evidence": {
                    "format": "yosys-sat-refinement",
                    "miter_path": str(miter.relative_to(output.parent)),
                    "miter_sha256": miter_hash,
                    "source_model_sha256": concrete_hash,
                    "target_model_sha256": abstract_hash,
                },
            },
            "abstract_leaf": {
                "rule": "LEAF_AIGER",
                "obligation": {
                    "model": abstract_hash,
                    "property": "aiger:bad",
                    "assumptions": [],
                    "depth": {"kind": "U"},
                },
                "children": [],
                "evidence": {
                    "format": "certifaiger",
                    "model_path": str(abstract.relative_to(output.parent)),
                    "witness_path": str(witness.relative_to(output.parent)),
                    "model_sha256": abstract_hash,
                    "witness_sha256": file_sha256(witness),
                },
            },
        },
    }


def main() -> int:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = ARTIFACT_ROOT / timestamp
    run_dir.mkdir(parents=True, exist_ok=False)
    concrete = run_dir / "concrete.aig"
    abstract = run_dir / "abstract.aig"
    witness = run_dir / "abstract.aag"
    miter_copy = run_dir / "refinement_miter.v"
    miter_copy.write_bytes(MITER.read_bytes())
    yosys_concrete_log = run_dir / "yosys_concrete.log"
    yosys_abstract_log = run_dir / "yosys_abstract.log"
    ric3_log = run_dir / "ric3.log"
    certifaiger_log = run_dir / "certifaiger.log"
    symbolic_log = run_dir / "symbolic_refinement.log"
    moore_log = run_dir / "moore_check.log"
    pcr_log = run_dir / "pcr_check.json"
    graph_path = run_dir / "pcr_graph.json"

    concrete_code, _ = run(
        yosys_command(CONCRETE_RTL, "pcr_projection_concrete", concrete),
        yosys_concrete_log,
    )
    abstract_code, _ = run(
        yosys_command(ABSTRACT_RTL, "pcr_projection_abstract", abstract),
        yosys_abstract_log,
    )
    ric3_code, ric3_output = run(
        docker_command(
            RIC3_IMAGE,
            [
                "check",
                str(abstract.relative_to(ROOT)),
                "--cert",
                str(witness.relative_to(ROOT)),
                "ic3",
            ],
        ),
        ric3_log,
    )
    if witness.is_file():
        certifaiger_code, _ = run(
            [str(CERTIFAIGER), str(abstract), str(witness)],
            certifaiger_log,
        )
    else:
        certifaiger_code = 1
    symbolic_code, symbolic_output = run(
        [sys.executable, str(ROOT / "scripts/check_symbolic_refinement.py"), str(miter_copy)],
        symbolic_log,
    )
    moore_code, moore_output = run(
        [
            sys.executable,
            str(ROOT / "scripts/check_moore_output.py"),
            str(ABSTRACT_RTL),
            "pcr_projection_abstract",
            "bad",
        ],
        moore_log,
    )

    pcr_code = 1
    if abstract.is_file() and witness.is_file() and symbolic_code == 0:
        graph = build_graph(concrete, abstract, witness, miter_copy, graph_path)
        graph_path.write_text(
            json.dumps(graph, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        verdict = verify_graph(graph_from_dict(graph, run_dir))
        pcr_log.write_text(
            json.dumps(verdict.to_dict(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        pcr_code = 0 if verdict.accepted else 1

    passed = (
        concrete_code == 0
        and abstract_code == 0
        and ric3_code == 0
        and "UNSAT" in ric3_output
        and certifaiger_code == 0
        and symbolic_code == 0
        and "PCR_SYMBOLIC_REFINEMENT_PASS" in symbolic_output
        and moore_code == 0
        and "PCR_MOORE_STRUCTURAL_PASS" in moore_output
        and pcr_code == 0
    )
    manifest = {
        "timestamp": timestamp,
        "concrete_rtl": str(CONCRETE_RTL.relative_to(ROOT)),
        "abstract_rtl": str(ABSTRACT_RTL.relative_to(ROOT)),
        "miter": str(miter_copy.relative_to(ROOT)),
        "concrete_aiger": str(concrete.relative_to(ROOT)),
        "abstract_aiger": str(abstract.relative_to(ROOT)),
        "witness": str(witness.relative_to(ROOT)),
        "yosys_concrete_return_code": concrete_code,
        "yosys_abstract_return_code": abstract_code,
        "ric3_return_code": ric3_code,
        "ric3_unsat": "UNSAT" in ric3_output,
        "certifaiger_return_code": certifaiger_code,
        "symbolic_refinement_return_code": symbolic_code,
        "moore_check_return_code": moore_code,
        "moore_check_pass": "PCR_MOORE_STRUCTURAL_PASS" in moore_output,
        "pcr_graph": str(graph_path.relative_to(ROOT)),
        "pcr_return_code": pcr_code,
        "passed": passed,
    }
    manifest_path = run_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"{'PASS' if passed else 'FAIL'} symbolic refinement pipeline: {manifest_path}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
