# Commensurable Graph Reconstruction

Supplementary software of the article

> A. Kaplun. *Reconstruction of Kirchhoff graphs with commensurable edge lengths from the boundary response
> and the eikonal algebra.*

The project contains

* a program with a window which carries out the procedure of the article step by step for any graph with commensurable edge lengths;
* the scripts in [`article/`](article/README.md), which reproduce all the numbers, tables and examples of the article and check its statements
  numerically.

**Input:** a metric graph with commensurable edge lengths, or only its boundary response.
**Output:** a Kirchhoff graph with the same boundary and exactly the same response, and how it was found.

The program computes the response of the given graph. After that it uses only the response; the graph is looked
at again in the final comparison.

## The procedure

All the lengths are multiples of a step h, which is found automatically. The response is a list of pulses at
the times h, 2h, …, 2|Ω| + h.

| Step | What is done | In the article |
|---|---|---|
| 1 | The pulses give the space H with the operator A (the random walk on the graph divided into pieces of length h), one vector c_γ for every boundary vertex, and the total length. A vertex v is a vector of norm squared 1/valence. | Sections 4, 5.1 |
| 2, passing | A found vertex with one open edge: the rest of its equation ν A α_v = Σ m α_w is the vector of the next vertex. | Section 5.2 |
| 3, closing | The numbers F(k), pulses between found vertices through the unknown part. If all of them are explained by edges, these are the last edges. | Section 5.4 |
| 4, layers | Hidden vertices. The unknown part is built outwards in layers: the layer j contains the points at the distance j·h from the found vertices. | Section 5.5 |

The response gives the amplitudes (vectors, valences, tests); the eikonals give the times (distances to the
boundary, and which pulses have already returned from a layer). All the arithmetic is exact.

### The search in layers (Step 4)

The pulses F(2j−2) and F(2j−1) go j steps into the unknown part and back, so they depend only on the first j
layers. The first of them tests the new vertices (their valences and their edges to the previous layer), the second
one the edges inside the layer. So a wrong choice is dropped at once instead of after all the lengths have been
guessed. To save time, choices are excluded while the layer is being composed, independent parts of a layer are solved
separately, and partial graphs which differ only by an isomorphism are considered once.

**Order of the search.** Usually every choice is followed to its end before the next one is considered. With the option *small valences first* the
partial graphs are considered in the order of increasing largest valence of the new vertices: first all those with valences ≤ M, then the bound grows by
one each time. The number M is chosen in the window (2 at first, `--start-valence M` on the command line); if the hidden vertices are known to have
valences up to n, M = n is a natural choice. The number of the ways to divide the edges between new vertices grows quickly with the valences which are allowed,
so the expensive part comes last. The graphs found and the number of the partial graphs are the same in both orders. If the search is stopped, the program says up to which valence it is complete.

For 54 random graphs with 5–10 interior vertices, 1–3 boundary vertices and 6–8 cycles (at most 8 s for each):

| | usual order | small valences first |
|---|---|---|
| first graph | 53 of 54 found, 13 s together | 54 of 54 found, 11 s together |
| all graphs | 50 of 54 finished, 64 s together | 49 of 54 finished, 71 s together |

(M = 2.) For single graphs the usual order can be faster. Up to the valence 8 (or M, if it is larger) the choices of a
layer are listed anew for every bound. For larger valences they are listed once and only considered in this order, since repeated lists make the search
for all graphs much slower. The computations of the article use the usual order.

**Compiled code.** Most of the time goes into listing the possible vertices of a layer. This inner loop is written in C
(`commensurable/native/listing.c`) and works in integers of 128 bits; it makes the same tests as the Python code in `layers.py` and gives the same lists in the same order.
The compiled libraries for Windows and Linux (x86-64) are a part of the project, so no compiler is needed. On another system, or if the numbers may
become too large, the program uses the Python code by itself (`--python-only` does the same). For comparison, the version 2.8.0, without compiled code, found the first
graph in 51 (usual order, 53 s) and 53 cases (26 s), and finished the search for all graphs in 36 (185 s) and 39 cases (179 s). About → *The inner loop of Step 4* says which code is used. After a change of `listing.c` or for another system:
`python -m pip install ziglang`, then `python build_native.py` (or `--here`).

