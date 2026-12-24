# Changelog of Commensurable Graph Reconstruction

The version is stored in `commensurable/version.py`. The first public version is 3.0.0. The notes on the versions before it use the words, letters and numbers of earlier versions of the article.

## [3.0.0] – 2026-12-24

The first public version. The words, letters and numbers of steps, sections and figures are those of the final version of the article.

### The window
- A **new window** with pages for the graph, the procedure, the details, the response, the distances, the result, all graphs and the report. At the left side are the graph, the examples and the random graphs; the buttons which start
  the reconstruction are always visible. Texts and pictures are sharp on screens with a high resolution, and their size can be changed (Ctrl and + or −).
- **Procedure**: the scheme of Figure 2 can be clicked. **Details**: the search is drawn as a tree, as in Figure 8, and every partial graph in layers, as in Figure 6.
- **Graph**: the subdivided graph can be shown; vertices and edges have a menu of the right mouse button; **Undo** takes back changes, and
  the results stay if only the picture was changed.
- **Constructions**: another graph with the same eikonal algebra (Theorem 2), the graph with all equal points glued (Proposition 8), a boundary edge at every vertex (Theorem 3).
- Pages **Documentation** and **About**: version, author, links to GitHub and to the website, citation, data of the installation.

### Examples and random graphs
- A **library of 45 examples** in seven groups, with descriptions, the place in the article and the number of graphs with the same response: graphs which show one step each, well-known graphs, molecules, irrational lengths, and unknown
  graphs of which only the response is given.
- **Random graphs** of nine kinds (any graph, tree, regular, planar, bipartite, cactus, square and hexagonal lattice, the present graph with new lengths), with the number of hidden vertices, a bound for the valences, the places of the boundary
  edges, the distribution of the lengths, the step and the seed. Graphs with a **desired property**, for example several graphs with the same response.
- **Series** of random graphs with statistics as in Table 3 of the article, and a table for a spreadsheet; also `python -m commensurable.random_graphs`.

### Reports
- Reports with pictures in three levels, as a **web page** in one file, for **LaTeX** with TikZ pictures, or as text. Every picture can be saved as SVG or TikZ.

### Method
- The option **step h/n** looks for graphs in a larger class (Section 9.2, question 4): a loop of length 4 on an edge of length 2 has one graph with the step 2, two with the step 1, and eight with the step 1/2.

### Command line
- Examples have short names (`--list`, `--example three`); `--level`, `--html`, `--latex`, `--finer`; `python main.py graph.json` opens a file.

### Documentation
- A detailed **documentation** in the folder `docs`, which can be read on GitHub and in the program.

### License
- The program is released under the **MIT License**. The licenses of the libraries are listed in `docs/license-and-credits.md`, and the executable contains their texts.

## [2.10.0] – 2026-12-23

### Changed
- **Fewer numbers are compared** in Step 3 and in the final test of Step 4: F(k) for k ≤ 2(N − |Y|), where |Y| is the number of the found vertices
  (Lemma 6.2 of the article). Before, it was k ≤ 2N + 1 and k ≤ N + ν(X)/2 + 2. After the leaf peeling, where N is not computed, k < ν(X), the
  sum of the valences of the vertices which are not found. The graphs found are the same. The detailed record explains why these numbers are enough.

### Added
- An example with a Fano plane (Proposition 11): exactly 30 graphs have this response, all of them without loops and parallel edges.
- `article/statements.py` checks Lemma 6.2, Proposition 11 and the example of equal waves which no symmetry exchanges (Section 7.3).

### Fixed
- `article/random_graphs.py`: the limit of a search counts only the elementary steps of Step 4, as the article says. Before, every number Φ(k) which was
  computed and every partial graph counted like 256 steps, so the searches were given up too early. The results are computed again. They
  also give the time of the procedure alone, without the computation of the given pulses and the checks.

## [2.9.1] – 2026-12-23

### Added
- Two examples from Section 7.3 of the article: graphs **without loops and parallel edges** which are not determined by their response, a wheel
  (gluing, 21 graphs with this response) and the switching of Proposition 10 (exactly two graphs).
- `article/statements.py` checks Proposition 10, also inside of another graph, and the numbers of the graphs in both examples.

### Fixed
- The explanations agree with the article: only the vector of a *found* vertex has the norm squared 1/valence, and a wrong choice can pass the test of
  its layer; it is rejected at the latest when the graph is complete and is compared with all the pulses.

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
- **Vertices with a type**: "+ Boundary" and "+ Interior" add a vertex with the next free name (g1, g2, … and v1, v2, …) or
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
