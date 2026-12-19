#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ROOT = ROOT / "artifacts" / "hwmcc-pipeline"
RIC3_IMAGE = "gipsyh/ric3:1.6"
CERTIFAIGER = ROOT / "external" / "certifaiger" / "bin" / "certifaiger"

sys.path.insert(0, str(ROOT / "src"))

from pcr_kernel.aiger import write_pcr_graph
from pcr_kernel.checker import verify_graph
from pcr_kernel.loader import graph_from_dict

MODELS = [
    ROOT / "benchmarks/hwmcc24/simple_MAC_no_stall.aig",
    ROOT / "benchmarks/hwmcc24/vpipe_arb_start.aig",
    ROOT / "benchmarks/hwmcc24/simple_MAC_stall.aig",
    ROOT / "benchmarks/hwmcc24/vpipe_arb_start_stall.aig",
    ROOT / "benchmarks/hwmcc24/3_stage_pipe_nop.aig",
]


def run_command(command: list[str], log_path: Path) -> tuple[int, str]:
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


def main() -> int:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = ARTIFACT_ROOT / timestamp
    run_dir.mkdir(parents=True, exist_ok=False)

    results = []
    all_ok = True
    for index, model in enumerate(MODELS, start=1):
        if not model.is_file():
            raise FileNotFoundError(model)
        case_name = f"case{index:02d}_{model.stem}"
        witness = run_dir / f"{case_name}.aag"
        ric3_log = run_dir / f"{case_name}.ric3.log"
        certifaiger_log = run_dir / f"{case_name}.certifaiger.log"
        pcr_graph = run_dir / f"{case_name}.pcr.json"
        pcr_log = run_dir / f"{case_name}.pcr.log"

        ric3_command = [
            "docker",
            "run",
            "--rm",
            "-v",
            f"{ROOT}:/work",
            "-w",
            "/work",
            RIC3_IMAGE,
            "check",
            str(model.relative_to(ROOT)),
            "--cert",
            str(witness.relative_to(ROOT)),
            "ic3",
        ]
        ric3_code, ric3_output = run_command(ric3_command, ric3_log)
        ric3_unsat = "UNSAT" in ric3_output

        if witness.is_file():
            certifaiger_command = [
                str(CERTIFAIGER),
                str(model),
                str(witness),
            ]
            certifaiger_code, _ = run_command(
                certifaiger_command,
                certifaiger_log,
            )
        else:
            certifaiger_code = 1

        pcr_code = 1
        if witness.is_file():
            write_pcr_graph(model, witness, pcr_graph)
            with pcr_graph.open(encoding="utf-8") as stream:
                graph = graph_from_dict(json.load(stream), run_dir)
            verdict = verify_graph(graph)
            pcr_log.write_text(
                json.dumps(verdict.to_dict(), indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            pcr_code = 0 if verdict.accepted else 1

        ok = ric3_code == 0 and ric3_unsat and certifaiger_code == 0 and pcr_code == 0
        all_ok = all_ok and ok
        results.append(
            {
                "case": case_name,
                "model": str(model.relative_to(ROOT)),
                "witness": str(witness.relative_to(ROOT)),
                "ric3_return_code": ric3_code,
                "ric3_unsat": ric3_unsat,
                "certifaiger_return_code": certifaiger_code,
                "pcr_graph": str(pcr_graph.relative_to(ROOT)),
                "pcr_return_code": pcr_code,
                "passed": ok,
            }
        )
        print(
            f"{'PASS' if ok else 'FAIL'} {case_name}: "
            f"rIC3={ric3_code}, Certifaiger={certifaiger_code}"
        )

    manifest = {
        "timestamp": timestamp,
        "image": RIC3_IMAGE,
        "models": [str(model.relative_to(ROOT)) for model in MODELS],
        "results": results,
        "all_passed": all_ok,
    }
    manifest_path = run_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Manifest: {manifest_path}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
