# Documentation

*Commensurable Graph Reconstruction* finds a metric graph from its boundary response. It carries out the procedure of the article

> A. Kaplun. *Reconstruction of Kirchhoff graphs with commensurable edge lengths from the boundary response and the eikonal algebra.*

step by step, for any graph with commensurable edge lengths, and shows what is used, computed, found and checked in every step.

![The main example after the reconstruction](images/overview.png)

## Contents

| Page | What it explains |
|---|---|
| [First steps](1-first-steps.md) | Starting the program, the main example, your own graph, an unknown graph |
| [The window](2-the-window.md) | Every page, button and option; the keyboard and the mouse |
| [The method](3-the-method.md) | The data, Steps 1–4, leaf peeling, what is guaranteed, why there can be several graphs |
| [Examples](4-examples.md) | All examples of the library, and what each of them shows |
| [Random graphs](5-random-graphs.md) | Kinds, options, graphs with a desired property, series with statistics |
| [Reports and files](6-reports-and-files.md) | Reports as web page, LaTeX and text; pictures; the formats of the files |
| [Command line and Python](7-command-line-and-python.md) | The program without a window, and from other programs |
| [The program and the article](8-the-article.md) | Which section, figure and table belongs to which part of the program; notation |
| [Questions and problems](9-questions.md) | Long searches, error messages, limits |
| [License and credits](license-and-credits.md) | MIT License; the libraries which the program uses |

## In one minute

- **Input:** a graph with commensurable edge lengths, or only its response. If a graph is given, the program computes its response, and from then on it uses only the response. The graph
  is looked at again in the final comparison.
- **Output:** a graph with the same boundary and exactly the same response, or all such graphs, and the way in which they were found.
- **Guarantee:** if the search comes to its end, there are no other graphs in the class considered (Theorem 1 of the article). So the program decides whether a graph is determined by its
  response. No condition is imposed on the graph: loops, parallel edges, any number of cycles and hidden vertices are admitted.
- **Exact arithmetic:** the program computes with rational numbers, and nothing is rounded.

## Words used in the program

| Word | Meaning |
|---|---|
| boundary | the vertices of valence one, where the waves are sent and observed |
| response | the pulses which arrive at the boundary after a unit pulse was sent from one of the boundary vertices |
| step h | all edge lengths are multiples of h; the program finds the largest such number |
| subdivided graph | every edge is divided into edges of length h; the new vertices have valence two |
| found vertex | a vertex whose vector is known |
| open edge | an edge which leads from a found vertex to a vertex which is not found yet |
| core | the largest subgraph without free ends; it contains all cycles |
| hidden vertex | an interior vertex of the core with neither a boundary edge nor a tree attached to it |
| layer | the points at the same distance from the found vertices, measured through the unknown part |
| visible | the waves from the boundary distinguish all the vertices of the subdivided graph |
| gluing | points at which all waves are equal are joined into one; the response does not change |
| reduced graph | the graph after all such points are glued |
| family | the graphs found which have the same reduced graph |

Vertices of the boundary are called g1, g2, … in the files and in the fields of the window, and γ₁, γ₂, … in the pictures and texts.
