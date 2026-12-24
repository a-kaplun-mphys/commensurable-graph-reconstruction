# Examples

The library contains 45 graphs. Each of them shows something of its own. In the window a click on the name opens the example; on the command line the short name is used, for instance `python -m commensurable.procedure --example three --all`.

The column *graphs* tells how many graphs have the same response (with lengths which are multiples of the step). These numbers come from complete searches, and the tests of the program compute them again.

![Some of the examples](images/examples.png)

## From the article

| Example | Short name | In the article | Graphs | What it shows |
|---|---|---|---|---|
| [Main example](program:example/main) | `main` | Figure 1, Sections 5.1–5.5 | 1 | The vertex b is hidden: neither a boundary edge nor a tree is attached to it. Step 1 finds x1, x2, x3; Step 2 has nothing to do; Step 3 shows that there must be a hidden vertex; Step 4 finds it in two layers. Of the ten choices of the first layer only one leads to a graph. |
| [Triangle without hidden vertices](program:example/triangle) | `triangle` | Section 5.4 | 1 | There is a boundary edge at every vertex, so nothing is hidden. Step 3 reads the three sides off the numbers F: the first nonzero number of every pair gives the length of the edge between them. |
| [Three graphs with the same response](program:example/three) | `three` | Section 5.6, Figures 7 and 8 | 3 (2 after gluing) | A small example whose whole search can be done by hand; Details → Step 4 shows it as a tree, as in Figure 8. Two of the three graphs are related by gluing, the third one is not (Proposition 9). |
| [The same eikonal algebra as a star](program:example/partner) | `partner` | Theorem 2, Figure 4 | 8 | Theorem 2 for a star with three edges of length 4 and p = 2: the middle half of every edge is replaced by two parallel edges. The eikonal algebra is that of the star, but the response is different, so the algebra alone does not determine the graph. The menu Edit → Constructions does the same with any graph. |
| [A graph which is not visible](program:example/invisible) | `invisible` | Section 7.1 | 8 | The lengths of the edges on two cycles are divisible by 3. The function sin(2πs/3), where s is the length along such a cycle, vanishes at the branching vertices, so it is never produced from the boundary, and the dimension N is smaller than the number of the vertices. The procedure does not need visibility. |
| [Gluing two parallel edges](program:example/gluing) | `gluing` | Figure 9, left | 2 | The midpoints of the two parallel edges carry equal waves, so they can be glued without changing the response (Proposition 8). The page Result marks such points with rings. |
| [Folding a loop, with a finer step](program:example/folding) | `folding` | Figure 9, right | 2 | Two points of the loop at the same distance from z carry equal waves, so the loop can be folded. All lengths are even, and with the largest step h = 2 there is only one graph. This example takes the lengths as multiples of h/2 (the option “step h/n”); then the folded loop is found, too. With h/4 there are 8 graphs. How the list depends on the step is an open question (Section 9.2). |
| [Switching inside another graph](program:example/switching) | `switching` | Proposition 9 | 3 (2 after gluing) | The part of the graph (1) of Figure 7 to the right of x, attached to a vertex with two boundary edges. It can be replaced by the part of the graph (3), and nothing changes for an observer at the boundary. |
| [Equal waves without a symmetry](program:example/equal) | `equal` | Section 7.3 | 92 (4 after gluing) | The parts of the graphs (1) and (3) of Figure 7 hang on the same vertex x. The inner points of the loop of length 3 carry the same waves as the vertex w, although no symmetry exchanges them (see the rings on the page Result). |
| [Wheel: gluing in a simple graph](program:example/wheel) | `wheel` | Section 7.3 | 21 (2 after gluing) | The graph has no loops and no parallel edges. The rotation by 180° preserves it, so the midpoints of the two long edges of the rim carry equal waves. After gluing them the graph is still simple. The complete search gives 21 graphs, but only these two are simple. |
| [Two simple graphs with the same response](program:example/pair) | `pair` | Proposition 10, Figure 10 | 2 | Exactly two graphs have this response. Both are visible and simple (without loops and parallel edges), so they are not related by gluing. The switching of Godsil and McKay leads from one to the other. |
| [Fano plane: 30 simple graphs](program:example/fano) | `fano` | Proposition 11 | 30 | The seven vertices y are the lines of a Fano plane: every two of the seven points x lie on exactly one common line. The response is the same for all planes with these points, and there are 30 of them. The complete search finds exactly these 30 graphs, all of them simple. |
| [Nineteen graphs with one response](program:example/nineteen) | `nineteen` | Section 8, Table 2 | 19 | Among the 482 responses in the first row of Table 2 this is the one with the most graphs. All of them are related by gluing: the two parallel edges and the two equal loops can be glued in many ways. |

