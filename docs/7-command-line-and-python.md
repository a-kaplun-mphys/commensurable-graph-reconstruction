# Command line and Python

## Command line

Run these commands in the folder of the project:

| Command | Meaning |
|---|---|
| `python main.py` | the window |
| `python main.py graph.json` | the window with this graph or response |
| `python main.py --version` | the version |
| `python -m commensurable.procedure graph.json` | finds one graph with this response and prints a report |
| `python -m commensurable.procedure graph.json --all` | finds all graphs with this response |
| `python -m commensurable.procedure --list` | the short names of all examples |
| `python -m commensurable.procedure --example three --all` | the same for an example |

Options of `commensurable.procedure`:

| Option | Meaning |
|---|---|
| `--all` | the search runs to its end |
| `--level short` | short report; `steps`: with the steps; `full`: with the whole record |
| `--details` | prints the record instead of a report |
| `--html FILE` | writes the report as a web page |
| `--latex FILE` | writes the report for LaTeX |
| `--method peeling` | leaf peeling instead of Steps 1 and 2 |
| `--finer N` | looks for graphs with the step h/N |
| `--small-first` | Step 4: small valences first |
| `--start-valence N` | the same, beginning with all valences up to N |
| `--time-limit S` | stops the search after S seconds |
| `--python-only` | without the compiled code |

A graph file or a response file can be given, see [Reports and files](6-reports-and-files.md#graph-files).

Random graphs: `python -m commensurable.random_graphs --help`, see [Random graphs](5-random-graphs.md#series).

Tests: `python -m commensurable.tests` (one to two minutes); with `--full` also the enumerations of the article.

## Python

One graph, all graphs with its response:

```
from commensurable.procedure import from_graph, load_edges, reconstruct

data = {"edges": [{"a": "g1", "b": "x", "length": "2"},
                  {"a": "x", "b": "x", "length": "4"}]}
run = reconstruct(from_graph(load_edges(data)), wanted=None)
print(run.complete, len(run.solutions))
for solution in run.solutions:
    print(solution.relation, solution.found.edges)
```

`wanted=1` stops at the first graph. The edges found are triples: two vertices and the length in steps; `run.h` is the step.

| Expression | Meaning |
|---|---|
| `from_graph(edges, finer=2)` | the response of the graph, for the class with the step h/2 |
| `from_response(data)` | a run with a given response, see [Response files](6-reports-and-files.md#response-files) |
| `run.pulses` | the matrices of the pulses |
| `run.solutions` | the graphs found; every one has `found`, `relation`, `checks`, `family` |
| `run.complete` | was the search finished |
| `run.families` | the graphs found in groups with the same reduced graph |
| `run.picture` | for a given graph: visible or not, the points with equal waves, the reduced graph |
| `run.method = "peeling"` | before `reconstruct`: leaf peeling |
| `run.order = "valence"` | before `reconstruct`: small valences first |

A time limit, and stopping from outside:

```
import time
from commensurable.solver import Control

end = time.time() + 10
reconstruct(run, Control(lambda: time.time() > end), wanted=None)
```

Reports and pictures:

```
from commensurable import report
from commensurable.examples import BY_KEY

example = BY_KEY["three"]
run = reconstruct(from_graph(load_edges(example.data())), wanted=None)
document = report.build(run, "steps", example.title, places=example.places)
open("three.html", "w", encoding="utf-8").write(report.to_html(document))
open("three.tex", "w", encoding="utf-8").write(report.to_latex(document))
```

Random graphs:

```
from commensurable.random_graphs import Options, make, find

graph = make(Options(kind="planar", interior=6, boundary=3, cycles=4, longest=4, seed=1))
graph, trials = find(Options(interior=4, boundary=2, cycles=4), "unrelated")
```

## The modules

| Module | Contents |
|---|---|
| `graphs.py`, `exact.py` | lengths, step, core, hidden vertices, isometries, the response; exact numbers with square roots |
| `space.py` | the space of the vertices |
| `solver.py`, `layers.py`, `native/` | Steps 1–4, the search in layers, its compiled inner loop |
| `peeling.py` | leaf peeling |
| `procedure.py` | one run: response, procedure, comparison, checks; command line |
| `details.py` | the record: used, computed, found, checked |
| `examples.py`, `random_graphs.py` | the library of examples, random graphs and series |
| `drawing.py`, `painting.py` | places of the vertices; all pictures, for the window, SVG and TikZ |
| `notation.py`, `report.py` | formulas in texts; reports |
| `window/`, `manual.py` | the window and this documentation |
| `version.py`, `licenses.py` | version, author, links; the texts of the licenses |
| `tests.py` | tests |
