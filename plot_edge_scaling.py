"""Create runtime-versus-edge charts for graph families at fixed vertex counts.

Author: Mouanes Bouali, VUT FIT Brno, xboualm00
Created with help from AI (claude LLM).

The script loads benchmark result files, keeps groups with at least three edge
counts for the same graph family and vertex count, and plots the selected
chunk sizes with separate lines for thread counts. It also writes the parsed
measurements to a CSV file in the output directory.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path

from benchmark_plotting import (
    load_benchmarks,
    plot_density_scaling,
    resolve_chunk_sizes,
    write_summary_csv,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Plot runtime against edge count at fixed vertex counts. "
            "Panels show chunk sizes; lines show thread counts."
        )
    )
    parser.add_argument(
        "results_dir",
        nargs="?",
        type=Path,
        default=Path("TestResults"),
        help="directory containing result .txt files (default: TestResults)",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        type=Path,
        help="output directory (default: <results_dir>/edge-scaling)",
    )
    parser.add_argument(
        "--chunk-sizes",
        type=int,
        nargs="+",
        help="chunk sizes to include; default is every recorded chunk size",
    )
    arguments = parser.parse_args()

    results_dir = arguments.results_dir
    if not results_dir.is_dir():
        parser.error(f"not a results directory: {results_dir}")

    by_family_and_vertices = defaultdict(list)
    for benchmark in load_benchmarks(results_dir):
        by_family_and_vertices[(benchmark.family, benchmark.vertices)].append(
            benchmark
        )
    benchmarks = [
        benchmark
        for group in by_family_and_vertices.values()
        if len({item.edges for item in group}) >= 3
        for benchmark in group
    ]
    if not benchmarks:
        parser.error(
            "no fixed-vertex edge sweeps found; a graph family needs at least "
            "three edge counts at the same vertex count"
        )
    try:
        chunk_sizes = resolve_chunk_sizes(benchmarks, arguments.chunk_sizes)
    except ValueError as error:
        parser.error(str(error))

    output_dir = arguments.output_dir or results_dir / "edge-scaling"
    output_dir.mkdir(parents=True, exist_ok=True)
    write_summary_csv(benchmarks, output_dir / "benchmark_summary.csv")
    plot_count = plot_density_scaling(benchmarks, output_dir, chunk_sizes)
    if plot_count == 0:
        parser.error("no edge-scaling charts could be created for the selected chunks")

    print(f"Created {plot_count} edge-scaling chart(s) in {output_dir}")
    print(f"Full parsed measurements: {output_dir / 'benchmark_summary.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
