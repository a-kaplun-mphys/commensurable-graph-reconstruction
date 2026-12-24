"""A series of random graphs: every graph is reconstructed, and the results are counted as in Table 3 of the article."""
import tkinter as tk
from dataclasses import replace
from tkinter import filedialog, messagebox, ttk

from .. import random_graphs
from ..painting import GOOD, MUTED, NEW
from .board import write_file
from .panels import button
from .theme import GROUND, Tooltip, reveal, scrolled
from .worker import Worker

WIDTHS = {"number": 44, "seed": 72, "interior": 66, "boundary": 44, "cycles": 62, "hidden": 64, "length": 58, "size": 46, "visible": 92, "graphs": 64, "families": 68,
          "complete": 78, "first": 106, "whole": 106, "partial": 108}


class SeriesWindow(tk.Toplevel):
    def __init__(self, app, options, given):
        super().__init__(app.root, background=GROUND)
        self.app, self.look, self.options, self.given = app, app.look, options, given
        px = self.look.px
        self.title("Series of random graphs")
        self.geometry(f"{px(1140)}x{px(640)}")
        self.minsize(px(860), px(460))
        top = ttk.Frame(self, padding=px(12))
        top.pack(fill=tk.X)
        text = random_graphs.describe(options)
        ttk.Label(top, text=text[0].upper() + text[1:] + f"; seeds from {options.seed}", font=self.look.fonts["bold"], wraplength=px(1080), justify="left").pack(anchor="w")
        ttk.Label(top, text="Every graph is reconstructed from its response. A double click opens a graph in the main window.", style="Muted.TLabel").pack(anchor="w", pady=(px(3), px(8)))
        row = ttk.Frame(top)
        row.pack(fill=tk.X)
        self.number, self.seconds, self.everything = tk.StringVar(value="50"), tk.StringVar(value="5"), tk.BooleanVar(value=True)
        for text, variable, low, high, tip in (("graphs", self.number, 1, 100000, "How many random graphs."),
                                               ("seconds for each", self.seconds, 1, 3600, "The search is stopped after this time; then it is not known whether there are other graphs.")):
            ttk.Label(row, text=text).pack(side=tk.LEFT, padx=(0, px(5)))
            box = ttk.Spinbox(row, textvariable=variable, from_=low, to=high, width=6)
            box.pack(side=tk.LEFT, padx=(0, px(16)))
            Tooltip(box, tip)
        box = ttk.Checkbutton(row, text="look for all graphs with the same response", variable=self.everything)
        box.pack(side=tk.LEFT, padx=(0, px(16)))
        Tooltip(box, "Otherwise the search ends with the first graph found.")
        self.start_button = button(row, "Start", self.start, style="Accent.TButton")
        self.start_button.pack(side=tk.LEFT)
        self.stop_button = button(row, "Stop", self.stop, style="TButton", state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=px(6))
        self.save_button = button(row, "Save as CSV…", self.save, "The table with the edges of all graphs, for a spreadsheet.", "TButton", state=tk.DISABLED)
        self.save_button.pack(side=tk.RIGHT)
        self.bar = ttk.Progressbar(top, mode="determinate")
        self.bar.pack(fill=tk.X, pady=(px(10), 0))
        self.message = ttk.Label(top, style="Muted.TLabel")
        self.message.pack(anchor="w", pady=(px(4), 0))
        self.summary = ttk.Label(self, justify="left", padding=(px(14), px(8)), font=self.look.fonts["normal"])
        self.summary.pack(side=tk.BOTTOM, anchor="w")
        frame, self.table = scrolled(self, ttk.Treeview, self.look, horizontal=True, columns=[key for key, _ in random_graphs.COLUMNS], show="headings")
        frame.pack(fill=tk.BOTH, expand=True, padx=px(12))
        for key, title in random_graphs.COLUMNS:
            self.table.heading(key, text=title, command=lambda k=key: self._sort(k))
            self.table.column(key, width=px(WIDTHS[key]), anchor="center", stretch=False)
        for name, color in (("several", NEW), ("unrelated", "#c2410c"), ("stopped", MUTED), ("none", "#b91c1c"), ("one", GOOD)):
            self.table.tag_configure(name, foreground=color)
        self.table.bind("<Double-Button-1>", lambda _e: self._open())
        self.rows, self.worker, self._down = [], Worker(self), {}
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda _e: self.stop())

    def start(self):
        try:
            number, seconds = int(self.number.get()), float(self.seconds.get().replace(",", "."))
            if number < 1 or seconds <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Series", "The number of the graphs and the time must be positive numbers.", parent=self)
            return
        self.rows = []
        self.table.delete(*self.table.get_children())
        self.summary.configure(text="")
        self.bar.configure(maximum=number, value=0)
        for b, on in ((self.start_button, False), (self.stop_button, True), (self.save_button, False)):
            b.configure(state=tk.NORMAL if on else tk.DISABLED)
        everything, options, given = self.everything.get(), self.options, self.given

        def work(job):
            rows = []
            for k in range(number):
                if job.stopped():
                    break
                row = random_graphs.one_of_series(replace(options, seed=options.seed + k), k + 1, seconds, everything, job.stopped, given)
                if job.stopped() and row["complete"] != "complete":
                    break
                rows.append(row)
                job.live(rows)
            return rows

        self.worker.start(work, done=self._done, failed=self._failed, live=self._show)
        self.message.configure(text="Computing…")

    def stop(self):
        self.worker.stop()

    def _show(self, rows):
        """The new rows are added to the table."""
        rows = list(rows)                                        # the other thread goes on adding rows
        for r in rows[len(self.rows):]:
            tag = "none" if not r["graphs"] else "stopped" if r["complete"] != "complete" else "one" if r["graphs"] == 1 else "several" if r["families"] == 1 else "unrelated"
            values = ["–" if r[key] is None else f"{r[key]:.3f}" if isinstance(r[key], float) else r[key] for key, _ in random_graphs.COLUMNS]
            self.table.insert("", tk.END, iid=str(r["number"]), values=values, tags=(tag,))
        self.rows = rows
        self.bar.configure(value=len(self.rows))
        self.message.configure(text=f"{len(self.rows)} of {self.number.get()} graphs")
        numbers = random_graphs.statistics(self.rows)
        half = -(-len(numbers) // 2)
        self.summary.configure(text="\n".join("      ".join(f"{what}: {value}" for what, value in numbers[k::half]) for k in range(half)))
        if self.rows and not self._down:                         # after the summary, which takes room from the table
            reveal(self.table, str(self.rows[-1]["number"]))

    def _done(self, rows, stopped):
        self._show(rows or [])
        self.message.configure(text=f"{'Stopped after' if stopped else 'Finished:'} {len(self.rows)} graph{'s' if len(self.rows) != 1 else ''}.")
        self._ready()

    def _failed(self, text):
        self._ready()
        messagebox.showerror("Series", text, parent=self)

    def _ready(self):
        for b, on in ((self.start_button, True), (self.stop_button, False), (self.save_button, bool(self.rows))):
            b.configure(state=tk.NORMAL if on else tk.DISABLED)

    def _sort(self, key):
        """A click on the head of a column sorts the table."""
        down = self._down[key] = not self._down.get(key, False)
        order = sorted(self.rows, key=lambda r: (r[key] is None, r[key] if r[key] is not None else 0), reverse=not down)
        for k, r in enumerate(order):
            self.table.move(str(r["number"]), "", k)

    def _open(self):
        chosen = self.table.selection()
        if chosen:
            row = next(r for r in self.rows if str(r["number"]) == chosen[0])
            self.app.load(row["data"], f"Random graph {row['seed']}", row["data"]["description"])
            self.app.root.lift()

    def save(self):
        name = filedialog.asksaveasfilename(parent=self, defaultextension=".csv", initialfile="series.csv", filetypes=[("Tables", "*.csv")])
        if name:
            write_file(self, name, random_graphs.csv_text(self.rows))

    def close(self):
        self.worker.close()
        self.destroy()
