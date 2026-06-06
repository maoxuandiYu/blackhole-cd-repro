#!/usr/bin/env python3
from pathlib import Path

import pandas as pd


def main():
    results = pd.read_csv("results/summary.csv")
    grouped = (
        results.groupby(["dataset_group", "mu", "algorithm"], dropna=False)
        .agg(
            runs=("seed", "count"),
            nmi_mean=("nmi_all", "mean"),
            nmi_std=("nmi_all", "std"),
            ari_mean=("ari_all", "mean"),
            ari_std=("ari_all", "std"),
            modularity_mean=("modularity", "mean"),
            conductance_mean=("weighted_conductance", "mean"),
            time_mean=("total_seconds", "mean"),
            time_std=("total_seconds", "std"),
            noise_mean=("noise_ratio", "mean"),
        )
        .reset_index()
    )
    grouped.to_csv("results/statistics.csv", index=False)

    sensitivity_path = Path("results/sensitivity/summary.csv")
    if sensitivity_path.exists():
        sensitivity = pd.read_csv(sensitivity_path)
        sensitivity_grouped = (
            sensitivity.groupby(["parameter", "value"])
            .agg(
                runs=("seed", "count"),
                nmi_mean=("nmi_all", "mean"),
                nmi_std=("nmi_all", "std"),
                ari_mean=("ari_all", "mean"),
                ari_std=("ari_all", "std"),
                noise_mean=("noise_ratio", "mean"),
                time_mean=("total_seconds", "mean"),
            )
            .reset_index()
        )
        sensitivity_grouped.to_csv("results/sensitivity/statistics.csv", index=False)

    print(f"Wrote {len(grouped)} aggregate rows to results/statistics.csv")


if __name__ == "__main__":
    main()
