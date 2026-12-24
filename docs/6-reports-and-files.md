# Reports and files

## Reports

The page **Report** shows the result as a document. It has three levels:

| Level | Contents |
|---|---|
| short | the result, the facts, pictures of the given graph and of the graphs found, the checks |
| with the steps | the same, and how the graph was found, step by step, with the pulses and the search tree |
| full record | the same with every number of the record: what is used, computed, found and checked (web page and text; the LaTeX file contains the steps without the record) |

![A report](images/report.png)

It can be saved in three forms:

- **Web page** – one file with all pictures. It needs no other files and no connection to the net, so it can be sent by e-mail. In the browser it can be printed or saved as PDF.
- **LaTeX** – a complete document with TikZ pictures, which can be compiled with pdfLaTeX. Parts of it can be copied into an article. The colors and the names of the vertices are those of the program.
- **Text** – for reading everywhere.

The language of the reports is English, and the terms are those of the article. If many graphs were found, the report shows the pictures of the first 24 and lists the edges of up to 200.

The record alone can be saved on the page *Details* as a text file.

## Pictures

Every picture can be saved as SVG or TikZ, see [The window](2-the-window.md#saving-pictures).

## Graph files

A graph is a JSON file:

```
{"edges": [{"a": "g1", "b": "x1", "length": "1"},
           {"a": "x1", "b": "x1", "length": "4"}]}
```

| Entry | Meaning |
|---|---|
| `edges` | the ends `a`, `b` and the `length` of every edge; the length is a text with an exact number |
| `vertices` | optional: `[{"name": "g1", "type": "boundary", "position": [0, 0]}, …]`; the types are compared with the valences |
| `positions` | optional: another way to give the places in the picture, `{"g1": [0, 0], …}` |
| `description` | optional: a text |
| `finer` | optional: a number n; the graph is looked for with the step h/n |

A vertex with one edge is a boundary vertex. Lengths can contain integers, decimals, fractions and square roots: `2`, `0.7`, `5/3`, `sqrt(2)`, `3*sqrt(2)/2`. Decimals are taken exactly: 0.33 is 33/100.

## Response files

If only the response is known, a file with the pulses is opened instead of a graph. **File → Save response** writes one, too:

```
{"response": {"step": "1",
              "boundary": ["g1"],
              "pulses": [[["0"]], [["-1/3"]], [["8/9"]], [["5/27"]], [["56/81"]]]}}
```

This is the response of a loop of length 1 on an edge of length 1.

| Entry | Meaning |
|---|---|
| `step` | the step h |
| `boundary` | the names of the boundary vertices |
| `pulses` | one matrix for every time h, 2h, 3h, …; the entry in the row γ' and the column γ is the amplitude M(γ', γ) of the pulse which arrives at γ' after a unit pulse was sent from γ |

The first matrix, for the time h, is zero. The pulses must reach at least up to the time 2|Ω| + h, where |Ω| is the total length; if there are too few, the program says that the time interval is too short. The numbers are exact: `"-1/3"`, not `-0.333`. The data have to
come from a graph with Kirchhoff conditions whose lengths are multiples of the step; if this is not the case, the program reports that there is no such graph, or that more pulses are needed.

For measured data with errors the program is not made, see [Questions](9-questions.md#can-measured-data-be-used).

## Tables of a series

See [Random graphs](5-random-graphs.md#series). The first line of the CSV file contains the names of the columns; the last column contains the edges of the graph in the form `g1-v2:3; v2-v2:1`.
