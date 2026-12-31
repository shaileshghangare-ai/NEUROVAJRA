"""Optional local AI window. Only Tk's main thread updates the interface."""
from queue import Queue, Empty
from threading import Thread
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText

from core import local_ai as ai
from dashboard.guide import advice
from dashboard.hindi_help import hindi_note


def describe(report, lang):
    hi = lang == "Hindi"
    entries = report["findings"]
    summary = f"{report['risk_level']}  |  {report['risk_score']}/100"
    if not entries:
        return summary + ("\nकोई नियम लागू नहीं हुआ। फिर भी जानकारी साझा करने से पहले जाँचें।"
                          if hi else "\nNo match. Review before sharing.")
    lines = [summary]
    for f in entries:
        rule = f["rule_id"]
        lines.append(f"\n{rule}   {f['category']}   +{f['score']}")
        if hi:
            number = int(rule[2:])
            if number in (22, 41, 42, 44, 48):
                lines.append("निजी कोड या ओटीपी का संकेत है। कोड साझा न करें।")
            elif number in (3, 4, 8, 9, 10, 11, 17, 18, 20, 21, 43, 45):
                lines.append("निजी जानकारी का संकेत है। इसे हटाकर फिर से जाँचें।")
            elif number == 59:
                lines.append("आसान क्रम वाले पासवर्ड का उदाहरण मिला। इसे इस्तेमाल न करें। हर खाते के लिए अलग पासवर्ड बनाएँ।")
            elif number >= 46:
                lines.append("संदेश संदिग्ध हो सकता है। बैंक के आधिकारिक चैनल से पुष्टि करें।")
            else:
                lines.append("संदिग्ध निर्देश या दावा मिला। कार्रवाई से पहले स्रोत जाँचें।")
        lines.append(advice(rule))
    return "\n".join(lines)


