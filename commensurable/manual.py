"""The documentation in the folder docs/: the same files are read on GitHub and in the page Documentation of the window.

The files use a small part of Markdown: headings, paragraphs, lists, tables, blocks of code, notes (lines with ``>``), pictures, **bold**, *italic*, ``code`` and
links. A link can lead to another file or heading, to the net, or to something in the program: ``program:example/main`` opens an example and
``program:page/report`` a page of the window.
"""
import pathlib
import re

FOLDER = pathlib.Path(__file__).resolve().parent.parent / "docs"
FILES = ("README.md", "1-first-steps.md", "2-the-window.md", "3-the-method.md", "4-examples.md", "5-random-graphs.md", "6-reports-and-files.md", "7-command-line-and-python.md",
         "8-the-article.md", "9-questions.md", "license-and-credits.md")

_SPANS = re.compile(r"`(?P<code>[^`]+)`|\*\*(?P<bold>.+?)\*\*|(?<![\w*])\*(?P<italic>[^*\s][^*]*?)\*(?![\w*])|\[(?P<text>[^\]]+)\]\((?P<target>[^)\s]+)\)"
                    r"|<sub>(?P<sub>.*?)</sub>|<sup>(?P<sup>.*?)</sup>")
_LOWERED = dict(zip("0123456789aehijklmnoprstuvxγ", "₀₁₂₃₄₅₆₇₈₉ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓᵧ"))


def anchor(text):
    """The name of a heading in a link, as on GitHub."""
    return re.sub(r"[^\w\- ]", "", re.sub(r"[*`]", "", text).lower()).strip().replace(" ", "-")


def spans(text):
    """[(style, text, target)]; styles: "", "code", "bold", "italic", "link", "sub", "sup"."""
    out, last = [], 0
    for m in _SPANS.finditer(text):
        if m.start() > last:
            out.append(("", text[last:m.start()], None))
        if m["target"]:
            out.append(("link", re.sub(r"[*`]", "", m["text"]), m["target"]))
        else:
            style = m.lastgroup
            out.append((style, m[style], None))
        last = m.end()
    if last < len(text):
        out.append(("", text[last:], None))
    return out


def plain(text):
    """The text without marks; indices become the small letters of Unicode."""
    return "".join("".join(_LOWERED.get(c, c) for c in piece) if style == "sub" else piece for style, piece, _ in spans(text))


