# Computations of the article

Everything that the article states about computations, and numerical checks of its statements. The results of a complete run
are in [`results/`](results). Run the scripts from the project folder:

```bash
python -m pip install -r requirements-article.txt
python article/examples.py            # a second
python article/statements.py          # a few seconds
python article/small_graphs.py        # about 7 minutes
python article/random_graphs.py       # about half an hour; one series: hidden, open, large or simple
```

| In the article | Script | Result |
|---|---|---|
| Section 2.3, table of the pulses | `examples.py` | `results/examples.txt` |
| Sections 5.1–5.5, main example: N, total length, coordinates, F(k), Φ(k), the 10 choices of the first layer | `examples.py` | `results/examples.txt` |
| Section 5.6, second example: the search tree (A)–(D), the three graphs | `examples.py` | `results/examples.txt` |
| Section 8, table of all small graphs | `small_graphs.py` | `results/small_graphs.txt` |
| Section 8, random graphs without hidden vertices, table of random graphs with hidden vertices, graphs with 30 interior vertices, graphs without loops and parallel edges | `random_graphs.py` | `results/random_graphs.txt` |
| Checks of Theorem 2, Lemma 6.2, Propositions 2, 4, 5, 7, 8, 9, 10, 11, Corollary 2; the graphs without loops and parallel edges in Section 7.3, among them the 30 Fano planes | `statements.py` | `results/statements.txt` |

The checks are not proofs; the proofs are in the article. The reconstruction is done in exact rational arithmetic. Double precision
is used only in `statements.py`, for the eikonals and for the waves with a potential.

All the graphs are enumerated or drawn with fixed seeds, and a search which is given up is given up after a fixed number of elementary
steps, not after a fixed time (`random_graphs.py` uses only the Python code of the search, because the compiled code counts its steps differently). So everything except the times does not depend on the computer. (The random numbers are those of
the module `random` of Python; the results were obtained with Python 3.12.)

`common.py` contains the model of the random graphs of the article. The generator of the program (`commensurable/random_graphs.py`)
is another one: it makes many kinds of graphs, of any size.
