# The window

The left side contains what is given: the graph, the examples, random graphs, and the buttons which start the reconstruction. The right side contains the pages with the results. The line at
the bottom tells the facts about the given graph: the numbers of vertices, boundary edges and independent cycles, the step h, the total length and the hidden vertices.

## Left side: Graph

![The editor of the graph](images/left-graph.png)

| Button or field | What it does |
|---|---|
| **Open…**, **Save…** | open a graph or a response; save the graph with its picture |
| **Undo** | takes back the last change of the graph (Ctrl+Z) |
| **Clear** | starts with an empty graph |
| **+ Boundary**, **+ Interior** | a new vertex with this type; without a name it gets the next free one |
| **from, to, length**, **+ Edge** | a new edge; the length is an exact number such as `2`, `0.7`, `5/3`, `3*sqrt(2)/2` |
| **Type** | gives the selected vertices a type, or lets it follow from the valence |
| **Set length** | gives the selected edges the length typed above |
| **Delete** | deletes the selected vertices or edges (also the key Delete) |

A boundary vertex must have exactly one edge, an interior vertex at least two edge ends (a loop counts twice). What does not agree is marked in the table and in the picture, and is explained
below the tables. Interior vertices of valence two are allowed; they are suppressed in the results, because the waves do not notice them.

## Left side: Examples

![The library of examples](images/left-examples.png)

A click opens an example; its description and what is known about it stand below. The number is the number of graphs with this response. The search field looks in titles and descriptions, for
example for *gluing*, *hidden* or *Table 2*. A double click opens the example and finds all graphs. The page [Examples](4-examples.md) lists all of them.

## Left side: Random graphs

See [Random graphs](5-random-graphs.md).

## Starting the reconstruction

- **Reconstruct** (F5) finds one graph with the given response.
- **Find all graphs** (F6) runs the search to its end. The graphs appear while the search is running.
- **Stop** (Esc) ends the search. The graphs found so far are kept, and the program says that the search was not complete.

