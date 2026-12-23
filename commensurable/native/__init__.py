"""The inner loop of Step 4 in C (``listing.c``): the same search as ``LayerSearch._bounded_block``, the same results in the same order, but faster.

The compiled libraries are in this folder; ``build_native.py`` makes them. If there is none for this system, or if the numbers are too large for 128
bits, the program uses the Python code. ``enabled = False`` switches the library off.
"""
import ctypes
import pathlib
import platform
import sys

VERSION = 1
ENDS, WAVES, PAIRS, DEPTH, VALENCE = 16, 8, 36, 64, 128           # the same as in listing.c
LARGEST = 1 << 126
MASK = (1 << 62) - 1

enabled = True
error = ""                                                      # why the library is not used


def file_name(system=sys.platform, machine=platform.machine()):
    """The name of the library for a system, e.g. listing-windows-x86_64.dll."""
    machine = {"amd64": "x86_64", "x64": "x86_64", "aarch64": "arm64"}.get(machine.lower(), machine.lower())
    system, suffix = {"win32": ("windows", "dll"), "darwin": ("macos", "dylib")}.get(system, ("linux", "so"))
    return f"listing-{system}-{machine}.{suffix}"


_Question = ctypes.CFUNCTYPE(ctypes.c_int)


def _load():
    global error
    path = pathlib.Path(__file__).resolve().parent / file_name()
    if not path.exists():
        error = f"there is no {path.name}"
        return None
    try:
        library = ctypes.CDLL(str(path))
        if library.listing_version() != VERSION:
            error = f"{path.name} belongs to another version of the program"
            return None
    except (OSError, AttributeError) as problem:
        error = f"{path.name} cannot be loaded: {problem}"
        return None
    word, number, pointer = ctypes.c_int64, ctypes.c_int, ctypes.POINTER
    library.listing_open.restype = ctypes.c_void_p
    library.listing_open.argtypes = [number, number, number, pointer(ctypes.c_int32), pointer(ctypes.c_int32), pointer(word), pointer(ctypes.c_int32),
                                     pointer(word), pointer(word), number, number, _Question]
    library.listing_next.restype = number
    library.listing_next.argtypes = [ctypes.c_void_p, pointer(word), word, number, pointer(word), pointer(word)]
    library.listing_finished.argtypes = library.listing_close.argtypes = [ctypes.c_void_p]
    library.listing_close.restype = None
    return library


_library = _load()


def available():
    return enabled and _library is not None


def text():
    """Which code is used, for the report."""
    return "compiled code" if available() else "Python code" + (f" ({error})" if error and enabled else "")


def fits(size, width, pairs, count, top, goal, multiple, cap, budget):
    """Are all the numbers of the search small enough? ``top``: the largest step, ``goal``: the largest number to be reached."""
    return (size <= ENDS and width <= WAVES and pairs <= PAIRS and 0 < count <= DEPTH and cap <= VALENCE and top * count < 1 << 31
            and 2 * (count * top) ** 2 * multiple < LARGEST and 2 * goal * max(budget, cap) < LARGEST)


def listing(left, steps, pairs, goal, multiple, cap, budget, check):
    """Yields the choices [(numbers of the ends, valence, s), ...]. ``check`` is called from time to time; an exception in it stops the search.
    The generator yields also the numbers of elementary steps: ("ticks", n)."""
    size, width, number = len(steps), len(steps[0]), len(pairs)
    small, word = ctypes.c_int32, ctypes.c_int64
    raised = []

    def ask():
        try:
            check()
            return 0
        except BaseException as problem:                                 # raised again below, in Python
            raised.append(problem)
            return 1

    def halves(values):
        return (word * (2 * len(values)))(*[half for n in values for half in (n & MASK, n >> 62)])

    question = _Question(ask)
    handle = _library.listing_open(size, width, number, (small * number)(*[v for v, _ in pairs]), (small * number)(*[w for _, w in pairs]),
                                   (word * (size * width))(*[a for row in steps for a in row]), (small * size)(*left), halves(goal),
                                   halves([multiple]), cap, budget, question)
    if not handle:
        raise MemoryError("listing_open")
    try:
        if _library.listing_finished(handle):
            yield "ticks", 1
            return
        limit, length, ticks = 16, word(), word()
        room = 1 << 12                                                   # more than one result needs
        out = (word * room)()
        while not _library.listing_finished(handle):
            results = _library.listing_next(handle, out, room, limit, length, ticks)
            yield "ticks", ticks.value
            if results < 0:
                raise raised[0]
            data, at = out[:length.value], 0
            for _ in range(results):
                depth, chosen = data[at], []
                at += 1
                for _ in range(depth):
                    middle, end = at + 1 + size, at + 1 + size + width
                    chosen.append((tuple(data[at + 1:middle]), data[at], tuple(data[middle:end])))
                    at = end
                yield chosen
            if limit == 16:                                               # the first ones soon, the others in large portions
                limit, room = 4096, 1 << 16
                out = (word * room)()
    finally:
        _library.listing_close(handle)
