# Hoepman Algorithm Parallel Matching Analyze
The code base is a project for Graph thoery course of Brno ... and the subject is: Comparison between hoepma's algorithm in sequential and parallel.
- It generates graphs and saves them in "GeneratedGraphs" folder.
- It runs hoepman's algorithm versions on each generated graph, and saves the runtime and memory usage results in "TestResults" folder.
- it have also a plot benchmark using pythong to generate linear charts of the results, and they are saved at "TestResults/edge-scaling" and "TestResults/vertex-scaling"
-The project documentation can be found in the "docs" folder.
-the test results and the generated graphs are uploaded in The fit student cloud in the "Hoepman Algorithm Parallel Matching Analyze" folder .
(it is recommended to have the generated graphs in their path, to reduce the creating time)
## Build and run the C++ program

The Makefile uses `g++` with C++17 and OpenMP. On Windows with MinGW, run
commands using `mingw32-make`:

```powershell
mingw32-make
mingw32-make test
mingw32-make run
```

On Merlin or another Linux system, use `make` from the VS Code Remote-SSH
terminal:

```sh
make
make test
make run
```

The `run` and `generate` targets execute from the directory containing the
Makefile, so graph and result paths stay within the project even if `make` is
invoked from another working directory. The executable suffix is selected for
the current platform.

`run` analyzes graph files that already exist in `GeneratedGraphs/`; it does
not generate graphs. To generate the configured benchmark graphs explicitly,
run `mingw32-make generate` on Windows or `make generate` on Merlin/Linux.
Generation uses fixed random seeds, making fresh graphs repeatable for the same
settings. Existing graph files are preserved instead of overwritten, so remove
or move old files yourself if you want to regenerate them. The file format is
the vertex count on the first line, followed by one `u v weight` edge per line.
The configured generation sweep uses 128,000 vertices and includes BA graphs,
so graph generation can take a long time; it is never part of `make run` or
`make test`.

Use `make` for these targets on Merlin/Linux or `mingw32-make` on Windows.
The `test` target runs algorithm tests on in-memory graphs and does not generate
graph files. `test-generator` runs generator tests, which write small sample
graphs under `GeneratedGraphs/`; use `test-all` to run both sets.

## Plot benchmark results

Install the plotting dependency, then run only the analysis you need. The
shared `benchmark_plotting.py` file contains reusable helpers; run one of the
two focused scripts:

```powershell
python -m pip install -r requirements-plot.txt
python plot_vertex_scaling.py --chunk-sizes 16 64 1024 16384
python plot_edge_scaling.py --chunk-sizes 16 64 1024 16384
```

Both scripts accept `--chunk-sizes`; omit it to use every chunk size recorded in
the results. Each chart shows chunk sizes 16, 64, 1024, and 16384 in a 2×2
layout, with one shared legend for thread-count colors. All panels share the
same runtime-axis scale for direct chunk-size comparison. The vertex script
compares `V` at approximately fixed `E/V`; the edge script compares runtime
against `E/V` at fixed `V`. PDF charts and CSV files are saved under
`TestResults/vertex-scaling` and `TestResults/edge-scaling`.

Both use log-log axes. The CSV includes vertex count, edge count, `E/V`,
conventional simple-graph density, thread count, chunk size, runtime, and
rounds.

