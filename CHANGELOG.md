# Changelog of Commensurable Graph Reconstruction

The version is stored in `commensurable/version.py`. Up to the version 2.0.0 the program was a part of the project
[graph_propagation](https://github.com/a-kaplun-mphys/graph_propagation).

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
