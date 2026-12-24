"""Entry point of Commensurable Graph Reconstruction.

    python main.py                    the window
    python main.py graph.json         the window with this graph or response
    python main.py --version
    python main.py --check [FILE]     a short test of everything (the executable is tested with it after it is built); FILE: where an error is written
"""
import pathlib
import sys
import time
import traceback

from commensurable.version import APP_NAME, CREDITS, __version__


def check_computations():
    """Reconstructs examples with both methods and writes the reports."""
    from commensurable import native, report
    from commensurable.details import details_text
    from commensurable.examples import BY_KEY
    from commensurable.procedure import from_graph, load_edges, reconstruct
    from commensurable.random_graphs import Options, make
    if native.file_name() == "listing-windows-x86_64.dll" and not native.available():
        raise RuntimeError(f"the compiled code for the search cannot be used: {native.error}")
    for key, method in (("main", "space"), ("three", "space"), ("tree", "peeling")):
        example = BY_KEY[key]
        run = from_graph(load_edges(example.data()))
        run.method = method
        reconstruct(run, wanted=None)
        if not (run.complete and len(run.solutions) == example.graphs and all(check.passed for s in run.solutions for check in s.checks)):
            raise RuntimeError(f"the example “{example.title}” was not reconstructed")
        if "--- Graph 1 " not in details_text(run):
            raise RuntimeError("the detailed record is not complete")
        document = report.build(run, "full", example.title, places=example.places)
        if not (report.to_html(document) and report.to_latex(document) and report.to_text(document)):
            raise RuntimeError("the report is empty")
    load_edges({"edges": [{"a": a, "b": b, "length": n} for a, b, n in (("g1", "x", "sqrt(2)"), ("x", "x", "3*sqrt(2)"))]})
    make(Options(interior=40, boundary=20, cycles=30, longest=9, seed=1))


def check_window():
    """Opens the window invisibly, reconstructs the main example and shows all pages. Without a display nothing is done."""
    import tkinter
    from commensurable import licenses, manual
    from commensurable.window import Window
    if not manual.available() or manual.problems():
        raise RuntimeError("the documentation is not complete: " + "; ".join(manual.problems() if manual.available() else ["there are no files"]))
    if getattr(sys, "frozen", False) and not all(any(words in text for _, text in licenses.texts()) for words in ("Aleksandr Kaplun", "GNU LESSER GENERAL PUBLIC LICENSE")):
        raise RuntimeError("the licenses are not complete")
    try:
        root = tkinter.Tk()
    except tkinter.TclError:
        return
    problems = []
    root.report_callback_exception = lambda *error: problems.append("".join(traceback.format_exception(*error)))
    try:
        root.attributes("-alpha", 0.0)
    except tkinter.TclError:
        pass
    window = Window(root)

    def wait(seconds):
        end = time.time() + seconds
        while time.time() < end or window.worker.busy and time.time() < end + 60:
            root.update()
            time.sleep(0.005)

    wait(0.5)
    window.find_all()
    wait(0.5)
    for page in window.pages.tabs:
        window.pages.select(page)
        wait(0.1)
    found = window.run is not None and window.run.complete
    window.worker.close()
    root.destroy()
    if problems or not found:
        raise RuntimeError("the window does not work:\n" + "\n".join(problems))


def main(arguments):
    if "--version" in arguments:
        print(f"{APP_NAME} {__version__} - {CREDITS}")
        return 0
    if "--check" in arguments:
        try:
            check_computations()
            check_window()
        except Exception:
            position = arguments.index("--check") + 1
            if position < len(arguments):                       # the executable has no console
                pathlib.Path(arguments[position]).write_text(traceback.format_exc(), encoding="utf-8")
            else:
                traceback.print_exc()
            return 1
        return 0
    from commensurable.window import launch
    launch(file=next((a for a in arguments if not a.startswith("-")), None))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
