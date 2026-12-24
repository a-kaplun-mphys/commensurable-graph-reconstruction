# Questions and problems

## Windows warns when the program is started

The executable is not signed, and Windows does not know files which are downloaded rarely. Then the window “Windows protected your PC” appears: choose **More info** and **Run anyway**, if you have downloaded the file from the page
[Releases](https://github.com/a-kaplun-mphys/commensurable-graph-reconstruction/releases) of this project. If you do not want this, start the program from the source code, see [First steps](1-first-steps.md#starting-the-program).

## The search does not end

The time of the complete search depends strongly on the graph. It is long if there are few boundary vertices, many hidden vertices, long edges, or very many graphs with the same response; the number of these graphs can grow faster than exponentially with
the total length (Proposition 11). What can be done:

- Use the graphs found so far: all of them have the given response. **Stop** keeps them.
- Try **small valences first** (*more options*). If the search is stopped, the program says up to which valence of the hidden vertices it is complete.
- Set a **time limit**, for example for a series.
- Attach boundary edges to some of the hidden vertices: each of them makes the search shorter.

## It says “there may be other graphs”

One graph was found, but the search was not finished, either because only one graph was wanted (**Reconstruct**) or because it was stopped. **Find all graphs** decides whether there are others.

## Why does another graph have the same response as mine?

Because the problem does not always have a unique solution; this is a property of the problem and not of the program. See [Several solutions](3-the-method.md#several-solutions). The page *Result* tells
whether the two graphs are related by gluing.

## My graph has a vertex of valence two, and it disappeared

The waves do not notice such a vertex: two edges which meet there act like one edge. The graphs found contain only vertices of valence three or more, and the boundary.

## “The lengths are not commensurable”

The method works for commensurable lengths. Lengths such as 1 and `sqrt(2)` in one graph have no common step. The lengths `sqrt(2)` and `3*sqrt(2)` are allowed. Decimals are taken exactly: 0.33 is 33/100 and not 1/3, so the
step can become very small and the computation long. Write `1/3`.

## The first step already takes long

The size of the matrices is at most the number of the points of the subdivided graph. If the lengths are large multiples of the step, this number is large. For a graph of total length 100h the computation takes about a second, for 200h about ten seconds, and for 300h
about a minute.

## Can measured data be used?

No. The numbers have to be exact, because all tests are equalities of rational numbers. For data with errors the tests would have to be replaced by inequalities (Section 9.2, question 5 of the article).

## Is there an unknown potential allowed?

The amplitudes of the first jumps are not changed by a potential (Proposition 7), so a list of them can be used as the response. The program itself computes the response only for zero potential.

## How reliable is the result?

All computations are exact, and every graph found is tested once more by computing its response from the walks on the graph. The tests of the program compare the graphs found with all graphs in several enumerations, both methods with each other, and
the compiled code with the Python code: `python -m commensurable.tests`.

## The page About says that the compiled code is not used

The inner loop of Step 4 is compiled for Windows and Linux with 64 bits. On other systems the program uses its Python code: the results are the same, the search is several times slower. The file `build_native.py` compiles the code for your system.

## The texts are too small or too large

Ctrl and + or −. The program uses the scaling of Windows.

## Something does not work

Please write what you did to the [issues of the project on GitHub](https://github.com/a-kaplun-mphys/commensurable-graph-reconstruction/issues), with the file of the graph (**Save**) and the data of the installation (page *About*,
**Copy these data**).
