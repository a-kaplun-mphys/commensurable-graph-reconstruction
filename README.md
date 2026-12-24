# Commensurable Graph Reconstruction

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![Platform: Windows | Linux](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-lightgrey)

**Finds a metric graph from its boundary response, step by step and in exact arithmetic.** Supplementary software of the article

> A. Kaplun. *Reconstruction of Kirchhoff graphs with commensurable edge lengths from the boundary response and the eikonal algebra.*

![The window: the main example of the article after Step 4](docs/images/window.png)

A short pulse is sent into one of the free ends of a network, and the pulses which arrive at all free ends are recorded. The program finds the network from this record: the vertices, the edges, their lengths, and how they are
connected. All lengths have to be multiples of one step h. No other condition is needed: cycles, loops, parallel edges and *hidden vertices*, to which neither a free end nor a tree is attached, are admitted.

- **One graph or all graphs.** The solution need not be unique. If the search comes to its end, the program has found *all* graphs with the given response in this class (Theorem 1 of the article), so it decides whether a graph is determined by its response.
- **Every step can be seen**: what is used, computed, found and checked, with all numbers, including the choices which were rejected.
- **45 examples**: those of the article, well-known graphs, molecules, and unknown graphs of which only the response is shown.
- **Random graphs** of nine kinds with many options, graphs with a desired property, and series with statistics.
- **Reports** with pictures as a web page, for LaTeX, or as text; every picture as SVG or TikZ.
- **Two methods**: the space of the vertices, as in the article, and leaf peeling (S. Avdonin, P. Kurasov) as a comparison.

## Documentation

The [documentation](docs/README.md) is also a page of the program (F1).

| | |
|---|---|
| [First steps](docs/1-first-steps.md) | starting the program, the main example, your own graph |
| [The window](docs/2-the-window.md) | every page, button and option |
| [The method](docs/3-the-method.md) | the data, Steps 1–4, leaf peeling, what is guaranteed |
| [Examples](docs/4-examples.md) | the library, and what each example shows |
| [Random graphs](docs/5-random-graphs.md) | kinds, options, series |
| [Reports and files](docs/6-reports-and-files.md) | reports, pictures, formats of the files |
| [Command line and Python](docs/7-command-line-and-python.md) | without the window |
| [The program and the article](docs/8-the-article.md) | what belongs to which section |
| [Questions and problems](docs/9-questions.md) | long searches, messages, limits |
| [License and credits](docs/license-and-credits.md) | MIT License; the libraries |

## Starting

**Windows, without Python.** Download `CommensurableReconstruction-<version>.exe` from the page [Releases](https://github.com/a-kaplun-mphys/commensurable-graph-reconstruction/releases) and start it. It is one file; nothing has to be installed.

**From the source code**, with Python 3.10 or newer with Tk:

```bash
git clone https://github.com/a-kaplun-mphys/commensurable-graph-reconstruction.git
cd commensurable-graph-reconstruction
python -m pip install -r requirements.txt
python main.py                                                   # the window
python -m commensurable.procedure --example three --all          # without the window
```

From other programs:

```python
from commensurable.procedure import from_graph, load_edges, reconstruct

data = {"edges": [{"a": "g1", "b": "x", "length": "2"}, {"a": "x", "b": "x", "length": "4"}]}
run = reconstruct(from_graph(load_edges(data)), wanted=None)     # wanted=1: stop at the first graph
print(run.complete, [solution.found.edges for solution in run.solutions])
```

**Making the executable.** `build.bat`, or `python build_exe.py` after `python -m pip install -r requirements.txt -r requirements-build.txt`, makes `dist/CommensurableReconstruction-<version>.exe`. It is tested once after it is built.

**Tests.** `python -m commensurable.tests` (one to two minutes), with `--full` also the enumerations of the article.

## Contents

| File or folder | Purpose |
|---|---|
| `main.py` | entry point of the program |
| `commensurable/` | the program; its modules are listed in the [documentation](docs/7-command-line-and-python.md#the-modules) |
| `docs/` | the documentation; `build_docs.py` makes its pictures and the list of the examples |
| [`article/`](article/README.md) | scripts which compute every number, table and example of the article again and check its statements numerically, with their results |
| `build_exe.py`, `build.bat`, `pyinstaller_hooks/` | the executable |
| `build_native.py` | compiles the inner loop of Step 4 (`commensurable/native/listing.c`); the libraries for Windows and Linux are included |
| `build_icon.py` | the icon |

The changes are listed in [CHANGELOG.md](CHANGELOG.md). If you use the program, please cite it and the article, see [CITATION.cff](CITATION.cff) or the page *About*.

## Credits and license

The program is written by [Aleksandr Kaplun](https://a-kaplun-mphys.github.io/) and released under the [MIT License](LICENSE). It uses python-flint (FLINT, GMP, MPFR), SymPy and mpmath; their licenses are listed in
[License and credits](docs/license-and-credits.md).
