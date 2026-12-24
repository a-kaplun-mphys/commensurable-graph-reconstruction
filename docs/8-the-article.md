# The program and the article

The program and the article use the same words, and the steps have the same numbers. This page shows what belongs together.

## Sections

| In the article | In the program |
|---|---|
| Section 2.2, the subdivided graph | page *Graph*, option *subdivided* |
| Section 2.3, the pulses M | page *Response*; *Details* → *Data* |
| Section 4.2, the moments, the space, the operator A | *Details* → *Step 1* |
| Section 4.3, the eikonal coordinates d(γ, v) | page *Distances*; the table on the page *Procedure* |
| Section 4.4, the total length | *Details* → *Step 1* → *Function 1 and total length* |
| Section 5.1, Step 1 | page *Procedure*, box *Step 1* |
| Section 5.2, Step 2: passing | page *Procedure*, box *Step 2* |
| Section 5.4, Step 3: closing, the numbers F(k) | page *Procedure*, box *Step 3* |
| Section 5.5, Step 4: the layers, the numbers Φ(k) | page *Procedure*, box *Step 4*; *Details* → *Step 4* |
| Section 6.3, graphs without hidden vertices | *Edit* → *Constructions* → *Attach a boundary edge …* |
| Section 7.1, visible graphs | pages *Result* and *All graphs* |
| Section 7.2, gluing, the reduced graph | the rings in the pictures; the option *Glue the points with equal waves* |
| Section 7.3, switching | families on the page *All graphs* |
| Section 8, computations | [series of random graphs](5-random-graphs.md#series); the folder `article` |
| Section 9.1, comparison with leaf peeling | the method *leaf peeling* |
| Section 9.2, question 4, the step | the option *step h/n* |

## Figures and tables

| Figure or table | Example or page |
|---|---|
| Figure 1, the main example | [main](program:example/main) |
| Figure 2, the scheme | the boxes at the top of the page *Procedure* |
| Figure 4, graphs with the same algebra | [partner](program:example/partner); *Edit* → *Constructions* → *Theorem 2* |
| Figure 6, the main example in layers | [main](program:example/main), page *Details*, button *Way to the graph* |
| Figures 7 and 8, three graphs and the search | [three](program:example/three), page *Details* → *Step 4* |
| Figure 9, gluing | [gluing](program:example/gluing), [folding](program:example/folding) |
| Figure 10, two simple graphs | [pair](program:example/pair) |
| Table 2, all small graphs | [nineteen](program:example/nineteen); `article/small_graphs.py` |
| Table 3, random graphs | [large-hidden](program:example/large-hidden); `article/random_graphs.py` |

## Statements

| Statement | Where to see it |
|---|---|
| Theorem 1: all graphs with the response are found | *Find all graphs* |
| Theorem 2: the algebra alone is not enough | [partner](program:example/partner) |
| Theorem 3: Steps 1–3 without hidden vertices | [triangle](program:example/triangle), [ring](program:example/ring) |
| Theorem 4: conditions (V1)–(V3) | the checks on the page *Result* |
| Corollary 2: trees | [tree](program:example/tree), [large-tree](program:example/large-tree) |
| Proposition 6: which numbers depend on which layers | *Details* → *Step 4* |
| Proposition 8: gluing | [gluing](program:example/gluing), [wheel](program:example/wheel), [equal](program:example/equal) |
| Proposition 9: switching | [switching](program:example/switching) |
| Proposition 10: two simple graphs | [pair](program:example/pair) |
| Proposition 11: Steiner triple systems | [fano](program:example/fano) |
| Lemma 6.2: how many numbers are compared | *Details* → *Step 3* and the final test of *Step 4* |

## The numbers of the article

The scripts in the folder `article` compute every number, table and example of the article again and check its statements numerically. The results of a complete run are in `article/results`. See
[article/README.md](../article/README.md).

## Notation

| In the article | In the program |
|---|---|
| h, \|Ω\|, \|Γ\|, N, ν | the same letters |
| γ₁, γ₂, … | g1, g2, … in files and fields, γ₁, γ₂, … in texts and pictures |
| ℋ with the index Γ, A, α with the index v | the same letters |
| M, μ, F, Φ with indices | the same letters; F(k) is Φ(k) multiplied by 2 to the power k + 1 |
| the vertices of the example, a, b, q, … | the vertices found are called x1, x2, … in the order in which they are found; those of the layer j are yj.1, yj.2, … |
| time j + 1 | in the program the times are given in the units of the lengths: (j + 1)h |