## Step by step

| Example | Short name | In the article | Graphs | What it shows |
|---|---|---|---|---|
| [Star: Steps 1 and 2](program:example/star) | `star` | – | 1 | The simplest graph. Step 1 finds the points next to the boundary, Step 2 follows the edges point by point to the vertex x. Its valence is 1/‖α‖². |
| [Tree: only Step 2](program:example/tree) | `tree` | Corollary 2 | 1 | In a tree there is always a found vertex with exactly one open edge, so Step 2 finds everything. A tree is determined by its response among all graphs, not only among trees (Corollary 2). Try also the second method, leaf peeling. |
| [Ring: Step 3 closes it](program:example/ring) | `ring` | Theorem 3 | 1 | Every vertex of the ring has a boundary edge. After Step 1 the open edges are left, and Step 3 finds all of them at once from the numbers F. |
| [One hidden vertex in the middle](program:example/center) | `center` | – | 1 | A star inside a triangle; its center o is hidden. Since many lengths are equal, several choices of the first layer pass the test and are rejected only in the next one. This is the picture to have in mind for Step 4. |
| [Two hidden vertices joined to each other](program:example/two-hidden) | `two-hidden` | – | 1 | The edge u–w has both ends in the unknown part, so no found vertex is next to it. The layers find it all the same. |
| [Everything from one boundary vertex](program:example/one-source) | `one-source` | – | 1 | All data come from one point: one sequence of numbers M₁, M₂, …. It is enough to find a graph with two hidden vertices, and it is the only one. |
| [A deep hidden part](program:example/deep) | `deep` | – | 1 | Four hidden vertices and long edges: the unknown part has many layers, and hundreds of partial graphs are tested. The pulses from the deep layers come back late, therefore wrong choices are noticed late as well. |
| [Box with five hidden vertices](program:example/box) | `box` | – | 1 | The graph of a cube with different lengths. Three boundary edges are enough, although five of the eight vertices are hidden. |

## Well-known graphs

| Example | Short name | Graphs | What it shows |
|---|---|---|---|
| [Tetrahedron from one corner](program:example/tetrahedron) | `tetrahedron` | 1 | The complete graph with four vertices and the lengths 1, 2, …, 6. Three vertices are hidden, there is only one boundary vertex, and still there is no other graph with this response. The search tests about 4000 partial graphs. |
| [Three houses and three utilities](program:example/utilities) | `utilities` | 20 | The graph K₃,₃, which cannot be drawn without crossings, seen from one house. All lengths are equal and the graph has many symmetries, so many points can be glued: 20 graphs have this response, two of them are simple. |
| [Petersen graph with five boundary edges](program:example/petersen) | `petersen` | 1 | Five vertices are hidden, but no search is needed: every found vertex has only one open edge, so Step 2 finds the hidden vertices one after another. A hidden vertex is not always a difficulty. |
| [Petersen graph from one vertex](program:example/petersen-one) | `petersen-one` | 795 | The same graph with one boundary edge. The space of the vertices has only the dimension N = 3: the waves see only the distance from the source. So 795 graphs have this response, all of them related by gluing; nine of them are simple. |
| [Cube from one corner](program:example/cube) | `cube` | 18 (3 after gluing) | All edges have length 1. The 18 graphs with this response are three different graphs after gluing: so there are graphs which are not related by gluing even for a graph as regular as the cube. |
| [Octahedron from two opposite corners](program:example/octahedron) | `octahedron` | 16 | The four vertices in the middle carry equal waves and can be glued in several ways. |
| [Möbius ladder](program:example/ladder) | `ladder` | 1 | A ladder closed with a twist. Six of the eight vertices are hidden, the graph is not visible from the boundary, even after gluing, and still it is the only one with its response. |
| [Square lattice](program:example/lattice) | `lattice` | 1 | A lattice of 5 × 5 vertices with a boundary edge at every vertex of the rim. The nine inner vertices are hidden, and Step 2 finds all of them, from the outside to the inside. |
| [Small lattice from its corners](program:example/corners) | `corners` | 2 | Only the four corners have boundary edges. The second graph with this response is simple as well: it is obtained by gluing. |
| [Sierpiński graph](program:example/sierpinski) | `sierpinski` | 1 | The second step of the Sierpiński gasket with a boundary edge at each corner. Twelve vertices are hidden and the graph is not visible, but the complete search gives only this graph. |

