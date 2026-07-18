"""Generic background-work runner for Qt screens.

Runs any callable on a QThread and reports back via signals. Qt's signal/slot
mechanism is queued across threads automatically — a slot connected to `result` or
`error` always executes on the thread that owns the receiving object (normally the
main/GUI thread), so there is no manual "defer this to the main thread" bookkeeping
the way app.py's Tkinter version needed (see update-checklist.md Phase 3). That
whole class of bug structurally can't happen here.

Reused for both a single simulate_match call (Phase 4.4) and the slower GA/PSO
optimization runs (Phase 4.7) — same worker, different callable.
"""

from PySide6.QtCore import QThread, Signal


class CallableWorker(QThread):
    result = Signal(object)
    error = Signal(str)

    def __init__(self, func, *args, **kwargs):
        super().__init__()
        self._func = func
        self._args = args
        self._kwargs = kwargs

    def run(self):
        try:
            value = self._func(*self._args, **self._kwargs)
        except Exception as e:
            self.error.emit(str(e))
        else:
            self.result.emit(value)
