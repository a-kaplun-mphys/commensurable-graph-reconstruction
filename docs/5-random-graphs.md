# Random graphs

Random graphs show what is typical: how often a graph is determined by its response, how large the search is, and where it becomes difficult. The page **Random graphs** at the left side of the window makes single graphs and
whole series.

![The options](images/left-random.png)

## Kinds

| Kind | What it is |
|---|---|
| any graph | a connected graph with the given numbers of vertices and independent cycles |
| tree | no cycles; a tree is always determined by its response |
| regular graph | all interior vertices have the same valence; the number of cycles follows from it |
| planar graph | it can be drawn without crossings |
| bipartite graph | the interior vertices are of two sorts, and every edge joins vertices of different sorts; so every cycle has an even number of edges |
| cactus | every two cycles have at most one vertex in common |
| square lattice | rows and columns of vertices; the corners get a boundary edge first, then the rim, then the inner vertices |
| hexagonal lattice | rows and columns of hexagons, like the carbon atoms in graphene; every vertex with two neighbors gets a boundary edge |
| the present graph with new lengths | vertices and edges of the graph in the window; only the lengths are drawn again |

All interior vertices have valence three or more. For this the number of boundary vertices and cycles must be large enough: for *b* boundary vertices, *c* cycles and *n* interior vertices b + 2c ≥ n + 2 is needed. If the numbers do not
fit, the window says why, and the button is grey.

## Options

| Option | Meaning |
|---|---|
| interior vertices, boundary vertices, cycles | the size of the graph |
| hidden vertices | exactly this number of hidden vertices; empty: any number |
| largest valence | a bound for the valences; empty: no bound |
| loops, parallel edges | whether they are allowed; without both the graph is simple |
| boundary edges | at different vertices, anywhere, or all at one vertex |
| lengths from … to … | the lengths are random multiples of the step |
| they are | all equally often, short ones more often, or all different |
| all boundary edges have length 1 | the other edges have the lengths described above |
| step h | an exact number, for example `0.5` or `sqrt(2)` |
| seed | the same number gives the same graph again, on every computer; empty: a new graph every time |

The number of the last seed is shown below the buttons, so a graph can be made again later.

## Desired properties

With the field **property** random graphs are drawn until one of them has the property:

| Property | Meaning |
|---|---|
| any graph | the first graph is taken |
| Step 4 is needed | Steps 1–3 do not find the graph |
| only one graph has the response | the graph is determined by its response |
| several graphs have the response | it is not |
| graphs not related by gluing | at least two of the graphs with the response have different reduced graphs |
| not visible, even after gluing | the waves do not distinguish all points, and gluing does not help |

For this the program reconstructs the random graphs, each for at most two seconds. It says how many graphs were tried. For example, among graphs with 5 interior vertices, 3 boundary vertices and 4 cycles, graphs not related by gluing
are rare: usually many graphs have to be tried.

## Series

**Series…** reconstructs many random graphs with the same options and counts the results, as in Table 3 of the article.

![A series of random graphs](images/series.png)

| Column | Meaning |
|---|---|
| seed | the seed of the graph; the next graph has the next number |
| interior, \|Γ\|, cycles, hidden | the numbers of the interior vertices, boundary vertices, independent cycles and hidden vertices |
| \|Ω\|/h | the total length in steps |
| N | the dimension of the space ℋ of the vertices |
| visible | yes, after gluing, or no |
| graphs, families | how many graphs with this response were found, and how many after gluing |
| search | *complete*, or *stopped* after the time limit; then there may be further graphs |
| first graph (s), all graphs (s) | the time until the first graph and the time of the whole search |
| partial graphs | how many partial graphs were tested in Step 4 |

The colors: green, one graph has the response; orange, several graphs related by gluing; red-brown, graphs not related by gluing; grey, the search was stopped.

A double click on a row opens the graph in the main window. A click on the head of a column sorts the table. **Save as CSV** writes the table with the edges of all graphs, for a spreadsheet.

The same can be done without the window:

```
python -m commensurable.random_graphs --interior 6 --boundary 4 --cycles 4 --longest 4 --series 100 --seconds 5 --csv series.csv
```

All options are listed by `python -m commensurable.random_graphs --help`. The random graphs of Section 8 of the article were made by another generator, which is in the folder `article`; so the tables of the article can be computed again exactly.
