"""Computations in the background: the window stays usable and shows what was found so far."""
import queue
import threading

from ..solver import Cancelled


class Job:
    """One computation. ``progress`` and ``live`` may be called from the thread; the last message of each kind is shown."""

    def __init__(self, messages):
        self.flag, self._messages = threading.Event(), messages

    def stopped(self):
        return self.flag.is_set()

    def progress(self, text):
        self._messages.put(("progress", self, text))

    def live(self, value):
        self._messages.put(("live", self, value))


class Worker:
    """At most one job at a time. The functions ``done(value, stopped)``, ``failed(text)``, ``progress(text)``, ``live(value)`` are called in the window."""

    def __init__(self, widget):
        self.widget, self.job, self.handlers, self.messages = widget, None, {}, queue.Queue()
        self._timer = widget.after(60, self._poll)

    @property
    def busy(self):
        return self.job is not None

    def start(self, work, **handlers):
        """``work(job)`` runs in a thread; its value is given to ``done``."""
        if self.busy:
            return False
        job = self.job = Job(self.messages)
        self.handlers = handlers

        def run():
            try:
                self.messages.put(("done", job, work(job)))
            except Cancelled:
                self.messages.put(("done", job, None))
            except Exception as error:                           # shown to the user, the window stays usable
                self.messages.put(("failed", job, f"{type(error).__name__}: {error}" if not isinstance(error, ValueError) else str(error)))

        threading.Thread(target=run, daemon=True).start()
        return True

    def stop(self):
        if self.job is not None:
            self.job.flag.set()

    def _poll(self):
        try:
            self._read()
        finally:                                                 # also after an error in the window the next messages are read
            self._timer = self.widget.after(60, self._poll)

    def _read(self):
        last = {}
        try:
            while True:
                kind, job, value = self.messages.get_nowait()
                if job is not self.job:
                    continue
                if kind in ("progress", "live"):
                    if not job.stopped():
                        last[kind] = value
                    continue
                self.job, handlers, last = None, self.handlers, {}
                if kind == "done":
                    handlers["done"](value, job.stopped())
                else:
                    handlers["failed"](value)
        except queue.Empty:
            pass
        for kind, value in last.items():
            if kind in self.handlers and self.busy:
                self.handlers[kind](value)

    def close(self):
        self.stop()
        try:
            self.widget.after_cancel(self._timer)
        except Exception:                                        # the window is already closed
            pass
