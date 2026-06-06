#!/usr/bin/env python3
import argparse
import json
import time
from pathlib import Path

import networkx as nx


def main():
    parser = argparse.ArgumentParser(description="Run the NetworkX Louvain baseline.")
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--resolution", type=float, default=1.0)
    args = parser.parse_args()

    total_start = time.perf_counter()
    graph = nx.read_edgelist(args.graph, nodetype=int, create_using=nx.Graph)
    algorithm_start = time.perf_counter()
    communities = nx.community.louvain_communities(
        graph, seed=args.seed, resolution=args.resolution
    )
    algorithm_seconds = time.perf_counter() - algorithm_start

    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "communities.tsv").open("w", encoding="utf-8", newline="\n") as handle:
        for community_id, community in enumerate(communities, 1):
            for node in sorted(community):
                handle.write(f"{node}\t{community_id}\n")

    runtime = {
        "algorithm": "louvain",
        "seed": args.seed,
        "resolution": args.resolution,
        "algorithm_seconds": algorithm_seconds,
        "total_seconds": time.perf_counter() - total_start,
    }
    (args.output / "runtime.json").write_text(
        json.dumps(runtime, indent=2), encoding="utf-8"
    )
    (args.output / "config.json").write_text(
        json.dumps(vars(args), indent=2, default=str), encoding="utf-8"
    )
    print(json.dumps(runtime))


if __name__ == "__main__":
    main()
