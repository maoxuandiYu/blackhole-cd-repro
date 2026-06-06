#!/usr/bin/env python3
import argparse
import json
import random
import time
from pathlib import Path

import igraph as ig
import networkx as nx
import numpy as np
from scipy import sparse
from sklearn.cluster import KMeans, SpectralClustering


def read_ground_truth_count(path):
    labels = set()
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            parts = line.split()
            if len(parts) >= 2:
                labels.add(parts[1])
    return len(labels)


def networkx_to_igraph(graph):
    nodes = sorted(graph.nodes)
    node_to_index = {node: index for index, node in enumerate(nodes)}
    edges = [(node_to_index[u], node_to_index[v]) for u, v in graph.edges]
    return ig.Graph(n=len(nodes), edges=edges, directed=False), nodes


def run_infomap(graph, seed, trials):
    ig.set_random_number_generator(random.Random(seed))
    ig_graph, nodes = networkx_to_igraph(graph)
    clustering = ig_graph.community_infomap(trials=trials)
    return {
        node: clustering.membership[index] + 1 for index, node in enumerate(nodes)
    }


def run_label_propagation(graph, seed):
    communities = nx.community.asyn_lpa_communities(graph, seed=seed)
    partition = {}
    for community_id, community in enumerate(communities, 1):
        for node in community:
            partition[node] = community_id
    return partition


def run_spectral(graph, communities, seed):
    nodes = sorted(graph.nodes)
    adjacency = sparse.csr_matrix(
        nx.to_scipy_sparse_array(graph, nodelist=nodes, dtype=float)
    )
    adjacency.indices = adjacency.indices.astype(np.int32)
    adjacency.indptr = adjacency.indptr.astype(np.int32)
    model = SpectralClustering(
        n_clusters=communities,
        affinity="precomputed",
        assign_labels="kmeans",
        random_state=seed,
        n_init=10,
    )
    labels = model.fit_predict(adjacency)
    return {node: int(labels[index]) + 1 for index, node in enumerate(nodes)}


def run_fr_kmeans(graph, communities, seed, iterations):
    nodes = sorted(graph.nodes)
    positions = nx.spring_layout(
        graph, dim=2, seed=seed, iterations=iterations, weight=None
    )
    coordinates = np.asarray([positions[node] for node in nodes])
    labels = KMeans(
        n_clusters=communities, random_state=seed, n_init=10
    ).fit_predict(coordinates)
    return {node: int(labels[index]) + 1 for index, node in enumerate(nodes)}


def main():
    parser = argparse.ArgumentParser(description="运行 BlackHole 论文中的对比基线。")
    parser.add_argument(
        "--algorithm",
        choices=["infomap", "labelprop", "spectral", "fr_kmeans"],
        required=True,
    )
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--ground-truth", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--infomap-trials", type=int, default=10)
    parser.add_argument("--fr-iterations", type=int, default=50)
    args = parser.parse_args()

    total_start = time.perf_counter()
    graph = nx.read_edgelist(args.graph, nodetype=int, create_using=nx.Graph)
    if args.algorithm in {"spectral", "fr_kmeans"} and args.ground_truth is None:
        parser.error(f"{args.algorithm} requires --ground-truth to obtain oracle-k")
    community_count = (
        read_ground_truth_count(args.ground_truth) if args.ground_truth else None
    )
    algorithm_start = time.perf_counter()

    if args.algorithm == "infomap":
        partition = run_infomap(graph, args.seed, args.infomap_trials)
        uses_oracle_k = False
    elif args.algorithm == "labelprop":
        partition = run_label_propagation(graph, args.seed)
        uses_oracle_k = False
    elif args.algorithm == "spectral":
        partition = run_spectral(graph, community_count, args.seed)
        uses_oracle_k = True
    else:
        partition = run_fr_kmeans(
            graph, community_count, args.seed, args.fr_iterations
        )
        uses_oracle_k = True

    algorithm_seconds = time.perf_counter() - algorithm_start
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "communities.tsv").open(
        "w", encoding="utf-8", newline="\n"
    ) as handle:
        for node in sorted(graph.nodes):
            handle.write(f"{node}\t{partition[node]}\n")

    runtime = {
        "algorithm": args.algorithm,
        "seed": args.seed,
        "algorithm_seconds": algorithm_seconds,
        "total_seconds": time.perf_counter() - total_start,
        "uses_ground_truth_community_count": uses_oracle_k,
        "ground_truth_community_count": community_count,
    }
    (args.output / "runtime.json").write_text(
        json.dumps(runtime, indent=2), encoding="utf-8"
    )
    config = vars(args).copy()
    config["graph"] = str(args.graph)
    config["ground_truth"] = str(args.ground_truth) if args.ground_truth else None
    config["output"] = str(args.output)
    (args.output / "config.json").write_text(
        json.dumps(config, indent=2), encoding="utf-8"
    )
    print(json.dumps(runtime))


if __name__ == "__main__":
    main()
