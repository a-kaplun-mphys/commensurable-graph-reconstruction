"""The license of the program and those of Python and the libraries it uses, as they are given in their packages. The executable contains them, too."""
import importlib.metadata
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIBRARIES = ("python-flint", "sympy", "mpmath")


def python_license():
    """The file with the license of Python, or None."""
    places = (ROOT / "licenses" / "python" / "LICENSE.txt", pathlib.Path(sys.base_prefix) / "LICENSE.txt", pathlib.Path(os.__file__).parent / "LICENSE.txt")
    return next((file for file in places if file.is_file()), None)


def texts(tk_library=""):
    """[(names, text)]: first the program, then the libraries, Python and Tk. A text which several packages have in common is given once, with all their names."""
    files = [("Commensurable Graph Reconstruction", ROOT / "LICENSE")]
    for library in LIBRARIES:
        try:
            package = importlib.metadata.distribution(library)
        except importlib.metadata.PackageNotFoundError:
            continue
        for file in package.files or ():
            if ".dist-info" in str(file) and re.search(r"licen[cs]e|copying", file.name, re.I):
                inside = file.parent.name if ".libs" in str(file.parent) else ""        # a library inside of python-flint, for example gmp-6.3.0
                files.append((f"{library} {package.version}" + (f": {inside}" if inside else "") + f" ({file.name})", pathlib.Path(file.locate())))
    files += [("Python", python_license()), ("Tk", pathlib.Path(tk_library or os.devnull) / "license.terms")]
    found = {}
    for name, file in files:
        if file is not None and file.is_file():
            found.setdefault(file.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").strip("\n"), []).append(name)
    return [(names, text) for text, names in found.items()]
