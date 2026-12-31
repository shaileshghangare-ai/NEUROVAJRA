"""Interactive desktop required. Exercise the actual Tk controls on fictional data."""
import tkinter as tk
from tkinter import ttk
from unittest.mock import patch

from dashboard.app import launch
from dashboard.guide import SAMPLES


def descendants(parent):
    for child in parent.winfo_children():
        yield child
        yield from descendants(child)


def exercise(root):
    errors = []
    root.report_callback_exception = lambda kind, value, trace: errors.append(value)
    root.update()
    widgets = list(descendants(root))
    mode = next(w for w in widgets if isinstance(w, ttk.Combobox))
    editor = next(w for w in widgets if isinstance(w, tk.Text))
    table = next(w for w in widgets if isinstance(w, ttk.Treeview))
    buttons = {w.cget("text"): w for w in widgets if isinstance(w, tk.Button)}

    def verify(condition, label):
        if errors:
            raise errors[0]
        if not condition:
            raise RuntimeError(f"{mode.get()} - {label}")

    for name, (_, sample) in SAMPLES.items():
        buttons["Clear"].invoke()
        mode.set(name)
        mode.event_generate("<<ComboboxSelected>>")
        root.update()
        buttons["Load sample"].invoke()
        root.update()
        verify(editor.get("1.0", "end-1c") == sample, "sample")
        buttons["Analyze"].invoke()
        root.update()
        verify(table.selection(), "finding selection")
        verify(str(buttons["Export PDF"]["state"]) == "normal", "export state")
        with patch("dashboard.app.messagebox.askyesno", return_value=False):
            buttons["Load sample"].invoke()
        verify(editor.get("1.0", "end-1c") == sample, "cancel replacement")
        editor.insert("end", " ")
        root.update()
        verify(not table.get_children(), "stale results")
        for key in ("Export PDF", "Export JSON + CSV", "Save audit log"):
            verify(str(buttons[key]["state"]) == "disabled", key)
        print("PASS", name)
    buttons["Local AI"].invoke()
    root.update()
    verify(root._chat_window.winfo_exists(), "local AI")
    chat = root._chat_window
    controls = {w.cget("text"): w for w in descendants(chat) if isinstance(w, tk.Button)}
    for title in ("Continue Answer", "Retry Hindi", "Copy Response", "Show chat"):
        verify(str(controls[title]["state"]) == "disabled", title)
    from time import monotonic, sleep
    replies = [{"done": True, "done_reason": why, "message": {"role": "assistant", "content": content}}
               for why, content in [("stop", "An English reply."), ("length", "हिंदी में"), ("stop", "जवाब।")]]
    with patch("core.local_ai.installed", return_value=["tinyllama:latest"]), \
         patch("core.local_ai.free_memory", return_value=1.69), \
         patch("core.local_ai.request", side_effect=replies) as mock:
        for title in ("Ask local AI", "Retry Hindi", "Continue Answer"):
            verify(str(controls[title]["state"]) == "normal", title)
            controls[title].invoke()
            deadline = monotonic() + 5
            while str(controls["Ask local AI"]["state"]) == "disabled" and monotonic() < deadline:
                root.update()
                sleep(.01)
            if title == "Ask local AI":
                for name in ("Copy Response", "Follow-up", "Continue Answer"):
                    verify(str(controls[name]["state"]) == "disabled", name)
                verify(str(controls["Original"]["state"]) == "normal", "original available")
                controls["Original"].invoke()
                controls["Show chat"].invoke()
            else:
                verify(str(controls["Copy Response"]["state"]) == "normal", "chat response")
        verify(mock.call_count == 3, "mock requests")
        verify(str(controls["Retry Hindi"]["state"]) == "disabled", "Hindi result")
        controls["Clear input"].invoke()
        verify(str(controls["Follow-up"]["state"]) == "normal", "retained history")
        with patch("dashboard.local_chat.messagebox.askyesno", return_value=False):
            controls["Clear chat"].invoke()
        verify(str(controls["Follow-up"]["state"]) == "normal", "cancel clear")
        with patch("dashboard.local_chat.messagebox.askyesno", return_value=True):
            controls["Clear chat"].invoke()
        verify(str(controls["Show chat"]["state"]) == "disabled", "chat cleared")
    chat.destroy()
    print("PASS LOCAL AI WINDOW (no model loaded)")
    root.destroy()


if __name__ == "__main__":
    with patch.object(tk.Tk, "mainloop", exercise):
        launch()
    print("PASS - dashboard controls")
