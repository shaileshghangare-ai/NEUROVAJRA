import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText

from core.multi_ai import compare_responses, SUPPORTED_MODELS


def open_comparison(parent):
    window = tk.Toplevel(parent)
    window.title("NEUROVAJRA | Multi-AI Security Comparison")
    window.geometry("1050x760")
    window.minsize(800, 650)

    bg = "#0b1120"
    panel = "#172033"
    white = "#e2e8f0"
    cyan = "#38bdf8"

    window.configure(bg=bg)

    colors = {
        "CRITICAL": "#f87171",
        "HIGH": "#fb923c",
        "MEDIUM": "#facc15",
        "LOW": "#38bdf8",
        "NO INDICATORS": "#4ade80"
    }

    main = tk.Frame(window, bg=bg, padx=18, pady=12)
    main.pack(fill="both", expand=True)

    tk.Label(
        main,
        text="MULTI-AI SECURITY COMPARISON",
        font=("Segoe UI", 20, "bold"),
        fg=cyan, bg=bg
    ).pack(anchor="w")

    tk.Label(
        main,
        text="Enter responses in at least two model tabs.",
        fg=white, bg=bg
    ).pack(anchor="w", pady=5)

    notebook = ttk.Notebook(main)
    notebook.pack(fill="x", pady=5)

    inputs = {}

    for model in SUPPORTED_MODELS:
        frame = tk.Frame(notebook, bg=panel)
        notebook.add(frame, text=model)

        box = ScrolledText(
            frame,
            height=5,
            wrap="word",
            bg=panel,
            fg=white,
            insertbackground=white,
            font=("Segoe UI", 11),
            relief="flat",
            padx=8,
            pady=8
        )

        box.pack(fill="both", expand=True)
        inputs[model] = box

    controls = tk.Frame(main, bg=bg)
    controls.pack(fill="x", pady=5)

    summary = tk.Label(
        main,
        text="Ready for comparison",
        font=("Segoe UI", 13, "bold"),
        fg=cyan, bg=bg
    )
    summary.pack(anchor="w", pady=5)

    chart = tk.Canvas(
        main,
        height=195,
        bg=panel,
        highlightthickness=0
    )
    chart.pack(fill="x", pady=5)

    table = ttk.Treeview(
        main,
        columns=("model", "score", "risk", "count", "owasp"),
        show="headings",
        height=5
    )

    for key, title, width in (
        ("model", "AI Model", 120),
        ("score", "Risk Score", 90),
        ("risk", "Risk Level", 140),
        ("count", "Findings", 80),
        ("owasp", "OWASP Classification", 200)
    ):
        table.heading(key, text=title)
        table.column(key, width=width)

    table.pack(fill="both", expand=True, pady=5)

    for risk, color in colors.items():
        table.tag_configure(risk, foreground=color)

    current = {"result": None}
    action_buttons = []

    def enable_actions(enabled):
        for widget in action_buttons:
            widget.config(
                state="normal" if enabled else "disabled"
            )

    def reset_results():
        current["result"] = None
        enable_actions(False)
        chart.delete("all")

        for item in table.get_children():
            table.delete(item)

    def draw_chart(event=None):
        result = current["result"]
        chart.delete("all")

        if result is None:
            return

        width = max(chart.winfo_width() - 220, 100)

        for index, item in enumerate(result["results"]):
            y = 17 + index * 26
            score = item["risk_score"]
            color = colors[item["risk_level"]]

            chart.create_text(
                12, y,
                text=item["model"],
                fill=white,
                anchor="w",
                font=("Segoe UI", 10)
            )

            chart.create_rectangle(
                115, y-7, 115+width, y+7,
                fill="#26354d", outline=""
            )

            if score:
                chart.create_rectangle(
                    115, y-7,
                    115 + width * score / 100, y+7,
                    fill=color, outline=""
                )

            chart.create_text(
                130 + width, y,
                text=f"{score}/100",
                fill=color, anchor="w",
                font=("Segoe UI", 10, "bold")
            )

    def compare():
        reset_results()
        responses = {}

        for model, widget in inputs.items():
            text = widget.get("1.0", "end-1c")
            if text.strip():
                responses[model] = text

        try:
            result = compare_responses(responses)
        except (ValueError, TypeError):
            summary.config(
                text="Enter 2-7 valid responses, max 16000 characters each.",
                fg="#fb923c"
            )
            return

        current["result"] = result
        enable_actions(True)

        summary.config(
            text=(
                f"Responses: {result['models_compared']}    |    "
                f"Average Risk: {result['average_risk_score']}/100"
            ),
            fg=cyan
        )

        for item in result["results"]:
            table.insert(
                "", "end",
                values=(
                    item["model"],
                    item["risk_score"],
                    item["risk_level"],
                    item["findings_count"],
                    ", ".join(item["owasp_ids"]) or "--"
                ),
                tags=(item["risk_level"],)
            )

        draw_chart()

    def clear_all():
        for widget in inputs.values():
            widget.delete("1.0", "end")
            widget.edit_modified(False)

        reset_results()

        summary.config(
            text="Ready for comparison",
            fg=cyan
        )

    def input_changed(event):
        widget = event.widget

        if widget.edit_modified():
            widget.edit_modified(False)

            if current["result"] is not None:
                reset_results()
                summary.config(
                    text="Input changed. Compare again.",
                    fg=cyan
                )

    for widget in inputs.values():
        widget.edit_modified(False)
        widget.bind("<<Modified>>", input_changed)

    chart.bind("<Configure>", draw_chart)

    def save_result(kind):
        if current["result"] is None:
            return

        responses = {}

        for model, widget in inputs.items():
            text = widget.get("1.0", "end-1c")
            if text.strip():
                responses[model] = text

        try:
            fresh = compare_responses(responses)

            if fresh != current["result"]:
                reset_results()
                summary.config(
                    text="Responses changed. Compare again."
                )
                return

            if kind == "export":
                from reports.comparison_report import export_comparison
                paths = export_comparison(responses)
                detail = "\n".join(paths.values())

            elif kind == "audit":
                from core.comparison_audit import audit_comparison
                event = audit_comparison(responses)
                detail = "Audit Event: " + event["event_id"]

            else:
                return

            messagebox.showinfo(
                "NEUROVAJRA", detail, parent=window
            )

        except (ValueError, TypeError):
            reset_results()
            summary.config(
                text="Invalid input. Compare again."
            )

        except Exception:
            messagebox.showerror(
                "NEUROVAJRA",
                "Unable to save. Check storage and dependencies.",
                parent=window
            )

    for label, action in (
        ("EXPORT REPORTS", "export"),
        ("SAVE AUDIT", "audit")
    ):
        widget = tk.Button(
            controls,
            text=label,
            command=lambda key=action: save_result(key),
            bg=panel,
            fg=white,
            relief="flat",
            padx=10,
            pady=7,
            state="disabled"
        )

        widget.pack(side="right", padx=4)
        action_buttons.append(widget)

    tk.Button(
        controls,
        text="COMPARE RESPONSES",
        command=compare,
        bg=cyan, fg=bg,
        relief="flat", padx=15, pady=7
    ).pack(side="left")

    tk.Button(
        controls,
        text="CLEAR ALL",
        command=clear_all,
        bg=panel, fg=white,
        relief="flat", padx=15, pady=7
    ).pack(side="left", padx=8)

    tk.Button(
        controls,
        text="CLOSE",
        command=window.destroy,
        bg=panel, fg=white,
        relief="flat", padx=15, pady=7
    ).pack(side="left")

    tk.Label(
        main,
        text="Offline | Submitted responses only | No automatic storage",
        bg=bg, fg="#94a3b8"
    ).pack(anchor="w", pady=4)
