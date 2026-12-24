# First steps

## Starting the program

**Windows, without Python.** Download `CommensurableReconstruction-<version>.exe` from the page [Releases](https://github.com/a-kaplun-mphys/commensurable-graph-reconstruction/releases) on GitHub and start it. It is one file, and
nothing has to be installed. The start takes some seconds, because the file unpacks itself. If Windows shows a warning, see [Questions and problems](9-questions.md#windows-warns-when-the-program-is-started).

**From the source code.** Python 3.10 or newer with Tk is needed:

```
python -m pip install -r requirements.txt
python main.py
```

The Python from python.org contains Tk. On Linux it is sometimes a separate package (`sudo apt install python3-tk`).

## The main example

The program starts with the graph of Figure 1 of the article: three boundary vertices and one hidden vertex (orange).

1. Press **Reconstruct** or F5. The program computes the response of the graph, forgets the graph and reconstructs it.
2. The page **Procedure** opens. The boxes at the top are the steps of the article. Go through them with ▶ or with the arrow keys. The picture shows the part of the graph found so far;
   what was found in the present step is orange, and dashed lines are open edges.
3. At the right side you see why these vertices and edges were found. **Every detail** shows all numbers of the step.
4. The page **Result** compares the graph found with the given one and lists the checks.

At this moment one graph with the given response is known. Press **Find all graphs** or F6: the search runs to its end, and the program says that there is exactly one such graph. So the main
example is determined by its response.

## Several graphs with one response

Open the example [Three graphs with the same response](program:example/three) (at the left side: **Examples**) and press F6. The page **All graphs** shows three graphs. The first two are
related by gluing; the third one is not. This is the example of Section 5.6 of the article, which is small enough to be done by hand. The page **Details** → *Step 4* shows the whole search
as a tree, with all rejected choices, as in Figure 8.

## Your own graph

At the left side, page **Graph**:

1. Press **Clear**.
2. Type the names of two vertices and a length, and press **+ Edge** (or Enter). New names make new vertices. The same name twice makes a loop; the same pair again makes a parallel edge.
3. A vertex with one edge belongs to the boundary, a vertex with more edges is interior. If you want to fix the type first, use **+ Boundary** and **+ Interior**.

You can also click two vertices in the picture; their names appear in the fields. Vertices can be moved with the mouse. Lengths are exact numbers: `2`, `0.7`, `5/3`, `3*sqrt(2)`. Their ratios
have to be rational; the step h is found by the program.

Try this one: the edges g1–x of length 1, x–y of length 2, once more x–y of length 2, and a loop y–y of length 1. Four graphs have its response; one of them is much simpler than the graph you
typed.

## Only the response is given

In the last but one group of the examples the graph is not shown: the program gets only the numbers. Open [Unknown graph, three boundary vertices](program:example/unknown-1), look at the
pulses, and press F6.

You can use your own data as well: a file with the pulses can be opened instead of a graph, see [Reports and files](6-reports-and-files.md#response-files).

## A random graph

Left side, page **Random graphs**: choose the kind and the numbers and press **Make a graph**. With the field *property* you can ask, for example, for a graph whose response belongs to several
graphs not related by gluing. See [Random graphs](5-random-graphs.md).

## Keeping the result

The page **Report** is a document with pictures, tables and explanations. It can be saved as a web page, for LaTeX, or as plain text. **Open in the browser** shows it in the browser, from
where it can be printed or saved as PDF.
