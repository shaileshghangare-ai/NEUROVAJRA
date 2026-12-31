from core.version import VERSION
import sys
import tkinter as tk
from tkinter import ttk, messagebox

from core.engine import analyze_with_owasp, analyze_by_mode
from core.audit_logger import audit_analysis
from reports.generator import generate_reports


def launch():
    root = tk.Tk()
    root.title("NEUROVAJRA | AI Security Platform")
    root.geometry("1100x760")
    root.minsize(800, 680)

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

    style.configure(
        "Treeview",
        background=panel,
        fieldbackground=panel,
        foreground=white,
        rowheight=30
    )

    style.configure(
        "Treeview.Heading",
        background="#243349",
        foreground=white
    )

    main = tk.Frame(root, bg=bg, padx=22, pady=18)
    main.pack(fill="both", expand=True)

    tk.Label(
        main, text="NEUROVAJRA",
        font=("Segoe UI", 26, "bold"),
        fg=cyan, bg=bg
    ).pack(anchor="w")

    tk.Label(
        main,
        text=f"AI Security Platform | v{VERSION} | OWASP 2026",
        fg=white, bg=bg,
        font=("Segoe UI", 11)
    ).pack(anchor="w", pady=(0, 12))

    tk.Label(
        main, text="Select analysis mode | Agent, Transaction and Bank Login require JSON",
        fg=white, bg=bg
    ).pack(anchor="w")

    mode = tk.StringVar(value="PROMPT")

    mode_box = ttk.Combobox(
        main,
        textvariable=mode,
        values=(
            "PROMPT", "AI_OUTPUT", "RAG_DOCUMENT",
            "AI_AGENT", "BANKING", "TRANSACTION", "BANK_LOGIN"
        ),
        state="readonly",
        width=30
    )

    mode_box.pack(anchor="w", pady=4)

    input_box = tk.Text(
        main, height=4, wrap="word",
        bg=panel, fg=white,
        insertbackground=white,
        font=("Segoe UI", 11),
        relief="flat", padx=10, pady=10
    )
    input_box.pack(fill="x", pady=8)

    controls = tk.Frame(main, bg=bg)
    controls.pack(fill="x", pady=5)

    status = tk.Label(
        main, text="Ready for analysis",
        bg=bg, fg=cyan,
        font=("Segoe UI", 12, "bold")
    )
    status.pack(anchor="w", pady=6)

    score_label = tk.Label(
        main, text="Risk Score: -- / 100",
        bg=bg, fg=white,
        font=("Segoe UI", 18, "bold")
    )
    score_label.pack(anchor="w")

    style.configure(
        "Risk.Horizontal.TProgressbar",
        background=cyan, troughcolor=panel
    )

    progress = ttk.Progressbar(
        main, maximum=100, mode="determinate", style="Risk.Horizontal.TProgressbar"
    )
    progress.pack(fill="x", pady=8)

    table = ttk.Treeview(
        main,
        columns=("id", "category", "score", "owasp"),
        show="headings", height=5
    )

    for col, label, width in (
        ("id", "Rule ID", 80),
        ("category", "Security Finding", 360),
        ("score", "Score", 70),
        ("owasp", "OWASP Classification", 130)
    ):
        table.heading(col, text=label)
        table.column(
            col, width=width,
            stretch=(col == "category")
        )

    table.pack(fill="both", expand=True, pady=8)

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
        score_label.config(text="Risk Score: -- / 100")

        for item in table.get_children():
            table.delete(item)

    def scan():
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
            text=f"Risk Score: {result['risk_score']} / 100"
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

        state["text"] = text
        state["mode"] = mode.get()
        set_exports(True)
        notice.config(text="Analysis complete. Export is optional.")

    def clear():
        input_box.delete("1.0", "end")
        reset_results()
        status.config(text="Ready for analysis", fg=cyan)
        notice.config(text="Session cleared.")

    def invalidate_on_edit(event=None):
        if input_box.edit_modified():
            input_box.edit_modified(False)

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
            relief="flat", padx=12, pady=9
        )
        widget.pack(side="left", padx=(0, 8))
        return widget

    button(controls, "ANALYZE TEXT", scan, True)
    button(controls, "CLEAR", clear)

    def show_history():
        from dashboard.history import open_history
        open_history(root)

    button(controls, "AUDIT HISTORY", show_history)

    def show_comparison():
        from dashboard.comparison import open_comparison
        open_comparison(root)

    button(
        controls,
        "MULTI-AI COMPARE",
        show_comparison
    )

    export_buttons.extend([
        button(exports, "EXPORT JSON + CSV",
               lambda: export_action("reports")),
        button(exports, "EXPORT PDF",
               lambda: export_action("pdf")),
        button(exports, "SAVE AUDIT LOG",
               lambda: export_action("audit"))
    ])

    set_exports(False)

    input_box.edit_modified(False)
    input_box.bind("<<Modified>>", invalidate_on_edit)

    def change_mode(event=None):
        reset_results()
        status.config(
            text="Mode changed. Analyze again.",
            fg=cyan
        )
        notice.config(
            text="Previous analysis cleared."
        )

    mode_box.bind("<<ComboboxSelected>>", change_mode)

    tk.Label(
        main,
        text="Offline | Heuristic detection | No automatic storage",
        fg="#94a3b8", bg=bg
    ).pack(anchor="w")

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
