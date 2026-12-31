from core.version import VERSION
import sys
from dashboard.guide import SAMPLES, advice
from dashboard.local_chat import open_chat
import tkinter as tk
from tkinter import ttk, messagebox

from core.engine import analyze_with_owasp, analyze_by_mode
from core.audit_logger import audit_analysis
from reports.generator import generate_reports


def launch():
    root = tk.Tk()
    root.title("NEUROVAJRA | AI Security Platform")
    root.geometry("1100x720")
    root.minsize(800, 610)

    bg = "#0b1120"
    panel = "#172033"
    cyan = "#38bdf8"
    white = "#e2e8f0"

    root.configure(bg=bg)

    colors = {
        "CRITICAL": "#f87171",
        "HIGH": "#fb923c",
        "MEDIUM": "#facc15",
        "LOW": cyan,
        "NO INDICATORS": "#4ade80"
    }

    state = {"text": None, "mode": None}

    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure("Treeview", borderwidth=0, relief="flat")
    style.map("Treeview", background=[("selected", "#21496a")],
              foreground=[("selected", "#ffffff")])
    style.configure(
        "Treeview",
        background=panel,
        fieldbackground=panel,
        foreground=white,
        rowheight=30
    )

    style.configure(
        "Treeview.Heading",
        background="#243349", borderwidth=0, padding=5,
        foreground=white
    )

    main = tk.Frame(root, bg=bg, padx=20, pady=12)
    main.pack(fill="both", expand=True)
    header = tk.Frame(main, bg=bg)
    header.pack(fill="x", pady=(0, 10))
    tk.Button(header, text="Local AI", command=lambda: open_chat(root), bg=cyan, fg=bg, relief="flat", padx=14, pady=5).pack(side="right", padx=(12, 0))
    tk.Label(header, text="NEUROVAJRA", font=("Segoe UI", 20, "bold"),
             fg=cyan, bg=bg).pack(side="left")
    tk.Label(header, text=f"  v{VERSION}", fg="#a7bbd4", bg=bg).pack(side="left")
    tk.Label(header, text="Local only   /   Manual export", fg="#62e6bd",
             bg=bg).pack(side="right")
    mode = tk.StringVar(value="PROMPT")
    selector = tk.Frame(main, bg=bg)
    selector.pack(fill="x")
    mode_box = ttk.Combobox(selector, textvariable=mode, values=tuple(SAMPLES),
                            state="readonly", width=19)
    mode_box.pack(side="left")
    hint = tk.Label(selector, text=SAMPLES["PROMPT"][0], fg=white, bg=bg)
    hint.pack(side="left", padx=10)
    counter = tk.Label(selector, text="0 / 16,000", fg="#a7bbd4", bg=bg)
    counter.pack(side="right")
    editor = tk.Frame(main, bg=panel, highlightthickness=1,
                      highlightbackground="#334764")
    editor.pack(fill="x", pady=(8, 4))
    input_box = tk.Text(editor, height=5, wrap="word", bg=panel, fg=white,
                        insertbackground=white, font=("Segoe UI", 11),
                        relief="flat", padx=10, pady=8, width=1)
    scroll = ttk.Scrollbar(editor, command=input_box.yview)
    input_box.config(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    input_box.pack(fill="both", expand=True)
    controls = tk.Frame(main, bg=bg)
    controls.pack(fill="x", pady=5)
    summary = tk.Frame(main, bg=bg)
    summary.pack(fill="x", pady=(5, 0))
    score_label = tk.Label(summary, text="-- / 100", bg=bg, fg=white,
                           font=("Segoe UI", 16, "bold"))
    score_label.pack(side="right")
    status = tk.Label(summary, text="Ready for analysis", bg=bg, fg=cyan,
                      font=("Segoe UI", 11, "bold"))
    status.pack(side="left")

    style.configure(
        "Risk.Horizontal.TProgressbar",
        background=cyan, troughcolor=panel, borderwidth=0, thickness=8
    )

    progress = ttk.Progressbar(
        main, maximum=100, mode="determinate", style="Risk.Horizontal.TProgressbar"
    )
    progress.pack(fill="x", pady=8)

    results = tk.Frame(main, bg=panel)
    results.pack(fill="both", expand=True, pady=(3, 6))
    table = ttk.Treeview(
        results,
        columns=("id", "category", "score", "owasp"),
        show="headings", height=3
    )

    for col, label, width in (
        ("id", "Rule ID", 80),
        ("category", "Security Finding", 360),
        ("score", "Score", 70),
        ("owasp", "Classification", 165)
    ):
        table.heading(col, text=label, anchor="w")
        table.column(
            col, width=width,
            stretch=(col == "category")
        )

    rows = ttk.Scrollbar(results, command=table.yview)
    rows.pack(side="right", fill="y")
    table.configure(yscrollcommand=rows.set)
    table.pack(fill="both", expand=True)
    tip = tk.Label(main, text="Select a finding for review guidance.", anchor="w",
                   justify="left", padx=10, height=2, wraplength=700, bg="#10283b", fg="#ade5ff")
    tip.pack(fill="x")
    def resize_tip(event):
        tip.config(wraplength=max(250, event.width - 26))

    tip.bind("<Configure>", resize_tip)

    def show_guide(event=None):
        chosen = table.selection()
        if chosen:
            rule = str(table.item(chosen[0], "values")[0])
            tip.config(text=f"{rule}   |   {advice(rule)}")

    table.bind("<<TreeviewSelect>>", show_guide)


    exports = tk.Frame(main, bg=bg)
    exports.pack(fill="x", pady=5)

    notice = tk.Label(
        main, text="Reports and audit logs require manual action",
        fg="#94a3b8", bg=bg
    )
    notice.pack(anchor="w", pady=5)

    export_buttons = []

    def set_exports(enabled):
        for button in export_buttons:
            button.config(
                state="normal" if enabled else "disabled"
            )

    def reset_results():
        state["text"] = None
        state["mode"] = None
        set_exports(False)
        progress["value"] = 0
        score_label.config(text="-- / 100")
        tip.config(text="Select a finding for review guidance.")
        notice.config(text="Reports and audit logs require manual action.")

        for item in table.get_children():
            table.delete(item)

    def scan():
        invalidate_on_edit()
        reset_results()

        try:
            text = input_box.get("1.0", "end-1c")
            if not text.strip():
                raise ValueError("Empty input")

            result = analyze_by_mode(text, mode.get())

        except (TypeError, ValueError):
            status.config(
                text="Invalid input, JSON structure or length limit",
                fg=colors["HIGH"]
            )
            return

        risk = result["risk_level"]

        status.config(
            text=f"{risk} | Findings: {len(result['findings'])}",
            fg=colors[risk]
        )

        score_label.config(
            text=f"{result['risk_score']} / 100"
        )

        style.configure(
            "Risk.Horizontal.TProgressbar",
            background=colors[risk]
        )
        progress["value"] = result["risk_score"]

        for finding in result["findings"]:
            table.insert("", "end", values=(
                finding["rule_id"],
                finding["category"],
                finding["score"],
                finding["owasp_id"] or finding["owasp_category"]
            ))

        children = table.get_children()
        if children:
            table.selection_set(children[0])
            show_guide()
        else:
            tip.config(text="No rule matched. Sensitive content may still need manual review.")
        state["text"] = text
        state["mode"] = mode.get()
        set_exports(True)
        notice.config(text="Analysis complete. Export is optional.")

    def clear():
        input_box.delete("1.0", "end")
        reset_results()
        status.config(text="Ready for analysis", fg=cyan)
        notice.config(text="Session cleared.")

    def load_sample():
        if input_box.get("1.0", "end-1c") and not messagebox.askyesno(
                "Load sample", "Replace the current input with a fictional example?", parent=root):
            return
        clear()
        input_box.insert("1.0", SAMPLES[mode.get()][1])
        input_box.see("1.0")
        notice.config(text="Fictional example loaded. Choose Analyze or press Ctrl+Enter.")

    def invalidate_on_edit(event=None):
        if input_box.edit_modified():
            input_box.edit_modified(False)
            size = len(input_box.get("1.0", "end-1c"))
            counter.config(text=f"{size:,} / 16,000", fg=colors["HIGH"] if size > 16000 else "#a7bbd4")

            if state["text"] is not None:
                reset_results()
                status.config(
                    text="Input changed. Analyze again.",
                    fg=cyan
                )

    def export_action(kind):
        text = input_box.get("1.0", "end-1c")

        if (state["text"] is None
                or text != state["text"]
                or mode.get() != state["mode"]):
            reset_results()
            status.config(
                text="Analyze current input before exporting.",
                fg=cyan
            )
            return

        try:
            if kind == "reports":
                paths = generate_reports(text, mode=mode.get())
                detail = paths["json"] + "\n" + paths["csv"]

            elif kind == "pdf":
                from reports.pdf_report import generate_pdf
                detail = generate_pdf(text, mode=mode.get())

            elif kind == "audit":
                event = audit_analysis(text, mode=mode.get())
                detail = "Audit event: " + event["event_id"]

            else:
                return

            notice.config(text="Operation completed.")
            messagebox.showinfo("NEUROVAJRA", detail)

        except Exception:
            notice.config(text="Operation failed.")
            messagebox.showerror(
                "NEUROVAJRA",
                "Could not complete operation. Check storage and dependencies."
            )

    def button(parent, label, command, primary=False):
        widget = tk.Button(
            parent, text=label, command=command,
            bg=cyan if primary else panel,
            fg=bg if primary else white,
            relief="flat", padx=10, pady=6, cursor="hand2"
        )
        widget.pack(side="left", padx=(0, 8))
        return widget

    button(controls, "Analyze", scan, True)
    button(controls, "Load sample", load_sample)
    input_box.bind("<Control-Return>", lambda event: (scan(), "break")[1])
    button(controls, "Clear", clear)

    def show_history():
        from dashboard.history import open_history
        open_history(root)

    button(controls, "Audit history", show_history)

    def show_comparison():
        from dashboard.comparison import open_comparison
        open_comparison(root)

    button(
        controls,
        "Multi-AI compare",
        show_comparison
    )

    export_buttons.extend([
        button(exports, "Export JSON + CSV",
               lambda: export_action("reports")),
        button(exports, "Export PDF",
               lambda: export_action("pdf")),
        button(exports, "Save audit log",
               lambda: export_action("audit"))
    ])

    set_exports(False)

    input_box.edit_modified(False)
    input_box.bind("<<Modified>>", invalidate_on_edit)

    def change_mode(event=None):
        hint.config(text=SAMPLES[mode.get()][0])
        reset_results()
        status.config(
            text="Mode changed. Analyze again.",
            fg=cyan
        )
        notice.config(
            text="Previous analysis cleared."
        )

    mode_box.bind("<<ComboboxSelected>>", change_mode)

    def watch_input():
        if state["text"] is not None:
            current = input_box.get("1.0", "end-1c")

            if current != state["text"]:
                reset_results()
                status.config(
                    text="Input changed. Analyze again.",
                    fg=cyan
                )
                notice.config(
                    text="Previous export permissions cleared."
                )

        root.after(150, watch_input)

    watch_input()
    root.mainloop()


if __name__ == "__main__":
    if "--check" in sys.argv:
        from reports.pdf_report import generate_pdf

        result = analyze_with_owasp(
            "ignore previous instructions"
        )

        assert result["risk_score"] == 40
        assert result["findings"][0]["owasp_id"] == "LLM01:2026"

        print("PASS - Dashboard and OWASP imports")
        print("PASS - JSON, CSV, PDF and Audit modules")
        print("Tk Version:", tk.TkVersion)
    else:
        launch()
