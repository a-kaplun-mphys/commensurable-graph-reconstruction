# Changelog of Commensurable Graph Reconstruction

The version is stored in `commensurable/version.py`. Up to the version 2.0.0 the program was a part of the project
[graph_propagation](https://github.com/a-kaplun-mphys/graph_propagation).

## [2.9.0] – 2026-12-23

### Changed
- Step 4 is several times **faster**; the graphs found, their order and the numbers of the partial graphs are the same.
  - The inner loop, the list of the possible vertices of a layer, is compiled code (C, `commensurable/native`). The libraries for Windows and Linux are included.
    Without a library, or if the numbers may be too large for 128 bits, the Python code is used.
  - The edges inside a layer are searched in integers instead of fractions.
  - The memory management of Python (garbage collection) does not look through the record of the search again and again.

### Added
- `--python-only` on the command line; the window About says which code is used.
- `build_native.py` compiles the C code. The test `test_native` compares both codes.

## [2.8.0] – 2026-12-23

### Added
- Small valences first: the **first bound** of the valences can be chosen (a number in the window, `--start-valence` on the command line). The search begins
  with all the valences up to it, then the bound grows by one each time.

### Changed
- The choices of a layer are listed with the bounds M, M + 1, …, 8, and then all at once (before: 2, 3, 4, 5, 6, 8, and then all at once).

## [2.7.0] – 2026-12-23

### Added
- Option **small valences first** for Step 4 (`--small-first` on the command line): the partial graphs are considered in the order of increasing largest
  valence of the new vertices, so the expensive part with large valences comes last. The graphs found are the same. In this order the
  choices of a layer are listed in integers, with an additional test of the denominators, and states without a solution are remembered.
- If such a search is stopped, the program says up to which valence it is complete.
- Tests which compare both orders.

## [2.6.0] – 2026-12-23

### Added
- **Vertices with a type**: "+ Boundary" and "+ Interior" add a vertex with the next free name (g1, g2, … and v1, v2, …, as in Metric Graph Propagation) or
  with a chosen one. A list shows all the vertices with their types; a type can be changed there. The reconstruction does not start, and an error
  explains why, if a boundary vertex has not exactly one edge or an interior one has less than two. Such vertices are marked in the list and in the picture: red if there are too many edges, brown if some are missing.
- The types are saved in graph files and checked when a file is used, also on the command line.

### Fixed
- An unfinished graph which consists of separate parts is drawn correctly.

## [2.5.0] – 2026-12-23

### Added
- **Leaf peeling** (S. Avdonin, P. Kurasov) as a second method, chosen in the window or by `--method peeling`. The boundary edges are read off the first
  returns, sheaves are removed one after another, and the data are recalculated for the smaller graph, in exact arithmetic. Trees are found
  completely; with cycles the peeling stops at the core, and Steps 3 and 4 go on from the recalculated data. All its steps are shown in
  the tabs Procedure and Details as well. Red bars across the edges show exactly where the peeling stops; the part found by it and the
  rest have different colours and their lengths are given.
- Tests which compare both methods: the same graphs, and the same numbers Φ for the core.

### Changed
- If all the edges are found before Step 3 (a tree, for example), the program says at once that there is no other graph.

## [2.4.0] – 2026-12-23

### Changed
- **One numbering of the layers** everywhere. A partial graph has one number for every layer (3.1.2: the choices 3, 1, 2 in the layers 1, 2, 3), the
  same in the tabs Procedure, Details and All graphs, in the report and in the saved record. Repetitions refer to the number they repeat; vertices for
  which no edges inside the layer fit are listed separately. So the numbers of the first layer in the main example are 1–10, as in the article.
- The vertices of the layer j are called yj.1, yj.2, … instead of being counted through all the layers.
- The tab Procedure shows every layer as a step of its own; before, layers in which edges only go on were joined to the next one.

## [2.3.0] – 2026-12-23

### Added
- Random graphs: two options, **allow loops** (edges from a vertex to itself) and **allow multiple edges** (several edges between the same two
  vertices). If something is forbidden, the graph is still built directly, for all the numbers for which there is one; otherwise the window says
  why there is none. In Python: `random_graph(..., loops=False, multiple=False)`. If both are allowed, the graphs are the same as before.

## [2.2.0] – 2026-12-23

### Added
- Tab **All graphs**: pictures of all the graphs found, also while the search is still running, with their relation to the given graph (the same,
  related by gluing, not related by gluing) and the families of graphs with one reduced graph. A click chooses the graph which the other
  tabs show; a graph can be saved and opened as a given graph.
- Tab **Details**: the whole record of the procedure as a tree. For every step: what is used, what is computed, what is found, what is checked, with all
  the numbers. In Step 4 all the choices of the layers are listed, the rejected ones with the reason, and the partial graph is drawn in layers.
  The record can be saved as a text; `--details` on the command line prints it.
- Option **Show every detail of the steps** for the tab Procedure.

### Changed
- The search for all graphs is faster if there are many of them: only graphs with equal lengths and valences are compared with each other.
- The text about Theorem 3 says that the graph is the only one *without hidden vertices*; graphs with hidden vertices may have the same response.

## [2.1.0] – 2026-12-22

### Added
- Separate project, supplementary to the article. The folder `article/` contains the scripts for all its computations and their results.
- Random graphs without limits on the numbers of vertices, cycles, boundary vertices and on the lengths. They are built directly, without
  trials, so there is no waiting and no failure if such graphs exist; the window says at once if they do not.

### Changed
- The steps, theorems and sections are named as in the article: Step 1 (R1), Step 2 (P), Step 3 (C), Step 4 (L).
- The response is computed in the background, and every stage can be stopped; the window does not freeze for large graphs.
- Faster linear algebra: a random graph with 20 interior vertices and the total length 97 is found in 6 s instead of 21 s.
- Quick drawing of large graphs; long lists of vertices are shortened.

## [2.0.0] – 2026-12-22

### Added
- **Search in layers** (L) for hidden vertices (`layers.py`): the unknown part is built outwards, one step h at a time, and
  every layer is tested at once by the pulses which go to it and back.
- **Find all graphs**: runs the search to its end and gives all the Kirchhoff graphs with the given step and
  response. The program says whether the search was complete, and whether the graph is unique.
- Time limit. Example with five hidden vertices. Command line option `--all`.
- Tests: completeness against brute force; random graphs with hidden vertices.

### Changed
- Graphs which are not visible from the boundary are reconstructed as well.
- Speed: a graph with three hidden vertices joined to each other took 37 s with the steps of 1.0.0 (without the limit named below) and now takes 0.02 s.

### Removed
- The steps (E), (B), (S) with sets of lengths, the limit on the size of a cluster, and an undocumented limit of about
  20 000 sets of lengths, because of which version 1.0.0 could report "no graph found" although there was one.

## [1.0.0] – 2026-12-22

First version: a separate program for graphs with commensurable edge lengths.

- The procedure (R1)–(R5) of the article in exact arithmetic (`python-flint`): passing (P), closing (C), edges (E),
  bundles (B), clusters of hidden vertices (S); every step is recorded with its numbers and the rejected lengths.
- Input: a graph with loops and parallel edges, or only the boundary response.
- Window with the tabs Given graph, Procedure, Response, Distances, Result; report; search for other graphs with
  the same response; reduced (glued) graphs.
- Checks of every graph found: the response, the total length, the conditions (V1)–(V3).
- Tests: the examples of the article and its complete enumerations of small graphs.
