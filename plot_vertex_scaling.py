"""Create runtime-versus-vertex charts at approximately fixed graph density.

Author: Mouanes Bouali, VUT FIT Brno, xboualm00
Created with help from AI (claude LLM).

The script loads benchmark result files, groups measurements by graph family
and edge-to-vertex ratio, and plots groups with at least three vertex counts.
Selected chunk sizes are shown separately, with lines for thread counts. The
parsed measurements are also written to a CSV file in the output directory.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from benchmark_plotting import (
    load_benchmarks,
    plot_vertex_scaling as create_vertex_scaling_plots,
    resolve_chunk_sizes,
    write_summary_csv,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Plot runtime against vertex count at approximately fixed E/V. "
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
        help="output directory (default: <results_dir>/vertex-scaling)",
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

    benchmarks = load_benchmarks(results_dir)
    if not benchmarks:
        parser.error(f"no plot-ready result files found in {results_dir}")
    try:
        chunk_sizes = resolve_chunk_sizes(benchmarks, arguments.chunk_sizes)
    except ValueError as error:
        parser.error(str(error))

    output_dir = arguments.output_dir or results_dir / "vertex-scaling"
    output_dir.mkdir(parents=True, exist_ok=True)
    write_summary_csv(benchmarks, output_dir / "benchmark_summary.csv")
    plot_count = create_vertex_scaling_plots(benchmarks, output_dir, chunk_sizes)
    if plot_count == 0:
        parser.error(
            "no vertex-scaling groups found; each graph family/density needs "
            "at least three vertex counts"
        )

    print(f"Created {plot_count} vertex-scaling chart(s) in {output_dir}")
    print(f"Full parsed measurements: {output_dir / 'benchmark_summary.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
