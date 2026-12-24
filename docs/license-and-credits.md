# License and credits

## The program

*Commensurable Graph Reconstruction* is written by [Aleksandr Kaplun](https://a-kaplun-mphys.github.io/) and released under the [MIT License](../LICENSE). You may use it, change it and pass it on, also as a part of other programs,
if the copyright notice and the text of the license stay with it. There is no warranty.

If the program is useful for your work, please cite it together with the article. The data are in [CITATION.cff](../CITATION.cff) and on the page *About*.

Parts of the code and of the documentation were developed with the assistance of Claude, an AI assistant by Anthropic.

## Libraries

| Library | Used for | License |
|---|---|---|
| [python-flint](https://github.com/flintlib/python-flint) | exact linear algebra | MIT License |
| [FLINT](https://flintlib.org/), a part of python-flint | the same | GNU Lesser General Public License, version 3 or later |
| [GMP](https://gmplib.org/), a part of python-flint | long integers | GNU Lesser General Public License, version 3, or GNU General Public License, version 2 |
| [MPFR](https://www.mpfr.org/), a part of python-flint | needed by FLINT | GNU Lesser General Public License, version 3 or later |
| [SymPy](https://www.sympy.org/) | reading lengths with square roots | BSD License |
| [mpmath](https://mpmath.org/) | decimal values of exact lengths | BSD License |
| [Python](https://www.python.org/) | the language of the program | Python Software Foundation License |
| [Tcl/Tk](https://www.tcl-lang.org/) | the window | Tcl/Tk License (BSD style) |
| [NumPy](https://numpy.org/) | only the numerical checks in `article/statements.py` | BSD License |
| [PyInstaller](https://pyinstaller.org/) | makes the executable | GNU General Public License, version 2 or later, with an exception: programs made with it may have any license |

The texts of the licenses can be read in the program: page [About](program:page/about), button **License texts**.

## The executable

The executable for Windows contains Python, Tcl/Tk, python-flint, SymPy and mpmath, unchanged and with their licenses. FLINT, GMP and MPFR are separate library files (DLL) in it; their source code is found at the addresses above. The
whole source code of the program is public, so the executable can be made again with other versions of these libraries, see the [README](../README.md#starting).
