"""The sign of the program as a picture for the title bar (the file icon.png is made by build_icon.py)."""
import pathlib
import tkinter as tk

FILE = pathlib.Path(__file__).resolve().parent / "icon.png"


def photo(root):
    return tk.PhotoImage(master=root, file=str(FILE))
