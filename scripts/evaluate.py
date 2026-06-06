#!/usr/bin/env python3
import argparse
import json
from collections import Counter
from pathlib import Path

import networkx as nx
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score


def read_partition(path):
    partition = {}
    with path.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            text = line.strip()
            if not text or text.startswith("#"):
                continue
            parts = text.split()
            if len(parts) < 2:
                raise ValueError(f"{path}:{line_no}: expected node and community")
            partition[int(parts[0])] = parts[1]
    return partition


def read_graph(path):
    graph = nx.Graph()
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            parts = line.split()
            if len(parts) >= 2:
                graph.add_edge(int(parts[0]), int(parts[1]))
    return graph


def weighted_conductance(graph, communities):
    total_nodes = sum(len(group) for group in communities)
    if total_nodes == 0:
        return None
    value = 0.0
    for group in communities:
        if not group:
            continue
        boundary = nx.cut_size(graph, group)
        volume = sum(dict(graph.degree(group)).values())
        other_volume = 2 * graph.number_of_edges() - volume
        denominator = min(volume, other_volume)
        conductance = boundary / denominator if denominator > 0 else 0.0
        value += len(group) * conductance
    return value / total_nodes


def main():
    parser = argparse.ArgumentParser(description="Evaluate a community partition.")
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--prediction", type=Path, required=True)
    parser.add_argument("--ground-truth", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    graph = read_graph(args.graph)
    prediction = read_partition(args.prediction)
    missing = set(graph.nodes) - prediction.keys()
    if missing:
        raise ValueError(f"Prediction is missing {len(missing)} graph nodes")

    grouped = {}
    for node in graph.nodes:
        grouped.setdefault(prediction[node], set()).add(node)
    non_noise = [group for label, group in grouped.items() if label != "0"]
    all_communities = list(grouped.values())
    noise_count = len(grouped.get("0", set()))

    result = {
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "community_count": len(non_noise),
        "noise_count": noise_count,
        "noise_ratio": noise_count / graph.number_of_nodes() if graph else 0.0,
        "modularity": nx.community.modularity(graph, all_communities),
        "weighted_conductance": weighted_conductance(graph, all_communities),
        "community_sizes": dict(Counter(prediction.values())),
    }

    if args.ground_truth:
        truth = read_partition(args.ground_truth)
        nodes = sorted(graph.nodes)
        result["nmi_all"] = normalized_mutual_info_score(
            [truth[node] for node in nodes], [prediction[node] for node in nodes]
        )
        result["ari_all"] = adjusted_rand_score(
            [truth[node] for node in nodes], [prediction[node] for node in nodes]
        )
        retained = [node for node in nodes if prediction[node] != "0"]
        result["nmi_non_noise"] = (
            normalized_mutual_info_score(
                [truth[node] for node in retained],
                [prediction[node] for node in retained],
            )
            if retained
            else None
        )
        result["ari_non_noise"] = (
            adjusted_rand_score(
                [truth[node] for node in retained],
                [prediction[node] for node in retained],
            )
            if retained
            else None
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
