#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
YOSYS_IMAGE = "hdlc/yosys"
PASS_MARKER = "PCR_MOORE_STRUCTURAL_PASS"


def run_yosys(rtl: Path, top: str, output: Path) -> int:
    script = (
        f"read_verilog {rtl.relative_to(ROOT)}; "
        f"hierarchy -top {top}; proc; opt; "
        f"write_json {output.relative_to(ROOT)}"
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
        script,
    ]
    return subprocess.run(
        command,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    ).returncode


def check_output_cone(netlist: dict, top: str, output_name: str) -> tuple[bool, str]:
    module = netlist["modules"].get(top)
    if module is None:
        return False, f"missing top module {top}"
    output = module["ports"].get(output_name)
    if output is None or output.get("direction") != "output":
        return False, f"missing output port {output_name}"
    input_bits = {
        bit
        for port in module["ports"].values()
        if port.get("direction") == "input"
        for bit in port.get("bits", [])
        if isinstance(bit, int)
    }
    drivers: dict[int, tuple[str, str]] = {}
    cell_inputs: dict[str, list[int]] = {}
    state_outputs: set[int] = set()
    for cell_name, cell in module.get("cells", {}).items():
        cell_type = cell.get("type", "")
        input_bits_for_cell: list[int] = []
        for port_name, bits in cell.get("connections", {}).items():
            direction = cell.get("port_directions", {}).get(port_name)
            for bit in bits:
                if not isinstance(bit, int):
                    continue
                if direction == "output":
                    drivers[bit] = (cell_name, cell_type)
                    if port_name == "Q" and "ff" in cell_type.lower():
                        state_outputs.add(bit)
                elif direction == "input":
                    input_bits_for_cell.append(bit)
        cell_inputs[cell_name] = input_bits_for_cell
    visiting: set[int] = set()

    def visit(bit: int) -> tuple[bool, str]:
        if bit in input_bits:
            return False, f"primary input bit {bit} reaches {output_name}"
        if bit in state_outputs:
            return True, "state output"
        if bit in visiting:
            return False, f"combinational loop reaches {output_name}"
        driver = drivers.get(bit)
        if driver is None:
            return True, "constant"
        visiting.add(bit)
        cell_name, cell_type = driver
        for input_bit in cell_inputs.get(cell_name, []):
            valid, reason = visit(input_bit)
            if not valid:
                return False, f"{cell_type} {cell_name}: {reason}"
        visiting.remove(bit)
        return True, "state-derived"

    for bit in output.get("bits", []):
        if isinstance(bit, int):
            valid, reason = visit(bit)
            if not valid:
                return False, reason
    return True, "output cone is state-derived"


def main() -> int:
    if len(sys.argv) not in (3, 4):
        print("usage: check_moore_output.py RTL TOP [OUTPUT]")
        return 2
    rtl = Path(sys.argv[1]).resolve()
    top = sys.argv[2]
    output_name = sys.argv[3] if len(sys.argv) == 4 else "bad"
    if not rtl.is_file() or ROOT not in rtl.parents:
        print("RTL must be a file inside the repository")
        return 2
    artifact_dir = ROOT / "artifacts"
    artifact_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        prefix="pcr-moore-", suffix=".json", dir=artifact_dir, delete=False
    ) as stream:
        netlist_path = Path(stream.name)
    try:
        if run_yosys(rtl, top, netlist_path) != 0:
            print("Yosys failed to generate JSON netlist")
            return 1
        valid, reason = check_output_cone(
            json.loads(netlist_path.read_text(encoding="utf-8")), top, output_name
        )
        print(reason)
        if valid:
            print(PASS_MARKER)
        return 0 if valid else 1
    finally:
        netlist_path.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
