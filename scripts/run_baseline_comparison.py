#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ROOT = ROOT / "artifacts" / "baseline-comparison"
SYMBOLIC_SNAPSHOT = ROOT / "results" / "symbolic-refinement" / "20261220T104142Z"
RIC3_IMAGE = "gipsyh/ric3:1.6"
YOSYS_IMAGE = "hdlc/yosys"
CERTIFAIGER = ROOT / "external" / "certifaiger" / "bin" / "certifaiger"
HWMCC_MODELS = [
    ROOT / "benchmarks/hwmcc24/simple_MAC_no_stall.aig",
    ROOT / "benchmarks/hwmcc24/vpipe_arb_start.aig",
    ROOT / "benchmarks/hwmcc24/simple_MAC_stall.aig",
    ROOT / "benchmarks/hwmcc24/vpipe_arb_start_stall.aig",
    ROOT / "benchmarks/hwmcc24/3_stage_pipe_nop.aig",
]

sys.path.insert(0, str(ROOT / "src"))

from pcr_kernel.aiger import file_sha256, write_pcr_graph
from pcr_kernel.checker import verify_graph
from pcr_kernel.loader import graph_from_dict


def run_command(command: list[str], log_path: Path) -> tuple[int, str, float]:
    started = time.perf_counter()
    with log_path.open("w", encoding="utf-8") as stream:
        process = subprocess.run(
            command,
            cwd=ROOT,
            stdout=stream,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
        )
    elapsed = time.perf_counter() - started
    return process.returncode, log_path.read_text(encoding="utf-8"), elapsed