**Numbering.** It is the same in the window, in the report and in the saved record, and it follows the layers. A partial graph has one number
for every layer: 3.1 is the choice 1 of the layer 2 after the choice 3 of the layer 1, and 3.1.2 continues it by the choice 2 of the layer 3.
Only different partial graphs are numbered; a repetition refers to the number of the one it repeats. The vertices of the layer j are
yj.1, yj.2, …, for example y2.1.

### Second method: leaf peeling

As an option, the part of the graph near the boundary is found by the *leaf peeling* of S. Avdonin and P. Kurasov (Inverse problems for quantum trees,
Inverse Problems and Imaging 2 (2008), 1–21; P. Kurasov, Spectral Geometry of Graphs, Ch. 20) instead of Steps 1 and 2. For lengths which are multiples of h
the data are a matrix of power series in the delay z by the time h, so the method becomes exact algebra:

1. The reflections at the boundary are taken out of the response. The first returns show the boundary edges: their lengths, the valences of
   their ends, and which of them have a common end.
2. A *sheaf*, i.e. a vertex all of whose edges except one are boundary edges, is removed, and the data are recalculated for the smaller graph. This is
   repeated. A tree is found completely.
3. If there are cycles, the peeling stops at the *core* (in the pictures: red bars across the edges, the peeled part green, the rest blue). The recalculated data give the numbers F(k) of its unknown part, and Steps 3 and 4 go on from them.

The peeled part is the same for all the graphs with the given response, so both methods give the same set of graphs; the tests compare them. They are of
similar speed: peeling is faster if there are few boundary vertices and slower if there are many (about 20). The formulas are in the head of
`commensurable/peeling.py`. The vertex space is then computed only if graphs have to be compared with its help.

### What is guaranteed

* Every graph found has the given response (Theorem 1). The program also checks this by computing the response
  of the graph found, and checks the conditions (V1)–(V3) of Theorem 4.
* **Find all graphs** runs the search to its end. Then *all* the Kirchhoff graphs with lengths that are multiples of h
  and with the given response have been found (Theorem 1). If there is only one, the graph is determined by its
  response in this class. No assumption on the graph is needed (it need not be visible from the boundary).
* If every branching vertex of the cyclic part carries a tree or a boundary edge, Steps 1–3 suffice and the
  graph is the only one without hidden vertices which has this response (Theorem 3). Graphs with hidden vertices may have the same response.
* There is no limit on the number of the hidden vertices, but the time grows with it, above all if there are few
  boundary vertices. The search can be stopped, or a time limit can be set; the program always says whether the
  search was complete.

## The window

* **Setup**: examples, random graphs of any size (loops and multiple edges can be allowed or forbidden), vertices with
  a type (*+ Boundary*, *+ Interior*, named g1, g2, … and v1, v2, …) and edges (two vertex names and a length; loops and
  parallel edges are allowed). Vertices of valence one are the boundary; if the chosen type of a vertex does not
  agree with its valence, it is marked and the reconstruction does not start. Lengths: `2`, `0.7`, `5/3`, `3*sqrt(2)`;
  their ratios must be rational.
  **Method**: the vertex space or leaf peeling. **Small valences first**: the order of Step 4, with the first bound of the valences. **Reconstruct** (F5) finds one graph, **Find all graphs** all of
  them; **Stop** (Esc); time limit.
* **Given graph**: the picture; vertices can be dragged. Hidden vertices are orange.
* **Procedure**: the graph found so far, step by step (◀ ▶, slider, Play). Orange: found in this step; green: found before;
  dashed: open edges. On the right: what was computed in the step, the numbers F(k), and the table of
  the found vertices with valences and distances.
  *Every detail* shows the full record of the step instead of the short text.
* **Details**: the whole record as a tree. For every step, every vertex, every edge and every choice of a layer: what is **used**, what is
  **computed**, what is **found**, what is **checked**, with the numbers and the formulas of the article. In Step 4 the rejected choices
  are listed as well, with the reason, and the partial graph is drawn in layers. *Way to the graph* opens the choices which lead to
  the graph chosen, *Save the record* writes everything to a text file.
