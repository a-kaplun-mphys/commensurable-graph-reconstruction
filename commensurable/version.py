"""Version and credits. The version is changed only here; the window, the executable, the reports and ``--version`` read it from here."""

__version__ = "3.0.0"
DATE = "24 December 2026"

APP_NAME = "Commensurable Graph Reconstruction"
APP_ID = "CommensurableReconstruction"          # used for the executable file name
DESCRIPTION = ("Step-by-step reconstruction of a Kirchhoff graph with commensurable edge lengths from its "
               "boundary response and the eikonal algebra")
AUTHOR = "Aleksandr Kaplun"
AFFILIATION = "Technion – Israel Institute of Technology"
YEAR = 2026
LICENSE = "MIT License"
AUTHOR_URL = "https://a-kaplun-mphys.github.io/"
AUTHOR_LINK_TEXT = "a-kaplun-mphys.github.io"
ORCID_URL = "https://orcid.org/0000-0003-4666-7911"
GITHUB_URL = "https://github.com/a-kaplun-mphys/commensurable-graph-reconstruction"
ISSUES_URL = GITHUB_URL + "/issues"
CREDITS = f"{AUTHOR}, {YEAR}"
ARTICLE = ("A. Kaplun. Reconstruction of Kirchhoff graphs with commensurable edge lengths from the boundary "
           "response and the eikonal algebra.")
CITATION = f"""@misc{{commensurable_reconstruction,
  author       = {{A. Kaplun}},
  title        = {{Commensurable Graph Reconstruction: program and computations}},
  howpublished = {{\\url{{{GITHUB_URL}}}}},
  year         = {{{YEAR}}},
  note         = {{Software, version {__version__}}}
}}"""


def version_tuple(length=4):
    numbers = [int(part) for part in __version__.split("-")[0].split("+")[0].split(".")]
    return tuple((numbers + [0] * length)[:length])
