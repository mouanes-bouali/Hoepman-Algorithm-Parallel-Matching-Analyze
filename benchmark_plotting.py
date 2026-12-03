"""Shared parsing and plotting helpers for the benchmark analysis scripts.

Author: Mouanes Bouali, VUT FIT Brno, xboualm00
Created with help from AI (claude LLM).

This module reads the graph and timing details from result files, keeps the
measurements in a common format, writes summary CSV files, and creates the
vertex- and edge-scaling charts used by the command-line scripts.
"""

from __future__ import annotations

import csv
import re
import statistics
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

try:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import NullFormatter
except ModuleNotFoundError as error:
    raise SystemExit(
        "Matplotlib is required. Install it with: "
        "python -m pip install -r requirements-plot.txt"
    ) from error

PLOT_WIDTH_INCHES = 6.7
PLOT_HEIGHT_INCHES = 6.7
plt.rcParams.update(
    {
        "figure.figsize": (PLOT_WIDTH_INCHES, PLOT_HEIGHT_INCHES),
        "font.size": 8,
        "axes.labelsize": 8,
        "axes.titlesize": 8,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "legend.fontsize": 7,
        "lines.linewidth": 1.2,
        "lines.markersize": 3,
        "axes.grid": True,
        "grid.alpha": 0.3,
        "figure.constrained_layout.use": True,
    }
)

NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
GRAPH_RE = re.compile(
    r"Graph\s*:\s*Vertices\s*=\s*(\d+)\s+and\s+Edges\s*=\s*(\d+)",
    re.IGNORECASE,
)
SEQUENTIAL_RE = re.compile(
    rf"(?:Seqential|Sequential)\s+Results:\s*time:\s*({NUMBER})\s*ms",
    re.IGNORECASE,
)
PARALLEL_RE = re.compile(
    rf"Parallel\s+Results:\s*time:\s*({NUMBER})\s*ms"
    r".*?Number\s+of\s+Thread:\s*(\d+)"
    r".*?Size\s+of\s+chunk:\s*(\d+)"
    r"(?:.*?Rounds:\s*(\d+))?",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ParallelRun:
    elapsed_ms: float
    threads: int
    chunk_size: int
    rounds: int | None


@dataclass
class Benchmark:
    path: Path
    family: str
    vertices: int | None
    edges: int | None
    sequential_ms: float | None
    runs: list[ParallelRun]

    @property
    def edges_per_vertex(self) -> float | None:
        if not self.vertices or self.edges is None:
            return None
        return self.edges / self.vertices

    @property
    def simple_graph_density(self) -> float | None:
        if not self.vertices or self.edges is None or self.vertices < 2:
            return None
        return (2 * self.edges) / (self.vertices * (self.vertices - 1))


def parse_result_file(path: Path) -> Benchmark:
    vertices = None
    edges = None
    sequential_ms = None
    runs = []

    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if match := GRAPH_RE.search(line):
            vertices, edges = map(int, match.groups())
        if match := SEQUENTIAL_RE.search(line):
            sequential_ms = float(match.group(1))
        if match := PARALLEL_RE.search(line):
            elapsed_ms, threads, chunk_size, rounds = match.groups()
            runs.append(
                ParallelRun(
                    elapsed_ms=float(elapsed_ms),
                    threads=int(threads),
                    chunk_size=int(chunk_size),
                    rounds=int(rounds) if rounds is not None else None,
                )
            )

    return Benchmark(
        path=path,
        family=path.parent.name,
        vertices=vertices,
        edges=edges,
        sequential_ms=sequential_ms,
        runs=runs,
    )


def add_runtime_series(
    axis: plt.Axes,
    benchmarks: list[Benchmark],
    chunk_size: int,
    x_value,
) -> None:
    series: dict[str, list[tuple[int, float]]] = defaultdict(list)

    for benchmark in benchmarks:
        if benchmark.vertices is None or benchmark.edges is None:
            continue
        x = x_value(benchmark)
        if x is None or x <= 0:
            continue
        if benchmark.sequential_ms is not None and benchmark.sequential_ms > 0:
            series["Sequential"].append((x, benchmark.sequential_ms))

        by_thread: dict[int, list[float]] = defaultdict(list)
        for run in benchmark.runs:
            if run.chunk_size == chunk_size and run.elapsed_ms > 0:
                by_thread[run.threads].append(run.elapsed_ms)
        for threads, times in by_thread.items():
            label = f"{threads} thread" + ("" if threads == 1 else "s")
            series[label].append((x, statistics.median(times)))

    preferred_order = ["Sequential"] + sorted(
        (key for key in series if key != "Sequential"),
        key=lambda label: int(label.split()[0]),
    )
    for label in preferred_order:
        points = sorted(series[label])
        x_values = [point[0] for point in points]
        y_values = [point[1] for point in points]
        axis.plot(x_values, y_values, marker="o", label=label)


def create_chunk_figure() -> tuple[plt.Figure, list[plt.Axes], plt.Axes]:
    figure = plt.figure(
        figsize=(PLOT_WIDTH_INCHES, PLOT_HEIGHT_INCHES),
        constrained_layout=True,
    )
    grid = figure.add_gridspec(3, 2, height_ratios=(1, 1, 0.12))
    first_axis = figure.add_subplot(grid[0, 0])
    axes = [first_axis]
    for row, column in ((0, 1), (1, 0), (1, 1)):
        axes.append(figure.add_subplot(grid[row, column], sharey=first_axis))
    legend_axis = figure.add_subplot(grid[2, :])
    legend_axis.set_axis_off()
    return figure, axes, legend_axis


def add_shared_legend(axes: list[plt.Axes], legend_axis: plt.Axes) -> None:
    handles, labels = axes[0].get_legend_handles_labels()
    legend_axis.legend(
        handles,
        labels,
        loc="center",
        ncol=len(labels),
        frameon=False,
        fontsize=7,
    )


def density_groups(
    benchmarks: list[Benchmark], relative_tolerance: float = 0.02
) -> list[tuple[float, list[Benchmark]]]:
    """Group near-equal E/V ratios so vertex scaling holds density roughly fixed."""
    eligible = sorted(
        (b for b in benchmarks if b.edges_per_vertex is not None),
        key=lambda b: b.edges_per_vertex,
    )
    groups: list[list[Benchmark]] = []

    for benchmark in eligible:
        density = benchmark.edges_per_vertex
        matching_group = None
        for group in groups:
            center = statistics.fmean(b.edges_per_vertex for b in group)
            if abs(density - center) / max(abs(center), 1e-12) <= relative_tolerance:
                matching_group = group
                break
        if matching_group is None:
            groups.append([benchmark])
        else:
            matching_group.append(benchmark)

    return [
        (statistics.fmean(b.edges_per_vertex for b in group), group)
        for group in groups
    ]


def plot_vertex_scaling(
    benchmarks: list[Benchmark], output_dir: Path, chunk_sizes: list[int]
) -> int:
    count = 0
    by_family: dict[str, list[Benchmark]] = defaultdict(list)
    for benchmark in benchmarks:
        by_family[benchmark.family].append(benchmark)

    for family, family_benchmarks in by_family.items():
        for density, group in density_groups(family_benchmarks):
            if len({b.vertices for b in group}) < 3:
                continue
            group_chunks = sorted(
                set(chunk_sizes)
                & {run.chunk_size for benchmark in group for run in benchmark.runs}
            )
            if not group_chunks:
                continue

            figure, axes, legend_axis = create_chunk_figure()
            for index, chunk_size in enumerate(group_chunks):
                axis = axes[index]
                add_runtime_series(
                    axis, group, chunk_size, lambda benchmark: benchmark.vertices
                )
                axis.set_xscale("log")
                axis.set_yscale("log")
                axis.set(
                    title=f"Chunk size {chunk_size}",
                    xlabel="Vertices (V)",
                    ylabel="Runtime (ms)",
                )
                axis.grid(True, which="both", alpha=0.3)

            for axis in axes[len(group_chunks) :]:
                axis.set_visible(False)
            add_shared_legend(axes, legend_axis)
            figure.suptitle(
                f"{family}: runtime vs vertices at E/V ≈ {density:.3g}"
            )
            figure.supxlabel(f"Graph type: {family}", fontweight="bold")

            safe_density = f"{density:.3g}".replace(".", "_")
            output_path = (
                output_dir
                / "vertex_scaling"
                / f"{family}_EperV_{safe_density}.pdf"
            )
            output_path.parent.mkdir(parents=True, exist_ok=True)
            figure.savefig(output_path)
            plt.close(figure)
            print(f"Created {output_path}")
            count += 1

    return count


def plot_density_scaling(
    benchmarks: list[Benchmark], output_dir: Path, chunk_sizes: list[int]
) -> int:
    count = 0
    by_family_and_vertices: dict[tuple[str, int], list[Benchmark]] = defaultdict(list)
    for benchmark in benchmarks:
        if benchmark.vertices is not None:
            by_family_and_vertices[(benchmark.family, benchmark.vertices)].append(
                benchmark
            )

    for (family, vertices), group in by_family_and_vertices.items():
        if len({b.edges for b in group}) < 3:
            continue
        group_chunks = sorted(
            set(chunk_sizes)
            & {run.chunk_size for benchmark in group for run in benchmark.runs}
        )
        if not group_chunks:
            continue

        figure, axes, legend_axis = create_chunk_figure()
        for index, chunk_size in enumerate(group_chunks):
            axis = axes[index]
            add_runtime_series(
                axis, group, chunk_size, lambda benchmark: benchmark.edges_per_vertex
            )
            axis.set_xscale("log")
            axis.set_yscale("log")
            axis.set(
                title=f"Chunk size {chunk_size}",
                xlabel="E/V",
                ylabel="Runtime (ms)",
            )
            axis.grid(True, which="both", alpha=0.3)
            density_ticks = sorted(
                benchmark.edges_per_vertex
                for benchmark in group
                if benchmark.edges_per_vertex is not None
            )
            axis.set_xticks(density_ticks)
            axis.set_xticklabels([f"{density:.3g}" for density in density_ticks])
            axis.xaxis.set_minor_formatter(NullFormatter())

        for axis in axes[len(group_chunks) :]:
            axis.set_visible(False)
        add_shared_legend(axes, legend_axis)
        figure.suptitle(f"{family}: runtime vs E/V")
        figure.supxlabel(f"Graph type: {family}", fontweight="bold")

        output_path = (
            output_dir
            / "density_scaling"
            / f"{family}_V_{vertices}.pdf"
        )
        output_path.parent.mkdir(parents=True, exist_ok=True)
        figure.savefig(output_path)
        plt.close(figure)
        print(f"Created {output_path}")
        count += 1

    return count


def write_summary_csv(benchmarks: list[Benchmark], output_path: Path) -> None:
    fieldnames = [
        "graph_family",
        "vertices",
        "edges",
        "edges_per_vertex",
        "simple_graph_density",
        "algorithm",
        "threads",
        "chunk_size",
        "runtime_ms",
        "rounds",
        "source_file",
    ]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for benchmark in benchmarks:
            common = {
                "graph_family": benchmark.family,
                "vertices": benchmark.vertices,
                "edges": benchmark.edges,
                "edges_per_vertex": benchmark.edges_per_vertex,
                "simple_graph_density": benchmark.simple_graph_density,
                "source_file": str(benchmark.path),
            }
            if benchmark.sequential_ms is not None:
                writer.writerow(
                    {
                        **common,
                        "algorithm": "sequential",
                        "runtime_ms": benchmark.sequential_ms,
                    }
                )
            for run in benchmark.runs:
                writer.writerow(
                    {
                        **common,
                        "algorithm": "parallel",
                        "threads": run.threads,
                        "chunk_size": run.chunk_size,
                        "runtime_ms": run.elapsed_ms,
                        "rounds": run.rounds,
                    }
                )


def load_benchmarks(results_dir: Path) -> list[Benchmark]:
    benchmarks = []
    for path in sorted(results_dir.rglob("*.txt")):
        try:
            benchmark = parse_result_file(path)
        except (OSError, UnicodeError) as error:
            print(f"Skipping {path}: {error}", file=sys.stderr)
            continue
        if not benchmark.runs:
            print(f"Skipping {path}: no parallel results found", file=sys.stderr)
            continue
        if benchmark.vertices is None or benchmark.edges is None:
            print(f"Skipping {path}: graph size metadata is missing", file=sys.stderr)
            continue
        benchmarks.append(benchmark)
    return benchmarks


def resolve_chunk_sizes(
    benchmarks: list[Benchmark], requested_chunks: list[int] | None
) -> list[int]:
    available_chunks = sorted(
        {run.chunk_size for benchmark in benchmarks for run in benchmark.runs}
    )
    if requested_chunks is None:
        return available_chunks
    if any(size <= 0 for size in requested_chunks):
        raise ValueError("chunk sizes must be positive")

    requested = set(requested_chunks)
    selected = sorted(requested & set(available_chunks))
    missing = sorted(requested - set(available_chunks))
    if missing:
        print(f"Warning: no result data for chunk sizes {missing}", file=sys.stderr)
    if not selected:
        raise ValueError("none of the requested chunk sizes exist in the results")
    return selected


