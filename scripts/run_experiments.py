#!/usr/bin/env python3
import argparse
import json
import subprocess
import sys
from pathlib import Path


def run(command):
    print(" ".join(str(item) for item in command), flush=True)
    subprocess.run(command, check=True)


def main():
    parser = argparse.ArgumentParser(description="Run configured BlackHole experiments.")
    parser.add_argument("--config", type=Path, default=Path("configs/experiments.json"))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))

    for dataset in config["datasets"]:
        dataset_dir = Path("datasets/processed") / dataset
        graph = dataset_dir / "edges.txt"
        truth = dataset_dir / "ground_truth.tsv"
        algorithms = config.get("dataset_algorithms", {}).get(
            dataset, config["algorithms"]
        )
        for algorithm in algorithms:
            for seed in config["seeds"]:
                output = Path("results") / dataset / algorithm / f"seed_{seed}"
                evaluation = output / "evaluation.json"
                if evaluation.exists() and not args.force:
                    print(f"Skipping completed run: {output}")
                    continue

                if algorithm == "blackhole":
                    options = config["blackhole"]
                    command = [
                        sys.executable,
                        "scripts/run_blackhole.py",
                        "--graph",
                        graph,
                        "--output",
                        output,
                        "--dimension",
                        str(options["dimension"]),
                        "--alpha",
                        str(options["alpha"]),
                        "--min-pts",
                        str(options["min_pts"]),
                        "--pruning",
                        str(options["pruning"]),
                        "--seed",
                        str(seed),
                    ]
                elif algorithm == "louvain":
                    command = [
                        sys.executable,
                        "scripts/run_louvain.py",
                        "--graph",
                        graph,
                        "--output",
                        output,
                        "--resolution",
                        str(config["louvain"]["resolution"]),
                        "--seed",
                        str(seed),
                    ]
                elif algorithm in {"infomap", "labelprop", "spectral", "fr_kmeans"}:
                    options = config["paper_baselines"]
                    command = [
                        sys.executable,
                        "scripts/run_paper_baseline.py",
                        "--algorithm",
                        algorithm,
                        "--graph",
                        graph,
                        "--output",
                        output,
                        "--seed",
                        str(seed),
                        "--infomap-trials",
                        str(options["infomap_trials"]),
                        "--fr-iterations",
                        str(options["fr_iterations"]),
                    ]
                    if truth.exists():
                        command.extend(["--ground-truth", truth])
                else:
                    raise ValueError(f"Unknown algorithm: {algorithm}")
                run(command)

                evaluation_command = [
                    sys.executable,
                    "scripts/evaluate.py",
                    "--graph",
                    graph,
                    "--prediction",
                    output / "communities.tsv",
                    "--output",
                    evaluation,
                ]
                if truth.exists():
                    evaluation_command.extend(["--ground-truth", truth])
                run(evaluation_command)


if __name__ == "__main__":
    main()