def docker_ric3(model: Path, witness: Path) -> list[str]:
    return [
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


def parse_model_stats(log: str) -> dict[str, int | float | None]:
    match = re.search(
        r"origin ts has (\d+) vars, (\d+) inputs, (\d+) latches, "
        r"(\d+) clauses, (\d+) constraints",
        log,
    )
    time_match = re.search(r"Statistic \{\n\s*time: ([0-9.]+)s", log)
    if match is None:
        return {"vars": None, "inputs": None, "latches": None, "clauses": None, "constraints": None, "reported_time_s": None}
    values = [int(value) for value in match.groups()]
    return {
        "vars": values[0],
        "inputs": values[1],
        "latches": values[2],
        "clauses": values[3],
        "constraints": values[4],
        "reported_time_s": float(time_match.group(1)) if time_match else None,
    }


def run_direct(model: Path, output_dir: Path, name: str) -> dict[str, object]:
    witness = output_dir / f"{name}.aag"
    ric3_log = output_dir / f"{name}.ric3.log"
    cert_log = output_dir / f"{name}.certifaiger.log"
    ric3_code, ric3_output, ric3_elapsed = run_command(
        docker_ric3(model, witness), ric3_log
    )
    if witness.is_file():
        cert_code, _, cert_elapsed = run_command(
            [str(CERTIFAIGER), str(model), str(witness)], cert_log
        )
    else:
        cert_code, cert_elapsed = 1, 0.0
    return {
        "model": str(model.relative_to(ROOT)),
        "ric3_return_code": ric3_code,
        "ric3_unsat": "UNSAT" in ric3_output,
        "ric3_wall_time_s": round(ric3_elapsed, 6),
        "certifaiger_return_code": cert_code,
        "certifaiger_wall_time_s": round(cert_elapsed, 6),
        "model_stats": parse_model_stats(ric3_output),
        "accepted": ric3_code == 0 and "UNSAT" in ric3_output and cert_code == 0,
    }


def run_pcr_leaf(model: Path, output_dir: Path, name: str) -> dict[str, object]:
    witness = output_dir / f"{name}.aag"
    graph_path = output_dir / f"{name}.pcr.json"
    started = time.perf_counter()
    direct = run_direct(model, output_dir, name)
    if not witness.is_file():
        return {"accepted": False, "wall_time_s": round(time.perf_counter() - started, 6), "direct": direct}
    write_pcr_graph(model, witness, graph_path)
    graph = graph_from_dict(json.loads(graph_path.read_text(encoding="utf-8")), output_dir)
    verdict = verify_graph(graph)
    return {
        "accepted": verdict.accepted,
        "error_code": verdict.error_code,
        "wall_time_s": round(time.perf_counter() - started, 6),
        "direct": direct,
        "graph_nodes": len(graph.nodes),
        "graph_edges": sum(len(node.children) for node in graph.nodes.values()),
    }


def naive_accept(graph_data: dict[str, object], graph_dir: Path) -> bool:
    nodes = graph_data["nodes"]
    root = nodes[graph_data["root"]]
    child_id = root["children"][0]
    child = nodes[child_id]
    evidence = child["evidence"]
    model_path = (graph_dir / evidence["model_path"]).resolve()
    witness_path = (graph_dir / evidence["witness_path"]).resolve()
    result = subprocess.run(
        [str(CERTIFAIGER), str(model_path), str(witness_path)],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )
    return result.returncode == 0


def run_symbolic_comparison(output_dir: Path) -> dict[str, object]:
    graph_path = SYMBOLIC_SNAPSHOT / "pcr_graph.json"
    graph_data = json.loads(graph_path.read_text(encoding="utf-8"))
    concrete = SYMBOLIC_SNAPSHOT / "concrete.aig"
    abstract = SYMBOLIC_SNAPSHOT / "abstract.aig"
    direct_dir = output_dir / "symbolic-direct"
    direct_dir.mkdir(parents=True, exist_ok=True)
    concrete_direct = run_direct(concrete, direct_dir, "concrete")
    abstract_direct = run_direct(abstract, direct_dir, "abstract")
    started = time.perf_counter()
    verdict = verify_graph(graph_from_dict(graph_data, SYMBOLIC_SNAPSHOT))
    pcr_elapsed = time.perf_counter() - started

    mutated_miter = output_dir / "mutated_refinement_miter.v"
    original_miter = SYMBOLIC_SNAPSHOT / "refinement_miter.v"
    mutated_text = original_miter.read_text(encoding="utf-8").replace(
        "assign step_violation = relation && concrete_count_next != abstract_count_next;",
        "assign step_violation = 1'b1;",
    )
    mutated_miter.write_text(mutated_text, encoding="utf-8")
    mutated_graph = json.loads(json.dumps(graph_data))
    for model_data in mutated_graph["models"].values():
        model_path = SYMBOLIC_SNAPSHOT / model_data["path"]
        model_data["path"] = os.path.relpath(model_path, output_dir)
    root = mutated_graph["nodes"][mutated_graph["root"]]
    child = mutated_graph["nodes"][root["children"][0]]
    child_evidence = child["evidence"]
    child_evidence["model_path"] = os.path.relpath(
        SYMBOLIC_SNAPSHOT / child_evidence["model_path"], output_dir
    )
    child_evidence["witness_path"] = os.path.relpath(
        SYMBOLIC_SNAPSHOT / child_evidence["witness_path"], output_dir
    )
    root["symbolic_evidence"]["miter_path"] = str(mutated_miter.relative_to(output_dir))
    root["symbolic_evidence"]["miter_sha256"] = file_sha256(mutated_miter)
    mutated_verdict = verify_graph(graph_from_dict(mutated_graph, output_dir))

    return {
        "concrete_direct": concrete_direct,
        "abstract_direct": abstract_direct,
        "pcr_symbolic": {
            "accepted": verdict.accepted,
            "error_code": verdict.error_code,
            "wall_time_s": round(pcr_elapsed, 6),
            "graph_nodes": len(graph_data["nodes"]),
            "graph_edges": sum(len(node.get("children", [])) for node in graph_data["nodes"].values()),
        },
        "naive_and_or": {
            "positive_accepted": naive_accept(graph_data, SYMBOLIC_SNAPSHOT),
        "mutated_accepted": naive_accept(mutated_graph, SYMBOLIC_SNAPSHOT),
        },
        "mutated_pcr": {
            "accepted": mutated_verdict.accepted,
            "error_code": mutated_verdict.error_code,
        },
    }


def main() -> int:
    if not SYMBOLIC_SNAPSHOT.is_dir():
        raise FileNotFoundError(SYMBOLIC_SNAPSHOT)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output_dir = ARTIFACT_ROOT / timestamp
    output_dir.mkdir(parents=True, exist_ok=False)
    hwmcc_dir = output_dir / "hwmcc"
    hwmcc_dir.mkdir()
    hwmcc_results = []
    for model in HWMCC_MODELS:
        name = model.stem.replace("-", "_")
        result = run_pcr_leaf(model, hwmcc_dir, name)
        hwmcc_results.append(result)
    symbolic = run_symbolic_comparison(output_dir)
    report = {
        "timestamp": timestamp,
        "protocol": {
            "same_models": True,
            "same_property": "aiger:bad",
            "resource_limits": "not enforced in this pilot",
            "memory_measurement": "NOT TESTED",
            "parallelism": "single Docker process per run",
        },
        "tool_versions": {
            "ric3_image": RIC3_IMAGE,
            "yosys_image": YOSYS_IMAGE,
            "certifaiger": str(CERTIFAIGER),
            "pono": "NOT TESTED",
            "abc": "NOT TESTED",
            "cvc5": "NOT TESTED",
            "carcara": "NOT TESTED",
        },
        "hwmcc24": hwmcc_results,
        "symbolic_projection": symbolic,
    }
    report_path = output_dir / "baseline-comparison.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Baseline comparison: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