## Networks and molecules

| Example | Short name | Graphs | What it shows |
|---|---|---|---|
| [Network of cables](program:example/cables) | `cables` | 1 | Equal cables with lengths in meters and three accessible ends t1, t2, t3. A short pulse is sent into the network and the echoes are recorded, as in time-domain reflectometry; at a joint of ν cables the pulse is reflected with the amplitude 2/ν − 1. The joint m has no accessible end. The step is h = 20 m. |
| [Naphthalene, C₁₀H₈](program:example/naphthalene) | `naphthalene` | 1 | Quantum graphs are a simple model of the electrons in such molecules. The carbon atoms are the interior vertices, the bonds to the hydrogen atoms are the boundary edges. The two atoms between the rings have no hydrogen: they are hidden. |
| [Anthracene, C₁₄H₁₀](program:example/anthracene) | `anthracene` | 1 | Three rings in a row. Phenanthrene, the next example, has the same formula: the same numbers of atoms and bonds. The response distinguishes the two molecules, and each of them is the only graph with its response. |
| [Phenanthrene, C₁₄H₁₀](program:example/phenanthrene) | `phenanthrene` | 1 | The isomer of anthracene: three rings with a bend. Compare the numbers M_j on the page Response with those of anthracene. |
| [Coronene, C₂₄H₁₂](program:example/coronene) | `coronene` | 1 | A small piece of graphene. Half of the 24 vertices are hidden, and the inner ring is far from the boundary, but Step 2 finds everything without any search. |

## Lengths and steps

| Example | Short name | Graphs | What it shows |
|---|---|---|---|
| [Decimal lengths](program:example/decimals) | `decimals` | 1 | The step h = 0.2 is found by itself: it is the largest number such that all lengths are its multiples. |
| [Irrational lengths](program:example/roots) | `roots` | 2 | Only the ratios of the lengths have to be rational. Here all lengths are multiples of √2/2, and the program computes with this number exactly. |
| [A small step](program:example/thirds) | `thirds` | 1 | The lengths 1, 1/2, 1/3 and 5/6 look simple, but the step is 1/6, and the subdivided graph has 27 edges. |

## Only the response is given

| Example | Short name | Graphs | What it shows |
|---|---|---|---|
| [Unknown graph, three boundary vertices](program:example/unknown-1) | `unknown-1` | ? | The program shows only the pulses, as in a real experiment. Press Reconstruct: what is inside? |
| [Unknown graph, one boundary vertex](program:example/unknown-2) | `unknown-2` | ? | One sequence of numbers. Two different graphs fit it, and they are not related by gluing: with these data nobody can decide between them. |
| [Unknown graph with a loop](program:example/unknown-3) | `unknown-3` | ? | Two boundary vertices, and somewhere inside there is a loop. How many vertices are hidden, and is the answer unique? |

## Large graphs

| Example | Short name | In the article | Graphs | What it shows |
|---|---|---|---|---|
| [Tree with 36 boundary vertices](program:example/large-tree) | `large-tree` | – | 1 | No search, but large matrices: the response has 36 · 36 entries at every moment. Compare the times of the two methods. |
| [Twelve hidden vertices](program:example/large-hidden) | `large-hidden` | Section 8, Table 3 | 1 | Twenty interior vertices and nine cycles, as in the last row of Table 3; the total length is 73. The search tests about 900 partial graphs. |
| [Flake of graphene](program:example/large-flake) | `large-flake` | – | 1 | Twelve hexagons, 38 vertices, 22 of them hidden. All of them are found by Step 2. |

## Things to try

- Open *Main example*, find all graphs, and look at the page *Details*: ten choices of the first layer, nine of them rejected.
- Open *Main example* and attach a boundary edge at the vertex b (right mouse button on the vertex). Now nothing is hidden, and Step 3 finds the graph without any search (Theorem 3).
- Open any example with several graphs, choose a graph on the page *All graphs*, press **Take as given graph**, and find all graphs again: the list is the same.
- Open *Folding a loop* and change the step (*more options*): the number of graphs grows.
- Open *Tree with 36 boundary vertices* and compare the two methods.
- Compare *Anthracene* and *Phenanthrene*: the same formula, different responses.
