"""Version and credits. The version is changed only here; the window, the executable and ``--version`` read it from here."""

__version__ = "2.1.0"

APP_NAME = "Commensurable Graph Reconstruction"
APP_ID = "CommensurableReconstruction"          # used for the executable file name
DESCRIPTION = ("Step-by-step reconstruction of a Kirchhoff graph with commensurable edge lengths from its "
               "boundary response and the eikonal algebra")
AUTHOR = "Aleksandr Kaplun"
YEAR = 2026
AUTHOR_URL = "https://a-kaplun-mphys.github.io/"
AUTHOR_LINK_TEXT = "About me - Aleksandr Kaplun"
CREDITS = f"{AUTHOR}, {YEAR}"
ARTICLE = ("A. Kaplun. Reconstruction of Kirchhoff graphs with commensurable edge lengths from the boundary "
           "response and the eikonal algebra.")


def version_tuple(length=4):
    numbers = [int(part) for part in __version__.split("-")[0].split("+")[0].split(".")]
    return tuple((numbers + [0] * length)[:length])
