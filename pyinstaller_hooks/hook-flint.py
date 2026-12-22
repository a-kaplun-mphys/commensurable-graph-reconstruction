"""PyInstaller hook for python-flint.

The extension modules of python-flint import each other from compiled code, which PyInstaller does not see, and the
Windows wheel keeps its DLLs in the folder python_flint.libs next to the package.
"""
from PyInstaller.utils.hooks import collect_delvewheel_libs_directory, collect_submodules

hiddenimports = collect_submodules("flint", filter=lambda name: not name.startswith("flint.test"))
datas, binaries = collect_delvewheel_libs_directory("flint", libdir_name="python_flint.libs")
