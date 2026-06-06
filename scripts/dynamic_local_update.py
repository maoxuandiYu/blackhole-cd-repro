#!/usr/bin/env python3
import argparse
import json
import time
from collections import defaultdict
from pathlib import Path

import networkx as nx


def read_mapping(path):
    stable_to_new = {}
    with path.open(encoding="utf-8") as handle:
        next(handle)
        for line in handle:
            new_id, stable_id = map(int, line.split()[:2])
            stable_to_new[stable_id] = new_id
    return stable_to_new


def read_partition(path, mapping):
    new_to_stable = {new: stable for stable, new in mapping.items()}
    partition = {}
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            node, community = map(int, line.split()[:2])
            if node in new_to_stable:
                partition[new_to_stable[node]] = community
    return partition


def affected_region(graph, seeds, hops):
    region = set(seeds) & set(graph.nodes)
    frontier = set(region)
    for _ in range(hops):
        frontier = {
            neighbor
            for node in frontier
            for neighbor in graph.neighbors(node)
            if neighbor not in region
        }
        region.update(frontier)
    return region


def optimize_local_modularity(graph, partition, region, rounds):
    two_m = 2 * graph.number_of_edges()
    if two_m == 0:
        return 0, 0
    volume = defaultdict(float)
    for node in graph.nodes:
        volume[partition[node]] += graph.degree(node)
    moves = 0
    completed_rounds = 0
    for round_index in range(rounds):
        changed = 0
        for node in sorted(region):
            current = partition[node]
            degree = graph.degree(node)
            links = defaultdict(float)
            for neighbor in graph.neighbors(node):
                links[partition[neighbor]] += 1.0
            candidates = set(links)
            candidates.add(current)
            volume[current] -= degree
            best = current
            best_score = links[current] - degree * volume[current] / two_m
            for community in candidates:
                score = links[community] - degree * volume[community] / two_m
                if score > best_score + 1e-12:
                    best = community
                    best_score = score
            partition[node] = best
            volume[best] += degree
            if best != current:
                changed += 1
        completed_rounds = round_index + 1
        moves += changed
        if changed == 0:
            break
    return moves, completed_rounds


def main():
    parser = argparse.ArgumentParser(description="Incrementally maintain communities.")
    parser.add_argument("--previous-snapshot", type=Path, required=True)
    parser.add_argument("--current-snapshot", type=Path, required=True)
    parser.add_argument("--previous-partition", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--hops", type=int, default=2)
    parser.add_argument("--rounds", type=int, default=10)
    args = parser.parse_args()

    start = time.perf_counter()
    previous_mapping = read_mapping(args.previous_snapshot / "node_mapping.tsv")
    current_mapping = read_mapping(args.current_snapshot / "node_mapping.tsv")
    previous_partition = read_partition(args.previous_partition, previous_mapping)
    graph = nx.read_edgelist(
        args.current_snapshot / "edges.txt", nodetype=int, create_using=nx.Graph
    )
    new_to_stable = {new: stable for stable, new in current_mapping.items()}
    graph = nx.relabel_nodes(graph, new_to_stable)
    metadata = json.loads(
        (args.current_snapshot / "metadata.json").read_text(encoding="utf-8")
    )

    partition = {
        node: previous_partition[node]
        for node in graph.nodes
        if node in previous_partition and previous_partition[node] != 0
    }
    next_community = max(partition.values(), default=0) + 1
    for node in graph.nodes:
        if node not in partition:
            neighbor_labels = [
                partition[neighbor]
                for neighbor in graph.neighbors(node)
                if neighbor in partition
            ]
            if neighbor_labels:
                partition[node] = max(set(neighbor_labels), key=neighbor_labels.count)
            else:
                partition[node] = next_community
                next_community += 1

    seeds = set(metadata.get("affected_stable_nodes", []))
    region = affected_region(graph, seeds, args.hops)
    optimization_start = time.perf_counter()
    moves, completed_rounds = optimize_local_modularity(
        graph, partition, region, args.rounds
    )
    optimization_seconds = time.perf_counter() - optimization_start

    unique = {community: index + 1 for index, community in enumerate(sorted(set(partition.values())))}
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "communities.tsv").open(
        "w", encoding="utf-8", newline="\n"
    ) as handle:
        for stable_id, new_id in sorted(current_mapping.items(), key=lambda item: item[1]):
            handle.write(f"{new_id}\t{unique[partition[stable_id]]}\n")
    runtime = {
        "algorithm": "dynamic_local_modularity",
        "affected_seed_nodes": len(seeds),
        "region_nodes": len(region),
        "moves": moves,
        "rounds": completed_rounds,
        "algorithm_seconds": optimization_seconds,
        "total_seconds": time.perf_counter() - start,
    }
    (args.output / "runtime.json").write_text(
        json.dumps(runtime, indent=2), encoding="utf-8"
    )
    print(json.dumps(runtime))


if __name__ == "__main__":
    main()