def open_chat(root):
    existing = getattr(root, "_chat_window", None)
    if existing is not None and existing.winfo_exists():
        existing.deiconify()
        existing.lift()
        return
    win = tk.Toplevel(root)
    root._chat_window = win
    win.title("NEUROVAJRA | Local AI")
    win.geometry("930x690")
    win.minsize(730, 550)
    bg, panel, light, blue = "#0b1120", "#172033", "#e2e8f0", "#38bdf8"
    main = tk.Frame(win, bg=bg, padx=18, pady=16)
    main.pack(fill="both", expand=True)

    def label(text, color=light, size=10):
        w = tk.Label(main, text=text, fg=color, bg=bg, font=("Segoe UI", size),
                     anchor="w", justify="left", wraplength=650)
        w.pack(fill="x", pady=3)
        return w

    label("Local AI   /   Ollama", blue, 18)
    label("Temporary chat • 127.0.0.1:11434 • Use fictional data only. Replies may be wrong.")
    bar = tk.Frame(main, bg=bg)
    bar.pack(fill="x", pady=6)

    def choose(values):
        box = ttk.Combobox(bar, values=values, width=18, state="readonly")
        box.current(0)
        box.pack(side="left", padx=(0, 10))
        return box

    model = choose(tuple(ai.MODELS))
    language = choose(("Hindi", "English"))
    prompt = ScrolledText(main, height=3, wrap="word", bg=panel, fg=light,
                          insertbackground=light, font=("Segoe UI", 11), relief="flat", padx=10, pady=8)
    prompt.pack(fill="x", pady=6)
    prompt.insert("1.0", "Explain two-factor authentication in simple words.")
    actions = tk.Frame(main, bg=bg)
    actions.pack(fill="x")
    tools = tk.Frame(main, bg=bg)
    tools.pack(fill="x", pady=(5, 0))
    status = label("Ready • Use fictional data only.", "#67e8cc")
    footer = tk.Label(main, bg=bg, fg=light, anchor="w",
                      text="Last 8 turns in memory • Clear chat removes them. Copies stay on the clipboard.")
    footer.pack(side="bottom", fill="x", pady=4)
    output = ScrolledText(main, wrap="word", bg=panel, fg=light, font=("Segoe UI", 11),
                          relief="flat", padx=10, pady=8, state="disabled", height=6)
    output.pack(fill="both", expand=True)
    output.tag_configure("head", foreground=blue, font=("Segoe UI", 10, "bold"))
    output.tag_configure("warn", foreground="#fbbf24")
    tasks, turns, buttons = Queue(), [], {}
    running = False
    view = "chat"
    memory = tk.Label(bar, text="", fg="#67e8cc", bg=bg)
    memory.pack(side="right")

    def monitor():
        try:
            free = ai.free_memory()
            message = "RAM unavailable" if free is None else f"{free:.2f} GiB free"
            if free is not None:
                try:
                    message += "  /  " + ai.profile(model.get(), free)
                except ai.LocalError:
                    message += "  /  Scan only"
        except ai.LocalError:
            message = "RAM check failed"
        memory.config(text=message)
        win.after(2500, monitor)

    def refresh(*_):
        last = turns[-1] if turns else None
        same = last and (model.get(), language.get()) == (last.model, last.language)
        footer.config(text=f"{len(turns)}/8 turns in memory  •  Follow-up requires context. Clear chat resets history. Clipboard copies remain.")
        allowed = {"Follow-up": last and last.context_ok and last.language == language.get(), "Continue Answer": same and last.clipped and last.context_ok,
                   "Retry Hindi": same and last.needs_hindi,
                   "Original": last and last.needs_hindi,
                   "Copy Response": last and not last.needs_hindi and view == "chat", "Show chat": bool(last)}
        for name, button in buttons.items():
            button.config(state="normal" if not running and allowed.get(name, True) else "disabled")
        prompt.config(state="disabled" if running else "normal")
        for box in (model, language):
            box.config(state="disabled" if running else "readonly")

    def show(note, body=None):
        nonlocal view
        view = "chat" if body is None else "info"
        status.config(text=note)
        output.config(state="normal")
        output.delete("1.0", "end")
        if body is not None:
            output.insert("end", body)
        else:
            for i, turn in enumerate(turns):
                output.insert("end", "You  •  " + turn.question + "\n", "head")
                context = "Recent context" if turn.used_context else "Single question"
                output.insert("end", f"{turn.model}  /  {turn.mode}  /  {turn.seconds:.2f} s  /  {context}\n", "head")
                if any(f["rule_id"] == "NV059" for f in turn.report["findings"]):
                    output.insert("end", "Warning • Do not use these predictable password examples.\n", "warn")
                if turn.needs_hindi:
                    output.insert("end", "मॉडल ने हिंदी में जवाब नहीं दिया। यह जवाब अगली बातचीत में शामिल नहीं होगा।\n", "warn")
                else:
                    output.insert("end", turn.answer + "\n")
                if turn.note:
                    output.insert("end", turn.note + "\n", "head")
                if turn.needs_hindi:
                    output.insert("end", "Retry Hindi से फिर कोशिश करें। अंतिम मूल जवाब देखने के लिए Original दबाएँ।\n", "warn")
                if turn.clipped and not turn.needs_hindi:
                    output.insert("end", "Incomplete reply. " + ("Use Continue Answer.\n" if turn.reusable else "\n"), "warn")
                if not turn.reusable:
                    output.insert("end", "Flagged by a scan. Excluded from context.\n", "warn")
                output.insert("end", "AI_OUTPUT  •  " + describe(turn.report, turn.language) + "\n\n")
                if turn.language == "Hindi":
                    prior = turns[i-1].question if i and turn.used_context else ""
                    hint = hindi_note(turn.question, prior)
                    if hint:
                        output.insert("end", "हिंदी गाइड  •  ऐप में पहले से लिखा गया नोट\n", "head")
                        output.insert("end", hint + "\n\n")
        output.config(state="disabled")
        output.see("end" if body is None else "1.0")
        refresh()

    def poll():
        nonlocal running
        try:
            action, result = tasks.get_nowait()
        except Empty:
            win.after(100, poll)
            return
        running = False
        if isinstance(result, ai.Turn):
            if action in ("ask", "follow"):
                turns.append(result)
                del turns[:-8]
                prompt.config(state="normal")
                prompt.delete("1.0", "end")
            else:
                turns[-1] = result
            quality = "Hindi unavailable • " if result.needs_hindi else ""
            show(f"{quality}{result.mode} • {result.seconds:.2f} s • {result.report['risk_level']} • {result.report['risk_score']}/100")
        else:
            show(*result)

    def run(action):
        nonlocal running
        if running:
            return
        text = prompt.get("1.0", "end-1c")
        name, lang, history = model.get(), language.get(), tuple(turns)
        running = True
        refresh()
        status.config(text="Working locally…")

        def worker():
            try:
                if action == "check":
                    names = ai.installed()
                    free = ai.free_memory()
                    try:
                        state = ai.profile(name, free) if name in names else "Model unavailable"
                    except ai.LocalError as exc:
                        state = str(exc)
                    result = ("Ollama connected", state + "\nTinyLlama Low RAM starts at 1.25 GiB on Windows."
                              + "\nStandard mode thresholds\n"
                              + "\n".join(f"{m}   |   {ai.MODELS[m]:g} GiB" for m in names))
                elif action == "scan":
                    result = ("Current text • no model called", "\n\n".join(
                        m + "\n" + describe(ai.scan(text, m), lang)
                        for m in ("AI_OUTPUT", "PROMPT", "BANKING")))
                else:
                    result = ai.chat(text, name, lang, history, action)
            except ai.LocalError as exc:
                result = ("Request stopped", str(exc))
            except Exception:
                result = ("Local check failed", "Check Ollama and the input format.")
            tasks.put((action, result))

        Thread(target=worker, daemon=True).start()
        win.after(100, poll)

    def clear_input():
        prompt.delete("1.0", "end")
        status.config(text="Input cleared • History kept")

    def clear():
        if turns and not messagebox.askyesno("Clear chat", "Remove all questions and replies? Use Clear input to keep history.", parent=win):
            return
        turns.clear()
        prompt.delete("1.0", "end")
        show("Chat cleared")

    def original():
        turn = turns[-1]
        show("Original • Language mismatch • Verify before use",
             describe(turn.report, turn.language) + "\n\nOriginal model output\n" + turn.answer)

    def copy():
        try:
            win.clipboard_clear()
            win.clipboard_append(turns[-1].answer)
            status.config(text="Latest reply copied")
        except tk.TclError:
            status.config(text="Clipboard unavailable")

    def button(row, title, command):
        b = tk.Button(row, text=title, command=command, padx=9, pady=5, relief="flat",
                      bg=blue if not buttons else panel, fg=bg if not buttons else light)
        b.pack(side="left", padx=(0, 7))
        buttons[title] = b

    button(actions, "Ask local AI", lambda: run("ask"))
    button(actions, "Follow-up", lambda: run("follow"))
    button(actions, "Continue Answer", lambda: run("continue"))
    button(actions, "Retry Hindi", lambda: run("retry"))
    button(actions, "Copy Response", copy)
    button(tools, "Clear input", clear_input)
    button(tools, "Clear chat", clear)
    button(tools, "Scan only", lambda: run("scan"))
    button(tools, "Check Ollama", lambda: run("check"))
    button(tools, "Show chat", lambda: show("Recent chat"))
    button(tools, "Original", original)
    for box in (model, language):
        box.bind("<<ComboboxSelected>>", refresh)
    refresh()
    monitor()