def parse(text):
    """The blocks of a file: ("head", level, text), ("par", text), ("list", [(ordered number or "", depth, text)]), ("table", head, rows), ("code", text),
    ("note", text), ("picture", caption, file), ("line",)."""
    lines, k, out = text.replace("\r\n", "\n").split("\n"), 0, []
    item = re.compile(r"^(\s*)(?:([-*])|(\d+)\.)\s+(.*)$")
    while k < len(lines):
        line = lines[k]
        if not line.strip():
            k += 1
        elif line.startswith("```"):
            end = next((i for i in range(k + 1, len(lines)) if lines[i].startswith("```")), len(lines))
            out.append(("code", "\n".join(lines[k + 1:end])))
            k = end + 1
        elif re.match(r"^#{1,4} ", line):
            level = len(line) - len(line.lstrip("#"))
            out.append(("head", level, line[level:].strip()))
            k += 1
        elif re.match(r"^!\[[^\]]*\]\([^)]+\)\s*$", line):
            m = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)", line)
            out.append(("picture", m[1], m[2]))
            k += 1
        elif line.startswith("|") and k + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|\s*$", lines[k + 1]):
            cells = lambda row: [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", row.strip().strip("|"))]
            head, rows = cells(line), []
            k += 2
            while k < len(lines) and lines[k].startswith("|"):
                rows.append(cells(lines[k]))
                k += 1
            out.append(("table", head, rows))
        elif line.startswith(">"):
            part = []
            while k < len(lines) and lines[k].startswith(">"):
                part.append(lines[k][1:].strip())
                k += 1
            out.append(("note", " ".join(part)))
        elif re.match(r"^(-{3,}|\*{3,})$", line.strip()):
            out.append(("line",))
            k += 1
        elif item.match(line):
            entries = []
            while k < len(lines) and lines[k].strip():
                m = item.match(lines[k])
                if m:
                    entries.append([m[3] or "", len(m[1]) // 2, m[4]])
                elif lines[k][:1] in " \t" and entries:
                    entries[-1][2] += " " + lines[k].strip()
                else:
                    break
                k += 1
                if k < len(lines) - 1 and not lines[k].strip() and item.match(lines[k + 1]):      # an empty line between two entries
                    k += 1
            out.append(("list", [tuple(e) for e in entries]))
        else:
            part = []
            while k < len(lines) and lines[k].strip() and not re.match(r"^(#{1,4} |```|\||>|!\[)", lines[k]) and not (part and item.match(lines[k])):
                part.append(lines[k].strip())
                k += 1
            out.append(("par", " ".join(part)))
    return out


def load(name):
    """The blocks of a file of the documentation."""
    return parse((FOLDER / name).read_text(encoding="utf-8"))


def available():
    return (FOLDER / FILES[0]).exists()


def contents():
    """[(file, title, [(anchor, heading)])]"""
    out = []
    for name in FILES:
        blocks = load(name)
        title = next(plain(b[2]) for b in blocks if b[0] == "head" and b[1] == 1)
        out.append((name, title, [(anchor(b[2]), plain(b[2])) for b in blocks if b[0] == "head" and b[1] == 2]))
    return out


def examples_page():
    """The text of 4-examples.md, made from the library; build_docs.py writes it, and a test compares it with the file."""
    from .examples import GROUPS, LIBRARY
    out = ["# Examples", "",
           f"The library contains {len(LIBRARY)} graphs. Each of them shows something of its own. In the window a click on the name opens the example; "
           "on the command line the short name is used, for instance `python -m commensurable.procedure --example three --all`.", "",
           "The column *graphs* tells how many graphs have the same response (with lengths which are multiples of the step). These numbers come from complete searches, and the tests of the program "
           "compute them again.", "", "![Some of the examples](images/examples.png)", ""]
    for group in GROUPS:
        chosen = [e for e in LIBRARY if e.group == group]
        placed = any(e.place for e in chosen)
        out += [f"## {group}", "", "| Example | Short name |" + (" In the article |" if placed else "") + " Graphs | What it shows |", "|---|---|" + ("---|" if placed else "") + "---|---|"]
        for e in chosen:
            text = re.sub(r"\s+", " ", e.text).replace("|", "\\|")
            number = "?" if e.secret else str(e.graphs) + (f" ({e.families} after gluing)" if 1 < e.families < e.graphs else "")
            out.append(f"| [{e.title}](program:example/{e.key}) | `{e.key}` |" + (f" {e.place or '–'} |" if placed else "") + f" {number} | {text} |")
        out.append("")
    out += ["## Things to try", "",
            "- Open *Main example*, find all graphs, and look at the page *Details*: ten choices of the first layer, nine of them rejected.",
            "- Open *Main example* and attach a boundary edge at the vertex b (right mouse button on the vertex). Now nothing is hidden, and Step 3 finds the graph without any search (Theorem 3).",
            "- Open any example with several graphs, choose a graph on the page *All graphs*, press **Take as given graph**, and find all graphs again: the list is the same.",
            "- Open *Folding a loop* and change the step (*more options*): the number of graphs grows.",
            "- Open *Tree with 36 boundary vertices* and compare the two methods.",
            "- Compare *Anthracene* and *Phenanthrene*: the same formula, different responses.", ""]
    return "\n".join(out)


def problems():
    """Links and pictures which lead nowhere, and wrong tables: a list of texts."""
    from .examples import BY_KEY
    out, headings = [], {}
    for name in FILES:
        headings[name] = {anchor(b[2]) for b in load(name) if b[0] == "head"}
    pages = {"graph", "steps", "details", "response", "distances", "result", "all", "report", "manual", "about", "random", "examples"}
    for name in FILES:
        text = (FOLDER / name).read_text(encoding="utf-8")
        for block in parse(text):
            if block[0] == "picture" and not (FOLDER / block[2]).exists():
                out.append(f"{name}: there is no picture {block[2]}")
            if block[0] == "table":
                out += [f"{name}: a row of a table has {len(row)} cells instead of {len(block[1])}: {row[0]}" for row in block[2] if len(row) != len(block[1])]
        for m in re.finditer(r"(?<!!)\[[^\]]+\]\(([^)\s]+)\)", re.sub(r"```.*?```", "", text, flags=re.S)):
            target = m[1]
            if target.startswith("http"):
                continue
            if target.startswith("program:"):
                kind, _, what = target[8:].partition("/")
                if not (kind == "example" and what in BY_KEY or kind == "page" and what in pages):
                    out.append(f"{name}: {target}")
                continue
            file, _, part = target.partition("#")
            file = file or name
            if file in headings:
                if part and part not in headings[file]:
                    out.append(f"{name}: there is no heading {target}")
            elif not (FOLDER / file).exists() and (FOLDER.parent / "main.py").exists():      # the executable contains only this folder of the project
                out.append(f"{name}: there is no file {target}")
    return out
