#!/usr/bin/env python3
import argparse
import csv
import json
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

from sklearn.metrics import normalized_mutual_info_score


def run(command):
    print(" ".join(str(item) for item in command), flush=True)
    subprocess.run(command, check=True)


def read_mapping(snapshot):
    new_to_stable = {}
    with (snapshot / "node_mapping.tsv").open(encoding="utf-8") as handle:
        next(handle)
        for line in handle:
            new_id, stable_id = map(int, line.split()[:2])
            new_to_stable[new_id] = stable_id
    return new_to_stable


def read_partition(path, snapshot):
    mapping = read_mapping(snapshot)
    result = {}
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            new_id, community = map(int, line.split()[:2])
            result[mapping[new_id]] = community
    return result


def temporal_metrics(previous_path, previous_snapshot, current_path, current_snapshot):
    previous = read_partition(previous_path, previous_snapshot)
    current = read_partition(current_path, current_snapshot)
    common = sorted(previous.keys() & current.keys())
    if not common:
        return {"temporal_nmi": None, "changed_node_ratio": None}
    temporal_nmi = normalized_mutual_info_score(
        [previous[node] for node in common], [current[node] for node in common]
    )
    changed = sum(previous[node] != current[node] for node in common) / len(common)
    return {"temporal_nmi": temporal_nmi, "changed_node_ratio": changed}


def evaluate(snapshot, output):
    command = [
        sys.executable,
        "scripts/evaluate.py",
        "--graph",
        snapshot / "edges.txt",
        "--prediction",
        output / "communities.tsv",
        "--ground-truth",
        snapshot / "ground_truth.tsv",
        "--output",
        output / "evaluation.json",
    ]
    run(command)


