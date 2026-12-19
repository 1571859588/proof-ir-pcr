from __future__ import annotations

import json
from os.path import relpath
from hashlib import sha256
from pathlib import Path
from typing import Any


def file_sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_pcr_graph(
    model_path: Path,
    witness_path: Path,
    output_path: Path,
    property_hash: str = "aiger:bad",
) -> dict[str, Any]:
    model_path = model_path.resolve()
    witness_path = witness_path.resolve()
    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    model_sha256 = file_sha256(model_path)
    witness_sha256 = file_sha256(witness_path)
    relative_model = Path(relpath(model_path, output_path.parent))
    relative_witness = Path(relpath(witness_path, output_path.parent))
    return {
        "models": {
            model_sha256: {
                "format": "aiger",
                "path": str(relative_model),
                "sha256": model_sha256,
            }
        },
        "root": "aiger_leaf",
        "nodes": {
            "aiger_leaf": {
                "rule": "LEAF_AIGER",
                "obligation": {
                    "model": model_sha256,
                    "property": property_hash,
                    "assumptions": [],
                    "depth": {"kind": "U"},
                },
                "children": [],
                "evidence": {
                    "format": "certifaiger",
                    "model_path": str(relative_model),
                    "witness_path": str(relative_witness),
                    "model_sha256": model_sha256,
                    "witness_sha256": witness_sha256,
                },
            }
        },
    }


def write_pcr_graph(
    model_path: Path,
    witness_path: Path,
    output_path: Path,
    property_hash: str = "aiger:bad",
) -> dict[str, Any]:
    graph = build_pcr_graph(
        model_path=model_path,
        witness_path=witness_path,
        output_path=output_path,
        property_hash=property_hash,
    )
    output_path.write_text(
        json.dumps(graph, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return graph