* **Response**: the given pulses (bars) and those of the graph found (rings).
* **Distances**: the eikonal coordinates of the found vertices.
* **Result**: both graphs, the checks and what the theorems say. Rings of one colour mark points with equal waves;
  *Glue the points with equal waves* shows the reduced graphs.
* **All graphs**: pictures of all the graphs found, filled while the search is running. Every picture says whether the graph is the given one, related
  to it by gluing, or not; graphs with the same reduced graph form a family. A click chooses the graph for the other tabs, a double click opens its steps.
* **Report**: a summary as text.

## Running from source

Python 3.10 or newer.

```bash
python -m pip install -r requirements.txt
python main.py                                       # the window
python -m commensurable.procedure graph.json         # report on stdout
python -m commensurable.procedure graph.json --all   # all the graphs with this response
python -m commensurable.procedure graph.json --all --details      # with the detailed record of every step
python -m commensurable.procedure graph.json --method peeling     # leaf peeling instead of Steps 1 and 2
python -m commensurable.procedure graph.json --small-first        # Step 4: small valences first
python -m commensurable.procedure graph.json --start-valence 4    # the same, beginning with all the valences up to 4
python -m commensurable.procedure --example "main example of the article (Figure 1)"
python -m commensurable.procedure graph.json --python-only        # without the compiled code
python -m commensurable.tests                        # tests (about 20 s); --full: also the enumerations of the article
```

From other programs:

```python
from commensurable.procedure import from_graph, load_edges, reconstruct

data = {"edges": [{"a": "g1", "b": "x", "length": "1"}, {"a": "x", "b": "x", "length": "4"}]}
run = reconstruct(from_graph(load_edges(data)), wanted=None)      # wanted=1: stop at the first graph
print(run.complete, [solution.found.edges for solution in run.solutions])
```

## Building the executable

`build.bat` (Windows) or `python build_exe.py` after `python -m pip install -r requirements.txt -r requirements-build.txt`. The result is
`dist/CommensurableReconstruction-<version>`, with the README and the change log. Every executable is tested once after it is built.

## Files

A graph file (the format of *Metric Graph Propagation*, the program for arbitrary graphs, is the same):

```json
{"edges": [{"a": "g1", "b": "x1", "length": "1"}, {"a": "x1", "b": "x1", "length": "4"}]}
```

The list `"vertices": [{"name": "g1", "type": "boundary"}, {"name": "x1", "type": "interior"}]` is optional. If it is given, the types are
compared with the valences.

A response file contains the step, the names of the boundary vertices and one matrix of pulses (receiver, source) for
every time h, 2h, … up to 2|Ω| + h at least (**File → Save response** writes one):

```json
{"response": {"step": "1", "boundary": ["g1"], "pulses": [[["0"]], [["-1/3"]], [["8/9"]]]}}
```

## Contents

| File | Purpose |
|---|---|
| `main.py` | entry point of the program |
| `commensurable/graphs.py` | lengths and step, core and hidden vertices, isometry, the response (direct problem) |
| `commensurable/exact.py` | exact numbers with square roots (for lengths like √2, 3√2) |
| `commensurable/space.py` | the space of the vertices from the pulses, eikonal coordinates |
| `commensurable/solver.py` | the procedure, Steps 1–4, with a record of every step |
| `commensurable/peeling.py` | the second method, leaf peeling |
| `commensurable/layers.py` | the search in layers (Step 4) |
| `commensurable/native/`, `build_native.py` | its inner loop in C, the compiled libraries, and the script which compiles them |
| `commensurable/procedure.py` | one run, comparison and checks, report, command line |
| `commensurable/details.py` | the detailed record: used, computed, found, checked |
| `commensurable/drawing.py`, `gui.py` | pictures and the window |
| `commensurable/examples.py` | examples and random graphs |
| `commensurable/tests.py` | tests |
| `article/` | computations of the article and their results |
| `build_exe.py`, `build.bat`, `pyinstaller_hooks/` | the executable |

## Credits

Aleksandr Kaplun, 2026
[About me - Aleksandr Kaplun](https://a-kaplun-mphys.github.io/)
