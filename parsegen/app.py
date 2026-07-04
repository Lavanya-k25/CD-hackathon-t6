from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Dict, List, Optional, Tuple

from .exporters import export_parse_table_xlsx, export_parse_tree_svg
from .grammar import (
    EPSILON,
    EOF_SYMBOL,
    AnalysisResult,
    GrammarError,
    ParseTreeNode,
    analyze,
    grammar_to_text,
    production_to_text,
)


SAMPLES = [
    (
        "Expression grammar with left recursion",
        """E -> E + T | T
T -> T * F | F
F -> ( E ) | id""",
        "id + id * id",
    ),
    (
        "Epsilon production grammar",
        """S -> A b
A -> a A | epsilon""",
        "a a b",
    ),
    (
        "Left factoring example",
        """S -> a b | a c | d""",
        "a b",
    ),
    (
        "LL(1) conflict example",
        """S -> A | B
A -> a
B -> a""",
        "a",
    ),
    (
        "Balanced parentheses grammar",
        """S -> ( S ) S | epsilon""",
        "( ( ) )",
    ),
]


class ParseGenApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("ParseGen - Interactive LL(1) Parse Tree Generator")
        self.geometry("1180x760")
        self.minsize(980, 640)

        self.result: Optional[AnalysisResult] = None
        self.animation_index = 0
        self.animation_job: Optional[str] = None
        self.tree_positions: Dict[int, Tuple[int, int]] = {}
        self.summary_status = tk.StringVar(value="Not analyzed")
        self.summary_conflicts = tk.StringVar(value="0")
        self.summary_steps = tk.StringVar(value="0")
        self.sample_index = 0

        self.configure(bg="#eef2f6")
        self.create_widgets()
        self.show_initial_state()

    def create_widgets(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("App.TFrame", background="#eef2f6")
        style.configure("Header.TFrame", background="#24313d")
        style.configure("Panel.TFrame", background="#ffffff", relief="flat")
        style.configure("Card.TFrame", background="#ffffff", relief="flat")
        style.configure("Toolbar.TFrame", background="#eef2f6")
        style.configure("HeaderTitle.TLabel", background="#24313d", foreground="#ffffff", font=("Segoe UI", 20, "bold"))
        style.configure("HeaderSub.TLabel", background="#24313d", foreground="#c9d5df", font=("Segoe UI", 10))
        style.configure("TLabel", background="#eef2f6", foreground="#25313b", font=("Segoe UI", 10))
        style.configure("Panel.TLabel", background="#ffffff", foreground="#25313b", font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background="#ffffff", foreground="#637282", font=("Segoe UI", 9))
        style.configure("Status.TLabel", background="#f3f6f8", foreground="#4b5b68", font=("Segoe UI", 9))
        style.configure("Title.TLabel", background="#ffffff", foreground="#17212b", font=("Segoe UI", 13, "bold"))
        style.configure("Metric.TLabel", background="#ffffff", foreground="#17212b", font=("Segoe UI", 16, "bold"))
        style.configure("MetricName.TLabel", background="#ffffff", foreground="#637282", font=("Segoe UI", 9, "bold"))
        style.configure("TButton", font=("Segoe UI", 10), padding=(12, 8), borderwidth=0)
        style.configure("Accent.TButton", background="#0f766e", foreground="#ffffff")
        style.map("Accent.TButton", background=[("active", "#115e59"), ("pressed", "#134e4a")])
        style.configure("Soft.TButton", background="#e8eef3", foreground="#26323d")
        style.map("Soft.TButton", background=[("active", "#d7e0e8"), ("pressed", "#c8d4de")])
        style.configure("Warn.TButton", background="#b45309", foreground="#ffffff")
        style.map("Warn.TButton", background=[("active", "#92400e"), ("pressed", "#78350f")])
        style.configure("TNotebook", background="#eef2f6", borderwidth=0)
        style.configure("TNotebook.Tab", font=("Segoe UI", 10, "bold"), padding=(16, 9), background="#dce4eb")
        style.map("TNotebook.Tab", background=[("selected", "#ffffff")], foreground=[("selected", "#0f766e")])
        style.configure("Treeview", rowheight=30, font=("Consolas", 10), background="#ffffff", fieldbackground="#ffffff")
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), background="#edf3f7", foreground="#26323d")

        root = ttk.Frame(self, style="App.TFrame")
        root.pack(fill="both", expand=True)
        root.columnconfigure(0, weight=0, minsize=380)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(1, weight=1)

        header = ttk.Frame(root, style="Header.TFrame", padding=(18, 14))
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="ParseGen", style="HeaderTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            header,
            text="Interactive LL(1) grammar explorer for left recursion, left factoring, FIRST/FOLLOW, parse tables, and parse trees",
            style="HeaderSub.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        left_outer = tk.Frame(root, bg="#d7e0e8", highlightthickness=0)
        left_outer.grid(row=1, column=0, sticky="nsew", padx=(14, 8), pady=14)
        left_outer.rowconfigure(0, weight=1)
        left_outer.columnconfigure(0, weight=1)

        left = ttk.Frame(left_outer, style="Panel.TFrame", padding=14)
        left.grid(row=0, column=0, sticky="nsew", padx=1, pady=1)
        left.rowconfigure(2, weight=1)
        left.columnconfigure(0, weight=1)

        ttk.Label(left, text="Input", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(left, text="Grammar", style="Muted.TLabel").grid(row=1, column=0, sticky="w", pady=(14, 5))

        editor_shell = tk.Frame(left, bg="#cbd6df")
        editor_shell.grid(row=2, column=0, sticky="nsew")
        editor_shell.rowconfigure(0, weight=1)
        editor_shell.columnconfigure(0, weight=1)
        self.grammar_text = tk.Text(
            editor_shell,
            height=18,
            width=42,
            font=("Cascadia Mono", 11),
            undo=True,
            wrap="none",
            bg="#fbfdff",
            fg="#111827",
            insertbackground="#0f766e",
            relief="flat",
            padx=10,
            pady=10,
        )
        self.grammar_text.grid(row=0, column=0, sticky="nsew", padx=1, pady=1)

        input_frame = ttk.Frame(left, style="Panel.TFrame")
        input_frame.grid(row=3, column=0, sticky="ew", pady=(12, 8))
        input_frame.columnconfigure(0, weight=1)
        ttk.Label(input_frame, text="Test String", style="Muted.TLabel").grid(row=0, column=0, sticky="w")
        self.input_entry = ttk.Entry(input_frame, font=("Cascadia Mono", 11))
        self.input_entry.grid(row=1, column=0, sticky="ew", pady=(4, 0))

        button_frame = ttk.Frame(left, style="Panel.TFrame")
        button_frame.grid(row=4, column=0, sticky="ew", pady=(4, 0))
        for index in range(2):
            button_frame.columnconfigure(index, weight=1)
        ttk.Button(button_frame, text="Analyze", style="Accent.TButton", command=self.analyze_current).grid(
            row=0, column=0, sticky="ew", padx=(0, 5)
        )
        ttk.Button(button_frame, text="Load Sample", style="Soft.TButton", command=self.load_sample).grid(
            row=0, column=1, sticky="ew"
        )

        export_frame = ttk.Frame(left, style="Panel.TFrame")
        export_frame.grid(row=5, column=0, sticky="ew", pady=(8, 0))
        for index in range(2):
            export_frame.columnconfigure(index, weight=1)
        ttk.Button(export_frame, text="Export XLSX", style="Soft.TButton", command=self.export_table).grid(
            row=0, column=0, sticky="ew", padx=(0, 5)
        )
        ttk.Button(export_frame, text="Export SVG", style="Soft.TButton", command=self.export_tree).grid(
            row=0, column=1, sticky="ew"
        )

        self.status_var = tk.StringVar(value="Ready")
        status_box = tk.Frame(left, bg="#f3f6f8")
        status_box.grid(row=6, column=0, sticky="ew", pady=(14, 0))
        status_box.columnconfigure(0, weight=1)
        ttk.Label(status_box, textvariable=self.status_var, style="Status.TLabel", wraplength=330).grid(
            row=0, column=0, sticky="ew", padx=10, pady=10
        )

        right = ttk.Frame(root, style="App.TFrame")
        right.grid(row=1, column=1, sticky="nsew", padx=(8, 14), pady=14)
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)

        summary = ttk.Frame(right, style="App.TFrame")
        summary.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        for index in range(3):
            summary.columnconfigure(index, weight=1)
        self.add_metric(summary, 0, "STATUS", self.summary_status)
        self.add_metric(summary, 1, "CONFLICTS", self.summary_conflicts)
        self.add_metric(summary, 2, "PARSE STEPS", self.summary_steps)

        self.tabs = ttk.Notebook(right)
        self.tabs.grid(row=1, column=0, sticky="nsew")

        self.transform_text = self.add_text_tab("Transform")
        self.sets_text = self.add_text_tab("Sets")
        self.table_tree = self.add_table_tab("Table")
        self.steps_tree = self.add_steps_tab("Steps")
        self.tree_canvas = self.add_canvas_tab("Tree")
        self.conflict_text = self.add_text_tab("Conflicts")

        controls = ttk.Frame(right, style="Toolbar.TFrame", padding=(0, 10, 0, 0))
        controls.grid(row=2, column=0, sticky="ew")
        ttk.Button(controls, text="Start", style="Soft.TButton", command=self.restart_animation).pack(side="left")
        ttk.Button(controls, text="Next", style="Accent.TButton", command=self.next_step).pack(side="left", padx=6)
        ttk.Button(controls, text="End", style="Soft.TButton", command=self.end_animation).pack(side="left")
        ttk.Button(controls, text="Auto Play", style="Soft.TButton", command=self.auto_play).pack(side="left")
        ttk.Button(controls, text="Stop", style="Warn.TButton", command=self.stop_animation).pack(side="left", padx=6)

    def add_metric(self, parent: ttk.Frame, column: int, label: str, variable: tk.StringVar) -> None:
        shell = tk.Frame(parent, bg="#d7e0e8")
        shell.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 8, 0))
        card = ttk.Frame(shell, style="Card.TFrame", padding=(14, 10))
        card.pack(fill="both", expand=True, padx=1, pady=1)
        ttk.Label(card, text=label, style="MetricName.TLabel").pack(anchor="w")
        ttk.Label(card, textvariable=variable, style="Metric.TLabel").pack(anchor="w", pady=(2, 0))

    def add_text_tab(self, title: str) -> tk.Text:
        frame = ttk.Frame(self.tabs, padding=8)
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        text = tk.Text(
            frame,
            font=("Cascadia Mono", 10),
            wrap="word",
            state="disabled",
            bg="#fbfdff",
            fg="#17212b",
            relief="flat",
            padx=12,
            pady=12,
            selectbackground="#b8d8d2",
        )
        text.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=text.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        text.configure(yscrollcommand=scrollbar.set)
        self.tabs.add(frame, text=title)
        return text

    def add_table_tab(self, title: str) -> ttk.Treeview:
        frame = ttk.Frame(self.tabs, padding=8)
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        tree = ttk.Treeview(frame, show="headings")
        tree.grid(row=0, column=0, sticky="nsew")
        xbar = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        ybar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        xbar.grid(row=1, column=0, sticky="ew")
        ybar.grid(row=0, column=1, sticky="ns")
        tree.configure(xscrollcommand=xbar.set, yscrollcommand=ybar.set)
        tree.tag_configure("odd", background="#fbfdff")
        tree.tag_configure("even", background="#f3f7fa")
        tree.tag_configure("conflict", background="#fff0df")
        self.tabs.add(frame, text=title)
        return tree

    def add_steps_tab(self, title: str) -> ttk.Treeview:
        frame = ttk.Frame(self.tabs, padding=8)
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        columns = ("step", "stack", "input", "action")
        tree = ttk.Treeview(frame, columns=columns, show="headings")
        for col, width in zip(columns, (70, 260, 260, 420)):
            tree.heading(col, text=col.title())
            tree.column(col, width=width, anchor="w", stretch=True)
        tree.grid(row=0, column=0, sticky="nsew")
        ybar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        ybar.grid(row=0, column=1, sticky="ns")
        tree.configure(yscrollcommand=ybar.set)
        self.tabs.add(frame, text=title)
        return tree

    def add_canvas_tab(self, title: str) -> tk.Canvas:
        frame = ttk.Frame(self.tabs, padding=8)
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        canvas = tk.Canvas(frame, bg="#ffffff", highlightthickness=0)
        canvas.grid(row=0, column=0, sticky="nsew")
        xbar = ttk.Scrollbar(frame, orient="horizontal", command=canvas.xview)
        ybar = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
        xbar.grid(row=1, column=0, sticky="ew")
        ybar.grid(row=0, column=1, sticky="ns")
        canvas.configure(xscrollcommand=xbar.set, yscrollcommand=ybar.set)
        self.tabs.add(frame, text=title)
        return canvas

    def show_initial_state(self) -> None:
        self.result = None
        self.animation_index = 0
        self.grammar_text.delete("1.0", "end")
        self.input_entry.delete(0, "end")
        self.set_text(self.transform_text, "")
        self.set_text(self.sets_text, "")
        self.set_text(self.conflict_text, "")
        self.clear_table_tree()
        self.clear_steps_tree()
        self.tree_canvas.delete("all")
        self.summary_status.set("Not analyzed")
        self.summary_conflicts.set("0")
        self.summary_steps.set("0")
        self.status_var.set("Enter a grammar and input string, then click Analyze.")
        self.tabs.select(self.transform_text.master)

    def load_sample(self) -> None:
        title, grammar, input_text = SAMPLES[self.sample_index]
        self.sample_index = (self.sample_index + 1) % len(SAMPLES)

        self.grammar_text.delete("1.0", "end")
        self.grammar_text.insert("1.0", grammar)
        self.input_entry.delete(0, "end")
        self.input_entry.insert(0, input_text)
        self.result = None
        self.animation_index = 0
        self.stop_animation(show_message=False)
        self.set_text(self.transform_text, "")
        self.set_text(self.sets_text, "")
        self.set_text(self.conflict_text, "")
        self.clear_table_tree()
        self.clear_steps_tree()
        self.tree_canvas.delete("all")
        self.status_var.set(f"Loaded sample: {title}. Click Analyze to generate the parse tree.")
        self.summary_status.set("Sample loaded")
        self.summary_conflicts.set("0")
        self.summary_steps.set("0")
        self.tabs.select(self.transform_text.master)

    def analyze_current(self) -> None:
        grammar_text = self.grammar_text.get("1.0", "end")
        input_text = self.input_entry.get()
        try:
            self.result = analyze(grammar_text, input_text)
        except GrammarError as exc:
            messagebox.showerror("Grammar Error", str(exc))
            self.status_var.set("Grammar error. Please check the input format.")
            return
        except Exception as exc:
            messagebox.showerror("Analysis Error", str(exc))
            self.status_var.set("Analysis failed.")
            return

        self.stop_animation()
        self.animation_index = 0
        self.populate_pipeline()
        self.populate_sets()
        self.populate_conflicts()
        self.populate_parse_table()
        self.populate_steps()
        self.draw_tree()
        self.show_tree_tab()
        self.summary_status.set("Accepted" if self.result.parse_success and not self.result.conflicts else "Needs review")
        self.summary_conflicts.set(str(len(self.result.conflicts)))
        self.summary_steps.set(str(len(self.result.parse_steps)))
        self.status_var.set(" | ".join(self.result.diagnostics))

    def populate_pipeline(self) -> None:
        if not self.result:
            return
        chunks = ["ORIGINAL GRAMMAR", grammar_to_text(self.result.original), ""]
        for index, step in enumerate(self.result.transformations, start=1):
            chunks.extend(
                [
                    f"STEP {index}: {step.title}",
                    step.explanation,
                    "",
                    "Before:",
                    grammar_to_text(step.before),
                    "",
                    "After:",
                    grammar_to_text(step.after),
                    "",
                ]
            )
        chunks.extend(["FINAL LL(1) CANDIDATE GRAMMAR", grammar_to_text(self.result.factored)])
        self.set_text(self.transform_text, "\n".join(chunks))

    def populate_sets(self) -> None:
        if not self.result:
            return
        lines = ["FIRST SETS"]
        for nt in self.result.factored.order:
            lines.append(f"FIRST({nt}) = {{ {', '.join(sorted(self.result.first[nt]))} }}")
        lines.append("")
        lines.append("FOLLOW SETS")
        for nt in self.result.factored.order:
            lines.append(f"FOLLOW({nt}) = {{ {', '.join(sorted(self.result.follow[nt]))} }}")
        self.set_text(self.sets_text, "\n".join(lines))

    def populate_conflicts(self) -> None:
        if not self.result:
            return
        if not self.result.conflicts:
            self.set_text(self.conflict_text, "No LL(1) parsing table conflicts found.")
            return
        lines = ["LL(1) CONFLICTS"]
        for nt, terminal, entries in self.result.conflicts:
            choices = " ; ".join(f"{nt} -> {production_to_text(prod)}" for prod in entries)
            lines.append(f"M[{nt}, {terminal}] has {len(entries)} choices: {choices}")
        self.set_text(self.conflict_text, "\n".join(lines))

    def populate_parse_table(self) -> None:
        if not self.result:
            return
        tree = self.table_tree
        self.clear_table_tree()
        terminals = sorted(self.result.factored.terminals | {EOF_SYMBOL})
        columns = ["nonterminal"] + terminals
        tree.configure(columns=columns)
        for column in columns:
            tree.heading(column, text=column)
            tree.column(column, width=150 if column != "nonterminal" else 120, anchor="w", stretch=True)
        conflict_cells = {(nt, terminal) for nt, terminal, _ in self.result.conflicts}
        for row_index, nt in enumerate(self.result.factored.order):
            values = [nt]
            row_has_conflict = False
            for terminal in terminals:
                entries = self.result.parse_table.get(nt, {}).get(terminal, [])
                row_has_conflict = row_has_conflict or (nt, terminal) in conflict_cells
                cell = "\n".join(f"{nt} -> {production_to_text(prod)}" for prod in entries)
                values.append(cell)
            tag = "conflict" if row_has_conflict else "even" if row_index % 2 == 0 else "odd"
            tree.insert("", "end", values=values, tags=(tag,))

    def populate_steps(self) -> None:
        if not self.result:
            return
        self.clear_steps_tree()
        for step in self.result.parse_steps:
            self.steps_tree.insert(
                "",
                "end",
                iid=str(step.step),
                values=(step.step, " ".join(step.stack), " ".join(step.input_buffer), step.action),
                tags=(step.status,),
            )
        self.steps_tree.tag_configure("error", background="#ffe9e9")
        self.steps_tree.tag_configure("ok", background="#fbfdff")

    def clear_table_tree(self) -> None:
        for item in self.table_tree.get_children():
            self.table_tree.delete(item)
        self.table_tree.configure(columns=())

    def clear_steps_tree(self) -> None:
        for item in self.steps_tree.get_children():
            self.steps_tree.delete(item)

    def set_text(self, widget: tk.Text, value: str) -> None:
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", value)
        widget.configure(state="disabled")

    def restart_animation(self) -> None:
        if not self.result or not self.result.parse_steps:
            self.status_var.set("Analyze a grammar before using the animation controls.")
            return
        self.show_steps_tab()
        self.animation_index = 0
        self.next_step()

    def next_step(self) -> None:
        if not self.result or not self.result.parse_steps:
            self.status_var.set("Analyze a grammar before using the animation controls.")
            return
        if self.animation_index >= len(self.result.parse_steps):
            self.stop_animation()
            self.status_var.set("Animation is already at the final parsing step.")
            return
        self.show_steps_tab()
        step = self.result.parse_steps[self.animation_index]
        self.steps_tree.selection_set(str(step.step))
        self.steps_tree.focus(str(step.step))
        self.steps_tree.see(str(step.step))
        self.animation_index += 1
        self.status_var.set(
            f"Animation step {step.step}/{len(self.result.parse_steps)}: {step.action}"
        )

    def end_animation(self) -> None:
        if not self.result or not self.result.parse_steps:
            self.status_var.set("Analyze a grammar before using the animation controls.")
            return
        self.stop_animation(show_message=False)
        self.show_steps_tab()
        last_step = self.result.parse_steps[-1]
        self.animation_index = len(self.result.parse_steps)
        self.steps_tree.selection_set(str(last_step.step))
        self.steps_tree.focus(str(last_step.step))
        self.steps_tree.see(str(last_step.step))
        self.status_var.set(f"Jumped to final step {last_step.step}: {last_step.action}")

    def auto_play(self) -> None:
        if not self.result or not self.result.parse_steps:
            self.status_var.set("Analyze a grammar before using the animation controls.")
            return
        self.stop_animation(show_message=False)
        self.show_steps_tab()
        self.status_var.set("Auto Play started.")

        def tick() -> None:
            self.next_step()
            if self.result and self.animation_index < len(self.result.parse_steps):
                self.animation_job = self.after(850, tick)
            else:
                self.animation_job = None
                self.status_var.set("Auto Play finished.")

        tick()

    def stop_animation(self, show_message: bool = True) -> None:
        if self.animation_job:
            self.after_cancel(self.animation_job)
            self.animation_job = None
            if show_message:
                self.status_var.set("Auto Play stopped.")
        elif show_message:
            self.status_var.set("Auto Play is not running.")

    def show_steps_tab(self) -> None:
        self.tabs.select(self.steps_tree.master)

    def show_tree_tab(self) -> None:
        self.tabs.select(self.tree_canvas.master)

    def draw_tree(self) -> None:
        self.tree_canvas.delete("all")
        if not self.result or not self.result.parse_tree:
            return
        positions, width, height = self.layout_tree(self.result.parse_tree)
        self.tree_canvas.configure(scrollregion=(0, 0, width, height))
        for parent in self.walk_nodes(self.result.parse_tree):
            x1, y1 = positions[id(parent)]
            for child in parent.children:
                x2, y2 = positions[id(child)]
                parent_h = self.node_box_size(parent.symbol)[1]
                child_h = self.node_box_size(child.symbol)[1]
                self.tree_canvas.create_line(
                    x1,
                    y1 + parent_h // 2,
                    x2,
                    y2 - child_h // 2,
                    fill="#9aabba",
                    width=2,
                    smooth=True,
                )
        for node in self.walk_nodes(self.result.parse_tree):
            x, y = positions[id(node)]
            w, h = self.node_box_size(node.symbol)
            is_nonterminal = node.symbol in self.result.factored.nonterminals
            if node.symbol == EPSILON:
                fill, outline, text_fill = "#fff4db", "#b45309", "#7c2d12"
            elif is_nonterminal:
                fill, outline, text_fill = "#e8f6f3", "#0f766e", "#134e4a"
            else:
                fill, outline, text_fill = "#f5f7fb", "#64748b", "#1f2937"
            self.tree_canvas.create_rectangle(
                x - w // 2,
                y - h // 2,
                x + w // 2,
                y + h // 2,
                fill=fill,
                outline=outline,
                width=2,
            )
            self.tree_canvas.create_text(x, y, text=node.symbol, font=("Segoe UI", 10, "bold"), fill=text_fill)

    def node_box_size(self, symbol: str) -> Tuple[int, int]:
        return max(56, len(symbol) * 9 + 24), 34

    def layout_tree(self, root: ParseTreeNode) -> Tuple[Dict[int, Tuple[int, int]], int, int]:
        positions: Dict[int, Tuple[int, int]] = {}
        leaf_gap = 86
        level_gap = 82
        margin_x = 54
        margin_y = 42
        leaf_index = 0
        max_depth = 0

        def visit(node: ParseTreeNode, depth: int) -> float:
            nonlocal leaf_index, max_depth
            max_depth = max(max_depth, depth)
            if not node.children:
                x = margin_x + leaf_index * leaf_gap
                leaf_index += 1
            else:
                child_x = [visit(child, depth + 1) for child in node.children]
                x = sum(child_x) / len(child_x)
            positions[id(node)] = (int(x), margin_y + depth * level_gap)
            return x

        visit(root, 0)
        width = max(900, margin_x * 2 + max(0, leaf_index - 1) * leaf_gap)
        height = max(500, margin_y * 2 + max_depth * level_gap)
        return positions, width, height

    def walk_nodes(self, root: ParseTreeNode):
        yield root
        for child in root.children:
            yield from self.walk_nodes(child)

    def export_table(self) -> None:
        if not self.result:
            messagebox.showinfo("Analyze First", "Analyze a grammar before exporting.")
            return
        path = filedialog.asksaveasfilename(
            title="Export parsing table",
            defaultextension=".xlsx",
            filetypes=[("Excel workbook", "*.xlsx")],
        )
        if not path:
            return
        export_parse_table_xlsx(path, self.result.factored, self.result.parse_table)
        self.status_var.set(f"Parsing table exported to {Path(path).name}.")

    def export_tree(self) -> None:
        if not self.result or not self.result.parse_tree:
            messagebox.showinfo("Analyze First", "Analyze a grammar before exporting.")
            return
        path = filedialog.asksaveasfilename(
            title="Export parse tree",
            defaultextension=".svg",
            filetypes=[("SVG image", "*.svg")],
        )
        if not path:
            return
        export_parse_tree_svg(path, self.result.parse_tree)
        self.status_var.set(f"Parse tree exported to {Path(path).name}.")


def main() -> None:
    app = ParseGenApp()
    app.mainloop()
