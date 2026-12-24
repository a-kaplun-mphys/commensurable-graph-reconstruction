"""Makes the list of the examples and the pictures of the documentation in docs/. The files are a part of the project, so this is needed only after a change of
the window or of the library. It needs a display (on a server: xvfb-run), ImageMagick (import), rsvg-convert and Pillow.

    python build_docs.py                 everything
    python build_docs.py --text          only the list of the examples
    python build_docs.py --large         only window.png for the README, with the resolution of the display; on a server:
                                         xvfb-run -s "-screen 0 2800x1900x24 -dpi 192" python build_docs.py --large
"""
import io
import subprocess
import sys
import time
import tkinter as tk

from commensurable import manual, painting
from commensurable.examples import BY_KEY

IMAGES = manual.FOLDER / "images"
WIDTH = 684                                                      # pictures of this width fit into the window without scaling


def paint(name, width, height, function):
    """A picture of painting.py as PNG."""
    from PIL import Image
    sheet = painting.Sheet(width, height)
    function(sheet)
    done = subprocess.run(["rsvg-convert"], input=sheet.svg().encode(), capture_output=True, check=True)
    image = Image.new("RGB", (width, height), "white")
    drawn = Image.open(io.BytesIO(done.stdout)).convert("RGBA")
    image.paste(drawn, mask=drawn.split()[3])
    image.save(IMAGES / name)


def gallery(sheet):
    """Twelve examples side by side."""
    from commensurable import graphs
    from commensurable.procedure import load_edges
    keys = ("main", "three", "partner", "wheel", "pair", "fano", "petersen", "cube", "ladder", "sierpinski", "coronene", "cables")
    columns, wide, high = 4, sheet.width / 4, sheet.height / 3
    for k, key in enumerate(keys):
        e, x, y = BY_KEY[key], wide * (k % columns), high * (k // columns)
        edges = load_edges(e.data())
        _, numbers = graphs.common_step([n for _, _, n in edges])
        edges = [(a, b, n) for (a, b, _), n in zip(edges, numbers)]
        kinds = {v: graphs.BOUNDARY if n == 1 else graphs.INTERIOR for v, n in graphs.valences(edges).items()}
        sheet.box(x + 4, y + 4, x + wide - 4, y + high - 4, "#ffffff", painting.FAINT, 1, 8)
        painting.paint_given(sheet, edges, e.places, None, kinds, graphs.hidden_vertices(edges), box=(x + 6, y + 6, x + wide - 6, y + high - 28), margin=16, lengths=False, names=False,
                             captions=False)
        for n, line in enumerate(painting.wrapped(sheet, e.title, wide - 16, "tiny").split("\n")[:2]):
            sheet.text(x + wide / 2, y + high - 24 + 11 * n, line, painting.INK, "tiny")


def pictures(large=False):
    """The pictures of the window; ``large``: only the one for the README."""
    from PIL import Image
    from commensurable.window import Window
    root = tk.Tk()
    window = Window(root)
    k = window.look.scale
    root.geometry(f"{round(1400 * k)}x{round(860 * k)}+0+0" if large else f"{round(1140 * k)}x{round(720 * k)}+0+0")

    def wait(seconds=0.4):
        end = time.time() + seconds
        while time.time() < end:
            root.update()
            time.sleep(0.005)

    def finish():
        while window.worker.busy:
            wait(0.05)
        wait()

    def shot(name, widget, width=None, bottom=None):
        """The part of the screen with this widget."""
        wait()
        done = subprocess.run(["import", "-window", "root", "png:-"], capture_output=True, check=True)
        image = Image.open(io.BytesIO(done.stdout)).convert("RGB")
        x, y = widget.winfo_rootx(), widget.winfo_rooty()
        image = image.crop((x, y, x + widget.winfo_width(), y + (bottom or widget.winfo_height())))
        if width and image.width != width:
            image = image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)
        image.save(IMAGES / name)

    wait(1)
    if large:
        window.find_one()
        finish()
        window.go(3)
        shot("window.png", root, 1800)
        root.destroy()
        return
    shot("left-graph.png", window.left)
    window.find_one()
    finish()
    window.go(3)
    shot("overview.png", root, WIDTH)
    shot("procedure.png", window.pages, WIDTH)
    window.open_example("three")
    window.left.select(window.examples)
    shot("left-examples.png", window.left)
    window.find_all()
    finish()
    shot("all.png", window.pages, WIDTH)
    window.pages.select(window.details_page)
    wait()
    window.details_page.side.sashpos(0, round(210 * k))
    wait()
    shot("details.png", window.pages, WIDTH)
    window.pages.select(window.report_page)
    wait()
    shot("report.png", window.pages, WIDTH)
    window.left.select(window.random)
    window.random.vars["seed"].set("1")
    root.geometry(f"{round(1140 * k)}x{round(800 * k)}+0+0")
    shot("left-random.png", window.left)
    window.random.series()
    wait()
    series = window.random.window
    series.geometry(f"{round(1130 * k)}x{round(500 * k)}+0+0")
    series.number.set("40")
    series.start()
    while series.worker.busy:
        wait(0.05)
    shot("series.png", series, WIDTH)
    root.destroy()


if __name__ == "__main__":
    IMAGES.mkdir(parents=True, exist_ok=True)
    (manual.FOLDER / "4-examples.md").write_text(manual.examples_page(), encoding="utf-8")
    if "--large" in sys.argv:
        pictures(True)
    elif "--text" not in sys.argv:
        paint("scheme.png", WIDTH, 84, lambda s: painting.paint_scheme(s, "space", [], 0))
        paint("examples.png", WIDTH, 520, gallery)
        pictures()
    for line in manual.problems():
        print("problem:", line)
    print("the documentation is written")
