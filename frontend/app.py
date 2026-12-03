import random
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from itertools import accumulate
from tkinter import ttk

from backend.bfs import EXAMPLE, GOAL, neighbors, solve as solve_bfs
from backend.dfs import solve as solve_dfs
from backend.dls import MAX_DEPTH, solve as solve_dls
from backend.ucs import MOVE_COST, solve as solve_ucs

BACKGROUND = "#f7f4f6"
PANEL = "#ffffff"
TILE = "#eee5ec"
TEXT = "#211720"
MUTED = "#534450"
PINK = "#a52662"
INK = "#ffffff"
LINE = "#dcd0da"
BLUSH = "#f8e6f0"
DETAIL_BG = "#f5efe7"
DETAIL_TEXT = "#594637"
TRACE_PAGE = 100
SOLVERS = {"BFS": solve_bfs, "DFS": solve_dfs, "UCS": solve_ucs, "DLS": solve_dls}
TRACE_COLUMNS = ("#", "Trạng thái", "Độ sâu", "Frontier", "Nút mới", "Chi phí")
DLS_COLUMNS = (*TRACE_COLUMNS[:3], "Nước đi", "Kết quả")


class PuzzleApp:
    def __init__(self, root):
        self.root = root
        self.result = None
        self.path_costs = []
        self.step = 0
        self.page = 0
        self.timer = None
        self.pool = ThreadPoolExecutor(max_workers=1)

        root.title("8 Puzzle · BFS / DFS / UCS / DLS")
        root.geometry("1080x760")
        root.minsize(900, 740)
        root.configure(bg=BACKGROUND)
        root.protocol("WM_DELETE_WINDOW", self.close)

        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL,
                        borderwidth=0, bordercolor=LINE, foreground=TEXT,
                        rowheight=29, font=("Segoe UI", 11))
        style.configure("Treeview.Heading", background=BLUSH, foreground=PINK,
                        bordercolor=BLUSH, lightcolor=BLUSH, darkcolor=BLUSH,
                        relief="flat", padding=(2, 7), font=("Segoe UI", 10, "bold"))
        style.map("Treeview", background=[("selected", "#f4d9e8")],
                  foreground=[("selected", TEXT)])
        style.configure("Vertical.TScrollbar", background="#d7c3cf", troughcolor=BACKGROUND,
                        bordercolor=BACKGROUND, lightcolor="#d7c3cf", darkcolor="#d7c3cf")

        layout = tk.Frame(root, bg=BACKGROUND)
        layout.pack(fill="both", expand=True, padx=16, pady=12)

        header = tk.Frame(layout, bg=BACKGROUND)
        header.pack(fill="x", pady=(0, 12))
        self.label(header, "8 Puzzle", 26, TEXT, BACKGROUND, bold=True).pack(side="left")
        self.label(header, "MSSV 24110139", 11, MUTED, BACKGROUND, bold=True).pack(side="right")

        content = tk.Frame(layout, bg=BACKGROUND)
        content.pack(fill="both", expand=True)
        content.columnconfigure((0, 1), weight=1, uniform="workspace")
        content.rowconfigure(0, weight=1)

        workspace = tk.Frame(content, bg=BACKGROUND)
        workspace.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        inputs = self.panel(workspace)
        inputs.pack(fill="x", pady=(0, 10))
        viewer = self.panel(workspace)
        viewer.pack(fill="both", expand=True)

        self.label(inputs, "Thiết lập bài toán", 13, bold=True).pack(anchor="w")
        states = tk.Frame(inputs, bg=PANEL)
        states.pack(fill="x", pady=(6, 4))
        states.columnconfigure((0, 1), weight=1, uniform="states")
        self.start = self.board_input(states, 0, "Trạng thái đầu", EXAMPLE)
        self.goal = self.board_input(states, 1, "Trạng thái đích", GOAL)
        self.label(inputs, "Nhập mỗi số từ 0 đến 8 một lần. Số 0 là ô trống.", 10, MUTED).pack(anchor="w")
        tools = tk.Frame(inputs, bg=PANEL)
        tools.pack(fill="x", pady=(8, 0))
        self.shuffle_button = self.button(tools, "Xáo trộn", self.shuffle)
        self.solve_buttons = {
            name: self.button(tools, name, lambda name=name: self.search(algorithm=name),
                              primary=name == "BFS")
            for name in SOLVERS
        }
        self.label(tools, "Độ sâu", 9, MUTED).pack(side="left", padx=(4, 3))
        self.depth = tk.Spinbox(tools, from_=0, to=MAX_DEPTH, width=3, font=("Segoe UI", 10))
        self.depth.delete(0, "end")
        self.depth.insert(0, "2")
        self.depth.pack(side="left")
        self.input_controls = [self.start, self.goal, self.shuffle_button, self.depth,
                               *self.solve_buttons.values()]
        self.start.bind("<Return>", self.search)
        self.goal.bind("<Return>", self.search)

        self.label(viewer, "Bàn phát lời giải", 13, bold=True).pack(anchor="w")
        player = tk.Frame(viewer, bg=PANEL)
        player.pack(expand=True)
        stage = tk.Frame(player, bg=PANEL)
        stage.pack()
        board = tk.Frame(stage, bg=BLUSH, padx=4, pady=4)
        board.pack(side="left")
        self.tiles = []
        for index in range(9):
            tile = self.label(board, "", 25, bg=TILE, width=3, anchor="center", bold=True)
            tile.grid(row=index // 3, column=index % 3, padx=3, pady=3, ipady=4)
            self.tiles.append(tile)

        details = tk.Frame(stage, bg=DETAIL_BG, padx=8, pady=8, width=132, height=148)
        details.pack(side="left", padx=(40, 0))
        details.pack_propagate(False)
        self.label(details, "Nước đi", 10, DETAIL_TEXT, DETAIL_BG, bold=True).pack(anchor="w")
        self.step_label = self.label(details, "", 11, DETAIL_TEXT, DETAIL_BG, bold=True)
        self.step_label.pack(anchor="w", pady=(3, 0))
        self.direction_label = self.label(details, "", 10, DETAIL_TEXT, DETAIL_BG,
                                          wraplength=114, justify="left")
        self.direction_label.pack(anchor="w", pady=(3, 0))
        self.cost_label = self.label(details, "", 9, DETAIL_TEXT, DETAIL_BG, justify="left")
        self.cost_label.pack(anchor="w", pady=(3, 0))
        transport = tk.Frame(player, bg=PANEL)
        transport.pack(pady=(7, 0))
        self.playback = [
            self.button(transport, "Đầu", lambda: self.seek(0)),
            self.button(transport, "Lùi", lambda: self.seek(self.step - 1)),
            self.button(transport, "Phát", self.toggle_play, primary=True),
            self.button(transport, "Tiến", lambda: self.seek(self.step + 1)),
            self.button(transport, "Cuối", lambda: self.seek(len(self.result.path) - 1)),
        ]
        self.play_button = self.playback[2]
        style.configure("Playback.Horizontal.TScale", background=PINK, troughcolor=TILE,
                        lightcolor=PINK, darkcolor=PINK, bordercolor=TILE)
        self.position = tk.DoubleVar(master=root)
        self.timeline = ttk.Scale(player, from_=0, to=1, variable=self.position,
                                  command=self.scrub, style="Playback.Horizontal.TScale")
        self.timeline.pack(fill="x", pady=(7, 0))

        trace = self.panel(content)
        trace.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        self.label(trace, "Kết quả tìm kiếm", 15, bold=True).pack(anchor="w")
        metrics = tk.Frame(trace, bg=PANEL)
        metrics.pack(fill="x", pady=(8, 4))
        self.metrics = {}
        for column, caption in enumerate(("Số bước", "Nút đã xét", "Thời gian", "Chi phí UCS")):
            metrics.columnconfigure(column, weight=1, uniform="metrics")
            card = tk.Frame(metrics, bg=BLUSH, padx=7, pady=6)
            card.grid(row=0, column=column, sticky="nsew", padx=(0, 4))
            self.label(card, caption, 10, MUTED, BLUSH, bold=True).pack(anchor="w")
            value = self.label(card, "—", 15, PINK, BLUSH, bold=True)
            value.pack(anchor="w")
            self.metrics[caption] = value

        self.status = self.label(trace, "", 10, MUTED, wraplength=350, justify="left")
        self.status.pack(fill="x", pady=(0, 8))
        heading = tk.Frame(trace, bg=PANEL)
        heading.pack(fill="x", pady=(0, 7))
        self.trace_title = self.label(heading, "Vết tìm kiếm", 11, bold=True)
        self.trace_title.pack(side="left")
        pages = tk.Frame(heading, bg=PANEL)
        pages.pack(side="right")
        self.prev_page = self.button(pages, "‹", lambda: self.show_trace(self.page - 1))
        self.page_label = self.label(pages, "", 9, MUTED)
        self.page_label.pack(side="left", padx=4)
        self.next_page = self.button(pages, "›", lambda: self.show_trace(self.page + 1))
        self.trace_note = self.label(trace, "", 10, MUTED)
        self.trace_note.pack(side="bottom", anchor="w", pady=(6, 0))

        table = tk.Frame(trace, bg=PANEL)
        table.pack(fill="both", expand=True)
        columns = (*TRACE_COLUMNS, *DLS_COLUMNS[3:])
        self.tree = ttk.Treeview(table, columns=columns, show="headings", height=4)
        self.tree.tag_configure("alternate", background="#f7f1f5")
        for name, width in zip(columns, (34, 150, 56, 62, 65, 59, 78, 86)):
            self.tree.heading(name, text=name)
            self.tree.column(name, width=width, minwidth=min(width, 85), anchor="center",
                             stretch=False)
        self.tree.bind("<Configure>", self.fit_trace_columns)
        scroll = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)

        self.clear_result(EXAMPLE)

    @staticmethod
    def panel(parent):
        return tk.Frame(parent, bg=PANEL, padx=13, pady=10,
                        highlightthickness=1, highlightbackground=LINE)

    @staticmethod
    def label(parent, text, size, color=TEXT, bg=PANEL, anchor="w", bold=False, **options):
        return tk.Label(parent, text=text, bg=bg, fg=color, anchor=anchor,
                        font=("Segoe UI", size, "bold" if bold else "normal"), **options)

    @staticmethod
    def button(parent, text, command, primary=False):
        button = tk.Button(parent, text=text, command=command, relief="flat",
                           bg=PINK if primary else TILE, fg=INK if primary else TEXT,
                           activebackground=PINK, activeforeground=INK,
                           disabledforeground="#8d7c88", padx=10, pady=4,
                           font=("Segoe UI", 10), cursor="hand2")
        button.pack(side="left", padx=(0, 4))
        return button

    def board_input(self, parent, column, title, board):
        card = tk.Frame(parent, bg=PANEL)
        card.grid(row=0, column=column, sticky="ew", padx=4)
        self.label(card, title, 10, MUTED).pack(anchor="center")

        preview = tk.Frame(card, bg=PANEL)
        preview.pack(pady=3)
        tiles = []
        for index in range(9):
            tile = self.label(preview, "", 11, bg=TILE, width=3, anchor="center")
            tile.grid(row=index // 3, column=index % 3, padx=2, pady=2)
            tiles.append(tile)

        value = tk.StringVar(master=card, value=" ".join(map(str, board)))
        entry = tk.Entry(card, textvariable=value, width=17, justify="center",
                         bg=TILE, fg=TEXT, disabledbackground=TILE,
                         disabledforeground=MUTED, insertbackground=PINK, relief="flat",
                         font=("Consolas", 11))
        entry.pack(fill="x", ipady=4, pady=(0, 4))

        def refresh_preview(*_):
            digits = "".join(value.get().split())
            valid = sorted(digits) == list("012345678")
            for index, tile in enumerate(tiles):
                digit = digits[index] if valid else ""
                tile.configure(text=digit if digit != "0" else "",
                               bg=BACKGROUND if digit == "0" else TILE)

        value.trace_add("write", refresh_preview)
        refresh_preview()
        return entry

    @staticmethod
    def set_board(entry, board):
        entry.delete(0, "end")
        entry.insert(0, " ".join(map(str, board)))

    @staticmethod
    def read_board(entry, title):
        raw = "".join(entry.get().split())
        if sorted(raw) != list("012345678"):
            raise ValueError(f"{title} phải chứa mỗi số từ 0 đến 8 đúng một lần.")
        return tuple(map(int, raw))

    def shuffle(self):
        try:
            board = self.read_board(self.goal, "Trạng thái đích")
        except ValueError as error:
            self.status.configure(text=str(error))
            return

        previous = None
        for _ in range(19):
            next_board = random.choice([state for state, _ in neighbors(board)
                                        if state != previous])
            previous, board = board, next_board
        self.set_board(self.start, board)
        self.clear_result(board)

    def clear_result(self, board):
        self.stop()
        self.result = None
        self.path_costs = []
        self.step = 0
        self.position.set(0)
        self.timeline.state(["disabled"])
        self.draw_board(board)
        self.step_label.configure(text="Chưa giải")
        self.direction_label.configure(text="Chọn thuật toán để xem nước đi.")
        self.cost_label.configure(text="")
        self.status.configure(text="Nhập hai trạng thái rồi chọn thuật toán.")
        self.trace_note.configure(text="Nút mới là số trạng thái được thêm vào Frontier ở lượt đó.")
        for label in self.metrics.values():
            label.configure(text="—")
        self.trace_title.configure(text="Vết tìm kiếm")
        self.tree.configure(displaycolumns=TRACE_COLUMNS[:-1])
        self.fit_trace_columns()
        for button in self.playback:
            button.configure(state="disabled")
        self.show_trace(0)

    def draw_board(self, board, moved=None):
        for index, (tile, value) in enumerate(zip(self.tiles, board)):
            tile.configure(text=str(value) if value else "",
                           bg=PINK if index == moved else TILE if value else BACKGROUND,
                           fg=INK if index == moved else TEXT)

    def search(self, _event=None, *, algorithm="BFS"):
        if self.solve_buttons[algorithm]["state"] == "disabled":
            return

        try:
            start = self.read_board(self.start, "Trạng thái đầu")
            goal = self.read_board(self.goal, "Trạng thái đích")
        except ValueError as error:
            self.status.configure(text=str(error))
            return

        args = (start, goal)
        if algorithm == "DLS":
            try:
                limit = int(self.depth.get())
                if not 0 <= limit <= MAX_DEPTH:
                    raise ValueError
            except ValueError:
                self.status.configure(text=f"Độ sâu DLS phải là số nguyên từ 0 đến {MAX_DEPTH}.")
                return
            args += (limit,)

        self.clear_result(start)
        for name, button in self.solve_buttons.items():
            selected = name == algorithm
            button.configure(bg=PINK if selected else TILE,
                             fg=INK if selected else TEXT,
                             disabledforeground=INK if selected else MUTED)
        for control in self.input_controls:
            control.configure(state="disabled")
        self.trace_title.configure(text=f"Vết tìm kiếm {algorithm}")
        if algorithm == "UCS":
            self.tree.configure(displaycolumns=TRACE_COLUMNS)
            self.fit_trace_columns()
        elif algorithm == "DLS":
            self.tree.configure(displaycolumns=DLS_COLUMNS)
            self.trace_note.configure(text=f"Giới hạn {limit} · Cutoff là nhánh đã chạm giới hạn.")
            self.fit_trace_columns()
        self.status.configure(text=f"Đang tìm lời giải bằng {algorithm}…")
        future = self.pool.submit(SOLVERS[algorithm], *args)
        self.root.after(30, self.read_result, future, algorithm)

    def read_result(self, future, algorithm):
        if not future.done():
            self.root.after(30, self.read_result, future, algorithm)
            return

        for control in self.input_controls:
            control.configure(state="normal")
        try:
            self.result = future.result()
        except Exception as error:
            self.status.configure(text=f"Lỗi khi chạy {algorithm}: {error}")
            return

        costs = self.result.trace_costs
        self.metrics["Nút đã xét"].configure(text=f"{len(self.result.trace):,}")
        self.metrics["Thời gian"].configure(text=f"{self.result.milliseconds:.1f} ms")
        self.show_trace(0)
        if not self.result.path:
            message = ("Cutoff · Chưa tìm thấy đích trong giới hạn độ sâu."
                       if self.result.cutoff else "Không có đường đi tới đích.")
            self.status.configure(text=message)
            return

        if costs:
            self.path_costs = list(accumulate(
                (MOVE_COST[move] for _, move in self.result.path[1:]), initial=0
            ))
        self.metrics["Số bước"].configure(text=f"{len(self.result.path) - 1:,}")
        self.metrics["Chi phí UCS"].configure(text=costs[-1] if costs else "—")
        self.status.configure(text=f"{algorithm} đã tìm thấy lời giải.")
        last = len(self.result.path) - 1
        self.timeline.configure(to=max(1, last))
        if last:
            self.timeline.state(["!disabled"])
        self.show_step(0)

    def fit_trace_columns(self, _event=None):
        fixed_width = sum(self.tree.column(name, "width")
                          for name in self.tree["displaycolumns"] if name != "Trạng thái")
        self.tree.column("Trạng thái", width=max(85, self.tree.winfo_width() - fixed_width - 4))

    def show_trace(self, page):
        rows = self.result.trace if self.result else []
        costs = self.result.trace_costs if self.result else None
        actions = self.result.trace_actions if self.result else None
        pages = max(1, (len(rows) + TRACE_PAGE - 1) // TRACE_PAGE)
        self.page = max(0, min(page, pages - 1))
        self.tree.delete(*self.tree.get_children())
        start = self.page * TRACE_PAGE
        for index, (board, depth, frontier, added) in enumerate(
            rows[start:start + TRACE_PAGE], start=start + 1
        ):
            self.tree.insert("", "end", tags=("alternate",) if index % 2 == 0 else (),
                             values=(index, " ".join(map(str, board)),
                                               depth, frontier, added,
                                               costs[index - 1] if costs is not None else "",
                                               *(actions[index - 1] if actions is not None else ("", ""))))
        self.tree.yview_moveto(0)
        self.page_label.configure(text=f"{self.page + 1} / {pages}" if rows else "—")
        self.prev_page.configure(state="normal" if self.page > 0 else "disabled")
        self.next_page.configure(state="normal" if self.page + 1 < pages else "disabled")

    def show_step(self, step):
        path = self.result.path
        last = len(path) - 1
        self.step = max(0, min(step, last))
        self.position.set(self.step)
        board, direction = path[self.step]
        moved = path[self.step - 1][0].index(0) if self.step else None
        self.draw_board(board, moved)
        self.step_label.configure(text=f"Bước {self.step:,}/{last:,}")
        if self.step:
            movement = f"Ô trống: {direction.lower()}"
            if self.step == last:
                movement += "\nĐã tới đích"
        else:
            movement = "Trạng thái ban đầu" if last else "Đã ở trạng thái đích"
        self.direction_label.configure(text=movement)
        cost_text = ""
        if self.path_costs:
            cost_text = f"Tích lũy: {self.path_costs[self.step]}"
            if self.step:
                cost_text = f"Nước này: +{MOVE_COST[direction]}\n{cost_text}"
        self.cost_label.configure(text=cost_text)
        available = (self.step > 0, self.step > 0, last > 0,
                     self.step < last, self.step < last)
        for button, enabled in zip(self.playback, available):
            button.configure(state="normal" if enabled else "disabled")

    def seek(self, step):
        self.stop()
        self.show_step(step)

    def scrub(self, value):
        self.seek(round(float(value)))

    def toggle_play(self):
        if self.timer is not None:
            self.stop()
            return
        if self.step == len(self.result.path) - 1:
            self.show_step(0)
        self.play_button.configure(text="Dừng")
        self.timer = self.root.after(400, self.advance)

    def advance(self):
        self.timer = None
        self.show_step(self.step + 1)
        if self.step < len(self.result.path) - 1:
            self.timer = self.root.after(400, self.advance)
        else:
            self.stop()

    def stop(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        self.play_button.configure(text="Phát")

    def close(self):
        self.stop()
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()
