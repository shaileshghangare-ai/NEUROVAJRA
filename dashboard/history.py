import tkinter as tk
from tkinter import ttk, messagebox

from core.audit_history import load_history, risk_distribution


def open_history(parent):
    try:
        records = load_history()
        distribution = risk_distribution(records)
    except OSError:
        messagebox.showerror("NEUROVAJRA", "Unable to read audit log")
        return

    window = tk.Toplevel(parent)
    window.title("NEUROVAJRA | Audit History")
    window.geometry("850x600")
    window.configure(bg="#0b1120")

    bg = "#0b1120"
    white = "#e2e8f0"

    colors = {
        "CRITICAL": "#f87171",
        "HIGH": "#fb923c",
        "MEDIUM": "#facc15",
        "LOW": "#38bdf8",
        "NO INDICATORS": "#4ade80"
    }

    tk.Label(
        window, text="SECURITY AUDIT HISTORY",
        font=("Segoe UI", 20, "bold"),
        fg="#38bdf8", bg=bg
    ).pack(pady=12)

    tk.Label(
        window,
        text=f"Recent saved events: {len(records)}",
        fg=white, bg=bg
    ).pack()

    chart = tk.Canvas(
        window, width=780, height=185,
        bg=bg, highlightthickness=0
    )
    chart.pack(pady=8)

    maximum = max(1, *distribution.values())

    for index, (risk, count) in enumerate(distribution.items()):
        y = 20 + index * 32
        width = 480 * count / maximum

        chart.create_text(
            12, y, text=risk,
            fill=white, anchor="w"
        )

        if count:
            chart.create_rectangle(
                155, y-10, 155+width, y+10,
                fill=colors[risk], outline=""
            )

        chart.create_text(
            650, y, text=str(count),
            fill=white
        )

    table = ttk.Treeview(
        window,
        columns=("time", "mode", "risk", "score", "findings"),
        show="headings"
    )

    for column, title, width in (
        ("time", "Timestamp", 260),
        ("mode", "Mode", 110),
        ("risk", "Risk Level", 150),
        ("score", "Score", 80),
        ("findings", "Findings", 80)
    ):
        table.heading(column, text=title)
        table.column(column, width=width)

    for row in records:
        table.insert("", "end", values=(
            row["timestamp"],
            row["analysis_mode"],
            row["risk_level"],
            row["risk_score"],
            row["findings_count"]
        ))

    table.pack(fill="both", expand=True, padx=20, pady=10)

    tk.Button(
        window, text="CLOSE", command=window.destroy,
        bg="#172033", fg=white, padx=20, pady=6
    ).pack(pady=5)