**Method.** *Vertex space* is Steps 1 and 2 of the article. *Leaf peeling* is the method of S. Avdonin and P. Kurasov: the boundary edges are removed one after another, and the data are
recalculated. Then both methods go on with Steps 3 and 4 and give the same graphs, see [The method](3-the-method.md#second-method-leaf-peeling).

A click on **more options** shows options which are seldom needed:

- **step h/n.** The program looks for graphs whose lengths are multiples of h, the largest possible step. With h/2, h/3, … the class is larger, and there may be more graphs with the same
  response. Example: [Folding a loop](program:example/folding).
- **time limit.** The search is stopped after this time.
- **Step 4: small valences first.** The partial graphs are considered in the order of increasing largest valence of the new vertices, beginning with the bound in the field. Usually the first graph is found
  faster; the graphs found are the same. If the search is stopped, the program says up to which valence it is complete.

## Page Graph

The given graph. Boundary vertices are white, interior ones green, hidden ones orange.

- Drag a vertex to move it. **Arrange again** makes another picture. The results stay valid, also after *Undo*.
- Click two vertices to put them into the fields *from* and *to*.
- The right mouse button on a vertex or an edge opens a menu: attach a boundary edge, delete, select, save the picture.
- **subdivided** shows the points of the subdivided graph, **lengths** and **names** show or hide the labels.

If only the response is given, this page shows its pulses.

## Page Procedure

![Step 4 of the main example](images/procedure.png)

At the top is the scheme of the procedure (Figure 2 of the article). Green boxes are done, the orange one is the present step, grey ones were not needed. The mouse shows an explanation; a
click goes to the first step of this kind.

The picture shows the graph found so far, with the share of the length. At the right side are the explanation of the step and the table of the found vertices with their valences, open edges and
distances to the boundary. The two labels say which part of the data is used: the *amplitudes* of the pulses or their *times*.

◀ and ▶, the slider and the arrow keys move between the steps; **Play** shows them one after another. If several graphs were found, the box *graph* chooses one of them for all pages.

**Every detail** replaces the short explanation by the full record of the step.

## Page Details

![The record of the search](images/details.png)

The whole record as a tree. For every step, vertex, edge and choice it tells what is **used**, **computed**, **found** and **checked**, with all numbers and with the numbers of the formulas
of the article. In Step 4 also the rejected choices are listed, with the reason.

- Green entries lead to a graph, red ones are rejected, grey ones repeat an earlier choice up to the names of the vertices.
- For *Step 4: the layers* the search is drawn as a tree, as in Figure 8 of the article; a click on a box opens the entry. For a single choice its partial graph is drawn in layers, as in
  Figure 6.
- The numbers follow the layers: the choice 3.1 is the choice 1 of the layer 2 after the choice 3 of the layer 1. The vertices of the layer 2 are called y2.1, y2.2, …
- **Way to the graph** opens the choices which lead to the graph chosen. **Save the record** writes everything into a text file.

## Page Response

The pulses which are observed if a unit pulse is sent from the chosen boundary vertex: a picture and a table with the exact numbers. The bars are the given response, the rings that of the graph
found. **Save response** writes a file which can be opened instead of the graph.

## Page Distances

The eikonal coordinates of the vertices found: for every boundary vertex γ an axis with the distances d(γ, v). Different vertices can have equal coordinates; then they are named above the picture.

## Page Result

The given graph beside the graph found, the checks, and what is known about the other graphs with this response.

Rings of one color mark points with equal waves. **Glue the points with equal waves** shows the reduced graphs instead: two graphs are related by gluing if their reduced graphs are the same.

## Page All graphs

![Three graphs with the same response](images/all.png)

The pictures of all graphs found. In the corner stands how the graph is related to the given one: it *is* the given graph, it is *related by gluing*, or it is *not related by gluing*. Below: the
family, the number of edges, and whether the graph is visible.

A click chooses the graph for the other pages, a double click opens its steps. **Take as given graph** starts again from the graph chosen; its response is the same.

## Page Report

The result as a document, see [Reports and files](6-reports-and-files.md#reports).

## Menus

Besides the commands named above:

- **Edit → Constructions**
  - *Another graph with the same eikonal algebra (Theorem 2)* replaces the middle half of every edge of the subdivided graph by p parallel edges. The algebra is the same, the response is not.
  - *Glue the points with equal waves (Proposition 8)* replaces the given graph by its reduced graph. The response is the same.
  - *Attach a boundary edge to every other interior vertex*: then there are no hidden vertices, and Steps 1–3 suffice (Theorem 3).
- **View → Larger text, Smaller text** (Ctrl and + or −) changes the size of all texts, also in the pictures; Ctrl+0 restores the usual one.
- **Compute → Series of random graphs** see [Random graphs](5-random-graphs.md#series).

## Keyboard

| Key | Command |
|---|---|
| F1 | this documentation |
| F5, F6, Esc | reconstruct, find all graphs, stop |
| ← → | the step before, the next step; on the page *All graphs*: the graph before, the next graph |
| Ctrl+N, Ctrl+O, Ctrl+S | new graph, open, save the graph |
| Ctrl+R | random graph with the options chosen |
| Page Up, Page Down, Home, End | scroll the report and the documentation |
| Ctrl+Z | undo the last change of the graph |
| Ctrl+P | save the report as a web page |
| Ctrl+Tab, Ctrl+Page Up, Ctrl+Page Down | the next page, the page before |
| Ctrl+ +, Ctrl+ −, Ctrl+0 | larger text, smaller text, usual size |

## Saving pictures

The right mouse button on any picture opens a menu: **Save the picture** as SVG, for a text or a presentation, or as TikZ (`.tex`), for LaTeX; **Copy as TikZ** puts the TikZ code on the
clipboard. In LaTeX only the package `tikz` is needed. The file contains the picture without the empty space of the window.
