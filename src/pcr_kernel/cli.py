from __future__ import annotations

import argparse
import json
from pathlib import Path

from .checker import verify_graph
from .loader import graph_from_dict


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify a PCR proof graph")
    parser.add_argument("graph", type=Path, help="path to a PCR JSON graph")
    args = parser.parse_args()
    with args.graph.open(encoding="utf-8") as stream:
        data = json.load(stream)
    graph = graph_from_dict(data, args.graph.resolve().parent)
    verdict = verify_graph(graph)
    print(json.dumps(verdict.to_dict(), indent=2, ensure_ascii=False))
    return 0 if verdict.accepted else 1


if __name__ == "__main__":
    raise SystemExit(main())
