"""Compile the inner loop of the search (commensurable/native/listing.c).

    python -m pip install ziglang
    python build_native.py              # the libraries for Windows and Linux (x86-64), on any system
    python build_native.py --here       # the library for this system only

This is needed only after a change of listing.c, or for a system without a library in commensurable/native: the compiled files are a part of the
project, and without them the program works, too, but slower.
"""
import argparse
import pathlib
import subprocess
import sys

from commensurable import native

FOLDER = pathlib.Path(native.__file__).resolve().parent
TARGETS = {("win32", "x86_64"): "x86_64-windows-gnu", ("linux", "x86_64"): "x86_64-linux-gnu.2.17"}


def compile_for(system, machine, target=None):
    output = FOLDER / native.file_name(system, machine)
    command = [sys.executable, "-m", "ziglang", "cc", "-O3", "-shared", "-s", "-std=c11", "-Wall", "-Wextra", "-fvisibility=hidden"]
    command += ["-target", target] if target else []
    command += ["-fPIC"] if system != "win32" else []
    subprocess.run(command + ["-o", str(output), str(FOLDER / "listing.c")], check=True)
    for rest in ("*.lib", "*.pdb"):
        for file in FOLDER.glob(rest):
            file.unlink()
    print(f"{output.name}: {output.stat().st_size / 1000:.0f} kB")


def main():
    import platform
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--here", action="store_true", help="only for this system")
    if parser.parse_args().here:
        compile_for(sys.platform, platform.machine())
    else:
        for (system, machine), target in TARGETS.items():
            compile_for(system, machine, target)


if __name__ == "__main__":
    main()