def main():
    parser = argparse.ArgumentParser(description="Run dynamic community experiments.")
    parser.add_argument("--config", type=Path, default=Path("configs/dynamic.json"))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    stream = Path("datasets/dynamic") / config["dataset"]
    result_root = Path("results/dynamic") / config["dataset"]
    blackhole_options = config["blackhole"]
    rows = []

    for batch in range(config["batches"] + 1):
        snapshot = stream / f"snapshot_{batch:02d}"
        metadata = json.loads((snapshot / "metadata.json").read_text(encoding="utf-8"))
        full = result_root / "full_blackhole" / f"snapshot_{batch:02d}"
        if args.force or not (full / "evaluation.json").exists():
            run(
                [
                    sys.executable,
                    "scripts/run_blackhole.py",
                    "--graph",
                    snapshot / "edges.txt",
                    "--output",
                    full,
                    "--dimension",
                    str(blackhole_options["dimension"]),
                    "--alpha",
                    str(blackhole_options["alpha"]),
                    "--min-pts",
                    str(blackhole_options["min_pts"]),
                    "--pruning",
                    str(blackhole_options["pruning"]),
                    "--seed",
                    str(config["seed"]),
                ]
            )
            evaluate(snapshot, full)

        incremental = result_root / "incremental" / f"snapshot_{batch:02d}"
        if batch == 0:
            incremental.mkdir(parents=True, exist_ok=True)
            shutil.copy2(full / "communities.tsv", incremental / "communities.tsv")
            shutil.copy2(full / "evaluation.json", incremental / "evaluation.json")
            (incremental / "runtime.json").write_text(
                json.dumps(
                    {
                        "algorithm": "initial_blackhole",
                        "algorithm_seconds": json.loads(
                            (full / "runtime.json").read_text(encoding="utf-8")
                        )["total_seconds"],
                        "total_seconds": json.loads(
                            (full / "runtime.json").read_text(encoding="utf-8")
                        )["total_seconds"],
                        "region_nodes": metadata["nodes"],
                        "moves": 0,
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
        elif args.force or not (incremental / "evaluation.json").exists():
            previous_snapshot = stream / f"snapshot_{batch - 1:02d}"
            previous_incremental = (
                result_root / "incremental" / f"snapshot_{batch - 1:02d}"
            )
            run(
                [
                    sys.executable,
                    "scripts/dynamic_local_update.py",
                    "--previous-snapshot",
                    previous_snapshot,
                    "--current-snapshot",
                    snapshot,
                    "--previous-partition",
                    previous_incremental / "communities.tsv",
                    "--output",
                    incremental,
                    "--hops",
                    str(config["local_hops"]),
                    "--rounds",
                    str(config["local_rounds"]),
                ]
            )
            evaluate(snapshot, incremental)

        for algorithm, output in (
            ("full_blackhole", full),
            ("incremental", incremental),
        ):
            evaluation = json.loads(
                (output / "evaluation.json").read_text(encoding="utf-8")
            )
            runtime = json.loads((output / "runtime.json").read_text(encoding="utf-8"))
            operations = [update["operation"] for update in metadata["updates"]]
            row = {
                "batch": batch,
                "algorithm": algorithm,
                "nodes": metadata["nodes"],
                "edges": metadata["edges"],
                "edge_insertions": operations.count("insert_edge"),
                "edge_deletions": operations.count("delete_edge"),
                "node_insertions": operations.count("insert_node"),
                "node_deletions": operations.count("delete_node"),
                "total_seconds": runtime["total_seconds"],
                "region_nodes": runtime.get("region_nodes", metadata["nodes"]),
                "moves": runtime.get("moves", 0),
                "nmi": evaluation["nmi_all"],
                "ari": evaluation["ari_all"],
                "modularity": evaluation["modularity"],
                "conductance": evaluation["weighted_conductance"],
                "noise_ratio": evaluation["noise_ratio"],
            }
            if batch > 0:
                previous_output = (
                    result_root / algorithm / f"snapshot_{batch - 1:02d}"
                )
                row.update(
                    temporal_metrics(
                        previous_output / "communities.tsv",
                        stream / f"snapshot_{batch - 1:02d}",
                        output / "communities.tsv",
                        snapshot,
                    )
                )
            else:
                row.update({"temporal_nmi": 1.0, "changed_node_ratio": 0.0})
            rows.append(row)

    full_times = {
        row["batch"]: row["total_seconds"]
        for row in rows
        if row["algorithm"] == "full_blackhole"
    }
    for row in rows:
        row["speedup_vs_full"] = (
            full_times[row["batch"]] / row["total_seconds"]
            if row["total_seconds"] > 0
            else None
        )

    summary = result_root / "summary.csv"
    summary.parent.mkdir(parents=True, exist_ok=True)
    with summary.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    dynamic_rows = [row for row in rows if row["batch"] > 0]
    aggregate = {}
    for algorithm in ("full_blackhole", "incremental"):
        selected = [row for row in dynamic_rows if row["algorithm"] == algorithm]
        aggregate[algorithm] = {
            "batches": len(selected),
            "mean_nmi": statistics.mean(row["nmi"] for row in selected),
            "mean_ari": statistics.mean(row["ari"] for row in selected),
            "mean_total_seconds": statistics.mean(
                row["total_seconds"] for row in selected
            ),
            "mean_temporal_nmi": statistics.mean(
                row["temporal_nmi"] for row in selected
            ),
            "mean_region_nodes": statistics.mean(
                row["region_nodes"] for row in selected
            ),
            "mean_speedup_vs_full": statistics.mean(
                row["speedup_vs_full"] for row in selected
            ),
        }
    aggregate["updates"] = {
        "edge_insertions": sum(
            row["edge_insertions"]
            for row in dynamic_rows
            if row["algorithm"] == "incremental"
        ),
        "edge_deletions": sum(
            row["edge_deletions"]
            for row in dynamic_rows
            if row["algorithm"] == "incremental"
        ),
        "node_insertions": sum(
            row["node_insertions"]
            for row in dynamic_rows
            if row["algorithm"] == "incremental"
        ),
        "node_deletions": sum(
            row["node_deletions"]
            for row in dynamic_rows
            if row["algorithm"] == "incremental"
        ),
    }
    (result_root / "statistics.json").write_text(
        json.dumps(aggregate, indent=2), encoding="utf-8"
    )
    print(f"Wrote {len(rows)} rows to {summary}")


if __name__ == "__main__":
    main()
