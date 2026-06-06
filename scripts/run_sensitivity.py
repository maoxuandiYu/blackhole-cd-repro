#!/usr/bin/env python3
import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path


def safe_value(value):
    return str(value).replace(".", "p")


def run(command):
    print(" ".join(str(item) for item in command), flush=True)
    subprocess.run(command, check=True)


def main():
    parser = argparse.ArgumentParser(description="Run one-factor-at-a-time sensitivity tests.")
    parser.add_argument("--config", type=Path, default=Path("configs/sensitivity.json"))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    dataset = config["dataset"]
    dataset_dir = Path("datasets/processed") / dataset
    rows = []

    for parameter, values in config["parameters"].items():
        for value in values:
            settings = config["base"].copy()
            settings[parameter] = value
            for seed in config["seeds"]:
                output = (
                    Path("results/sensitivity")
                    / dataset
                    / parameter
                    / safe_value(value)
                    / f"seed_{seed}"
                )
                evaluation_path = output / "evaluation.json"
                if args.force or not evaluation_path.exists():
                    run(
                        [
                            sys.executable,
                            "scripts/run_blackhole.py",
                            "--graph",
                            dataset_dir / "edges.txt",
                            "--output",
                            output,
                            "--dimension",
                            str(settings["dimension"]),
                            "--alpha",
                            str(settings["alpha"]),
                            "--min-pts",
                            str(settings["min_pts"]),
                            "--pruning",
                            str(settings["pruning"]),
                            "--seed",
                            str(seed),
                        ]
                    )
                    run(
                        [
                            sys.executable,
                            "scripts/evaluate.py",
                            "--graph",
                            dataset_dir / "edges.txt",
                            "--prediction",
                            output / "communities.tsv",
                            "--ground-truth",
                            dataset_dir / "ground_truth.tsv",
                            "--output",
                            evaluation_path,
                        ]
                    )
                evaluation = json.loads(evaluation_path.read_text(encoding="utf-8"))
                runtime = json.loads((output / "runtime.json").read_text(encoding="utf-8"))
                rows.append(
                    {
                        "dataset": dataset,
                        "parameter": parameter,
                        "value": value,
                        "seed": seed,
                        "nmi_all": evaluation["nmi_all"],
                        "ari_all": evaluation["ari_all"],
                        "modularity": evaluation["modularity"],
                        "weighted_conductance": evaluation["weighted_conductance"],
                        "noise_ratio": evaluation["noise_ratio"],
                        "total_seconds": runtime["total_seconds"],
                    }
                )

    output_csv = Path("results/sensitivity/summary.csv")
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {output_csv}")


if __name__ == "__main__":
    main()
