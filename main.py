"""Entry point of Commensurable Graph Reconstruction.

    python main.py              the window
    python main.py --version
    python main.py --check      a small computation without a window (used to test the executable)
"""
import sys
import traceback

from commensurable.version import APP_NAME, CREDITS, __version__


def self_check():
    """Imports everything and reconstructs an example."""
    import commensurable.gui  # noqa: F401
    from commensurable import native
    from commensurable.details import details_text
    from commensurable.examples import EXAMPLES, random_graph
    from commensurable.procedure import from_graph, load_edges, reconstruct
    run = reconstruct(from_graph(load_edges(EXAMPLES["main example of the article (Figure 1)"])), wanted=None)
    if native.file_name() == "listing-windows-x86_64.dll" and not native.available():
        raise RuntimeError(f"the compiled code for the search cannot be used: {native.error}")
    irrational = [("g1", "x", "sqrt(2)"), ("x", "x", "3*sqrt(2)")]
    load_edges({"edges": [{"a": a, "b": b, "length": n} for a, b, n in irrational]})
    random_graph(40, 20, 30, 9)
    if not (run.complete and run.solutions and all(check.passed for check in run.solutions[0].checks)):
        raise RuntimeError("the example was not reconstructed")
    if "This is the graph 1" not in details_text(run):
        raise RuntimeError("the detailed record is not complete")
    tree = from_graph(load_edges(EXAMPLES["tree"]))
    tree.method = "peeling"
    if not reconstruct(tree, wanted=None).complete or tree.solutions[0].relation != "isometric":
        raise RuntimeError("the leaf peeling does not work")


def main(arguments):
    if "--version" in arguments:
        print(f"{APP_NAME} {__version__} - {CREDITS}")
        return 0
    if "--check" in arguments:
        try:
            self_check()
        except Exception:
            position = arguments.index("--check") + 1
            if position < len(arguments):                       # the executable has no console
                with open(arguments[position], "w", encoding="utf-8") as handle:
                    handle.write(traceback.format_exc())
            else:
                traceback.print_exc()
            return 1
        return 0
    from commensurable.gui import launch
    launch()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
