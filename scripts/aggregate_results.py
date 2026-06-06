#!/usr/bin/env python3
import argparse
import csv
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Aggregate experiment JSON files into CSV.")
    parser.add_argument("--results", type=Path, default=Path("results"))
    parser.add_argument("--output", type=Path, default=Path("results/summary.csv"))
    args = parser.parse_args()

    rows = []
    for evaluation_path in sorted(args.results.glob("*/*/seed_*/evaluation.json")):
        run_dir = evaluation_path.parent
        dataset_dir = Path("datasets/processed") / run_dir.parents[1].name
        metadata_path = dataset_dir / "metadata.json"
        metadata = (
            json.loads(metadata_path.read_text(encoding="utf-8"))
            if metadata_path.exists()
            else {}
        )
        runtime = json.loads((run_dir / "runtime.json").read_text(encoding="utf-8"))
        evaluation = json.loads(evaluation_path.read_text(encoding="utf-8"))
        rows.append(
            {
                "dataset": run_dir.parents[1].name,
                "dataset_group": (
                    f"LFR-{metadata['nodes']}" if metadata.get("generator") else metadata.get("name")
                ),
                "mu": metadata.get("mu"),
                "algorithm": run_dir.parent.name,
                "seed": runtime["seed"],
                "nodes": evaluation["nodes"],
                "edges": evaluation["edges"],
                "total_seconds": runtime["total_seconds"],
                "algorithm_seconds": runtime.get(
                    "algorithm_seconds", runtime.get("embedding_seconds_reported")
                ),
                "nmi_all": evaluation.get("nmi_all"),
                "ari_all": evaluation.get("ari_all"),
                "nmi_non_noise": evaluation.get("nmi_non_noise"),
                "ari_non_noise": evaluation.get("ari_non_noise"),
                "modularity": evaluation["modularity"],
                "weighted_conductance": evaluation["weighted_conductance"],
                "community_count": evaluation["community_count"],
                "noise_ratio": evaluation["noise_ratio"],
            }
        )

    if not rows:
        raise SystemExit("No completed seed_* experiments found.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {args.output}")


if __name__ == "__main__":
    main()
