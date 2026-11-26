"""Run slow work (API calls, models) off the UI thread and hand the result back safely."""
import queue
import threading
import tkinter


def run_async(widget, fn, on_done=None, on_error=None, poll_ms=100):
    q = queue.Queue()

    def worker():
        try:
            q.put(("ok", fn()))
        except Exception as e:            # noqa: BLE001 - surface any failure to the UI
            q.put(("err", e))

    threading.Thread(target=worker, daemon=True).start()

    def poll():
        try:
            kind, val = q.get_nowait()
        except queue.Empty:
            try:
                widget.after(poll_ms, poll)
            except tkinter.TclError:      # window closed
                pass
            return
        if kind == "ok" and on_done:
            on_done(val)
        elif kind == "err" and on_error:
            on_error(val)

    widget.after(poll_ms, poll)
