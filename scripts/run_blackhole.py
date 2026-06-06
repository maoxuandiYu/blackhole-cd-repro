#!/usr/bin/env python3
import argparse
import json
import re
import subprocess
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Run the reproduced BlackHole binary.")
    parser.add_argument("--binary", type=Path, default=Path("blackhole/blackhole.exe"))
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--dimension", type=int, default=2)
    parser.add_argument("--alpha", type=float, default=0.01)
    parser.add_argument("--min-pts", type=int, default=5)
    parser.add_argument("--pruning", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    binary = args.binary.resolve()
    graph = args.graph.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    embedding = (args.output / "embedding.tsv").resolve()
    command = [
        str(binary),
        str(graph),
        str(args.dimension),
        str(args.alpha),
        str(args.min_pts),
        str(args.pruning),
        str(args.seed),
        str(embedding),
    ]

    start = time.perf_counter()
    completed = subprocess.run(command, capture_output=True, text=True)
    total_seconds = time.perf_counter() - start
    (args.output / "stdout.log").write_text(completed.stdout, encoding="utf-8")
    (args.output / "stderr.log").write_text(completed.stderr, encoding="utf-8")
    if completed.returncode != 0:
        raise RuntimeError(
            f"BlackHole failed with exit code {completed.returncode}: {completed.stderr}"
        )

    generated = sorted(args.output.glob("embedding.tsv_MinPts_*.dat"))
    if len(generated) != 1:
        raise RuntimeError(f"Expected one generated community file, found {len(generated)}")
    with generated[0].open(encoding="utf-8") as source, (
        args.output / "communities.tsv"
    ).open("w", encoding="utf-8", newline="\n") as target:
        for line in source:
            parts = line.split()
            if len(parts) >= 2:
                target.write(f"{parts[0]}\t{parts[1]}\n")
    generated[0].unlink()

    reported_times = [float(value) for value in re.findall(r"Time\s*:\s*([0-9.]+)", completed.stdout)]
    runtime = {
        "algorithm": "blackhole",
        "seed": args.seed,
        "embedding_seconds_reported": reported_times[0] if reported_times else None,
        "clustering_seconds_reported": reported_times[1] if len(reported_times) > 1 else None,
        "total_seconds": total_seconds,
    }
    (args.output / "runtime.json").write_text(
        json.dumps(runtime, indent=2), encoding="utf-8"
    )
    config = vars(args).copy()
    config["binary"] = str(binary)
    config["graph"] = str(graph)
    config["output"] = str(args.output.resolve())
    (args.output / "config.json").write_text(
        json.dumps(config, indent=2), encoding="utf-8"
    )
    print(json.dumps(runtime))


if __name__ == "__main__":
    main()
