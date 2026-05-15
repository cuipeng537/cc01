import tkinter as tk
from tkinter import messagebox
import random
import time
from enum import Enum
import os


class GameState(Enum):
    READY = "ready"
    PLAYING = "playing"
    WON = "won"
    LOST = "lost"


class Minesweeper:
    PRIMARY_BLUE = "#0A6BCA"
    DARK_BLUE = "#065399"
    LIGHT_BLUE = "#CFE1F5"
    VERY_LIGHT_BLUE = "#E8F0FE"
    HEADER_BG = "#0A6BCA"
    CELL_UNREVEALED = "#D6E4F0"
    CELL_REVEALED = "#F5F8FC"
    CELL_BORDER_DARK = "#8AACC8"
    FLAG_BG = "#B8D4F0"
    MINE_BG = "#FF6B6B"
    TIMER_BG = "#001A33"
    TIMER_FG = "#4FC3F7"
    GRID_BG = "#B0CCE0"
    WINDOW_BG = "#E0ECF5"

    DIFFICULTIES = {
        "初级 (9×9, 10雷)":  {"rows": 9,  "cols": 9,  "mines": 10},
        "中级 (16×16, 40雷)": {"rows": 16, "cols": 16, "mines": 40},
        "高级 (30×16, 99雷)": {"rows": 30, "cols": 16, "mines": 99},
    }

    CELL_SIZE = 28
    HEADER_HEIGHT = 70

    COLORS = {
        1: "#0A6BCA", 2: "#2E7D32", 3: "#C62828",
        4: "#0D47A1", 5: "#6A1B9A", 6: "#00838F",
        7: "#212121", 8: "#757575",
    }

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("扫雷")
        self.root.resizable(False, False)
        self.root.configure(bg=self.WINDOW_BG)

        # 加载窗口图标（文件缺失时静默跳过）
        self.icon_img = None
        icon_path = os.path.join(os.path.dirname(__file__), "minesweeper_icon.png")
        try:
            self.icon_img = tk.PhotoImage(file=icon_path)
            self.root.iconphoto(True, self.icon_img)
        except Exception:
            pass

        self.diff_key = "初级 (9×9, 10雷)"

        self.state = GameState.READY
        self.start_time: float | None = None
        self.timer_id: int | None = None
        self.flag_count = 0
        self.revealed_count = 0

        self.board: list[list[int]] = []
        self.revealed: list[list[bool]] = []
        self.flags: list[list[bool]] = []
        self.mine_positions: list[tuple[int, int]] = []
        self.buttons: list[list[tk.Button | None]] = []

        self._setup_menu()
        self._build_header()
        self._build_grid()
        self._new_game()

        self.root.mainloop()

    # ─── Helpers ─────────────────────────────────────────────────

    def _neighbors(self, r: int, c: int):
        """生成 (r,c) 周围 8 个格子的有效坐标（不含自身）。"""
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nr, nc = r + dr, c + dc
                if 0 <= nr < self.rows and 0 <= nc < self.cols:
                    yield nr, nc

    def _center_toplevel(self, win: tk.Toplevel | tk.Tk, w: int, h: int):
        sw = win.winfo_screenwidth()
        sh = win.winfo_screenheight()
        win.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

    def _make_primary_btn(self, parent: tk.Misc, text: str, command, pady=10):
        tk.Button(parent, text=text, width=8,
                  bg=self.PRIMARY_BLUE, fg="white",
                  activebackground=self.DARK_BLUE, activeforeground="white",
                  font=("微软雅黑", 10),
                  command=command).pack(pady=pady)

    # ─── Menu Bar ────────────────────────────────────────────────

    def _setup_menu(self):
        menubar = tk.Menu(self.root, bg=self.PRIMARY_BLUE, fg="#FFFFFF",
                          activebackground=self.LIGHT_BLUE, activeforeground=self.DARK_BLUE)

        game_menu = tk.Menu(menubar, tearoff=0, bg="#FFFFFF", fg=self.DARK_BLUE,
                            activebackground=self.LIGHT_BLUE, activeforeground=self.DARK_BLUE)
        for label in self.DIFFICULTIES:
            game_menu.add_command(
                label=label,
                command=lambda k=label: self._set_difficulty(k),
            )
        game_menu.add_separator()
        game_menu.add_command(label="重新开始", command=self._new_game)
        game_menu.add_separator()
        game_menu.add_command(label="退出", command=self.root.quit)
        menubar.add_cascade(label="游戏", menu=game_menu)

        help_menu = tk.Menu(menubar, tearoff=0, bg="#FFFFFF", fg=self.DARK_BLUE,
                            activebackground=self.LIGHT_BLUE, activeforeground=self.DARK_BLUE)
        help_menu.add_command(label="关于", command=self._show_about)
        menubar.add_cascade(label="帮助", menu=help_menu)

        menubar.add_command(label="🎨", command=self._show_image_preview)
        self.root.config(menu=menubar)

    # ─── GUI Construction ────────────────────────────────────────

    def _build_header(self):
        self.header_frame = tk.Frame(self.root, bg=self.HEADER_BG, height=self.HEADER_HEIGHT)
        self.header_frame.pack(fill="x", side="top")
        self.header_frame.pack_propagate(False)

        accent = tk.Frame(self.header_frame, bg=self.LIGHT_BLUE, height=2)
        accent.pack(fill="x", side="top")

        inner = tk.Frame(self.header_frame, bg=self.HEADER_BG)
        inner.pack(fill="both", expand=True, padx=10, pady=6)

        mine_frame = tk.Frame(inner, bg=self.TIMER_BG, bd=2, relief="sunken")
        mine_frame.pack(side="left")
        self.mine_label = tk.Label(
            mine_frame, font=("Consolas", 22, "bold"),
            fg=self.TIMER_FG, bg=self.TIMER_BG, width=3, padx=2,
        )
        self.mine_label.pack()

        btn_frame = tk.Frame(inner, bg=self.HEADER_BG)
        btn_frame.pack(side="left", expand=True)

        self.restart_btn = tk.Button(
            btn_frame, text="🙂", font=("Segoe UI Emoji", 20),
            width=2, height=1, bd=1,
            bg=self.LIGHT_BLUE, activebackground=self.VERY_LIGHT_BLUE,
            fg=self.DARK_BLUE,
            highlightthickness=2, highlightbackground=self.LIGHT_BLUE,
            command=self._new_game,
        )
        self.restart_btn.pack()

        timer_frame = tk.Frame(inner, bg=self.TIMER_BG, bd=2, relief="sunken")
        timer_frame.pack(side="right")
        self.timer_label = tk.Label(
            timer_frame, font=("Consolas", 22, "bold"),
            fg=self.TIMER_FG, bg=self.TIMER_BG, width=3, padx=2,
        )
        self.timer_label.pack()

    def _build_grid(self):
        self.grid_frame = tk.Frame(self.root, bg=self.GRID_BG, bd=3, relief="sunken")
        self.grid_frame.pack(fill="both", expand=True, padx=6, pady=(0, 6))

    def _create_cells(self):
        for widget in self.grid_frame.winfo_children():
            widget.destroy()

        self.buttons = [[None] * self.cols for _ in range(self.rows)]

        for r in range(self.rows):
            for c in range(self.cols):
                btn = tk.Button(
                    self.grid_frame, width=2,
                    font=("Consolas", 9, "bold"),
                    relief="raised", bd=2, padx=0, pady=0,
                    bg=self.CELL_UNREVEALED, activebackground=self.LIGHT_BLUE,
                    highlightbackground=self.CELL_BORDER_DARK,
                )
                btn.grid(row=r, column=c, sticky="nsew")
                btn.bind("<Button-1>", lambda e, row=r, col=c: self._on_left_click(row, col))
                btn.bind("<Button-3>", lambda e, row=r, col=c: self._on_right_click(row, col))
                btn.bind("<Button-2>", lambda e, row=r, col=c: self._chord_click(row, col))
                btn.bind("<ButtonRelease-1>", lambda e, row=r, col=c: self._on_left_release(row, col))
                self.buttons[r][c] = btn

        for r in range(self.rows):
            self.grid_frame.rowconfigure(r, weight=1)
        for c in range(self.cols):
            self.grid_frame.columnconfigure(c, weight=1)

    # ─── Game Logic ──────────────────────────────────────────────

    def _new_game(self):
        if self.timer_id is not None:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None

        diff = self.DIFFICULTIES[self.diff_key]
        self.rows = diff["rows"]
        self.cols = diff["cols"]
        self.num_mines = diff["mines"]

        self.state = GameState.READY
        self.start_time = None
        self.flag_count = 0
        self.revealed_count = 0

        self.board = [[0] * self.cols for _ in range(self.rows)]
        self.revealed = [[False] * self.cols for _ in range(self.rows)]
        self.flags = [[False] * self.cols for _ in range(self.rows)]
        self.mine_positions = []

        self.restart_btn.config(text="🙂")
        self.mine_label.config(text=f"{self.num_mines:03d}")
        self.timer_label.config(text="000")

        self._create_cells()
        self._center_window()

    def _set_difficulty(self, key: str):
        self.diff_key = key
        self._new_game()

    def _center_window(self):
        w = self.cols * self.CELL_SIZE + 18
        h = self.rows * self.CELL_SIZE + self.HEADER_HEIGHT + 12
        self._center_toplevel(self.root, w, h)

    def _place_mines(self, safe_r: int, safe_c: int):
        safe_set = set(self._neighbors(safe_r, safe_c))
        safe_set.add((safe_r, safe_c))

        positions = [
            (r, c) for r in range(self.rows) for c in range(self.cols)
            if (r, c) not in safe_set
        ]
        random.shuffle(positions)
        positions = positions[:self.num_mines]

        for r, c in positions:
            self.board[r][c] = 9
            self.mine_positions.append((r, c))

        for r, c in positions:
            for nr, nc in self._neighbors(r, c):
                if self.board[nr][nc] != 9:
                    self.board[nr][nc] += 1

    def _on_left_click(self, r: int, c: int):
        if self.state in (GameState.WON, GameState.LOST):
            return
        if self.flags[r][c]:
            return

        if self.state == GameState.READY:
            self._place_mines(r, c)
            self.state = GameState.PLAYING
            self._start_timer()

        self._reveal(r, c)
        self._check_win()

    def _on_left_release(self, r: int, c: int):
        if self.state in (GameState.WON, GameState.LOST):
            return
        if not self.revealed[r][c] or self.board[r][c] == 0:
            return

        adj_flags = sum(1 for nr, nc in self._neighbors(r, c) if self.flags[nr][nc])
        if adj_flags == self.board[r][c]:
            self._chord_reveal(r, c)

    def _chord_click(self, r: int, c: int):
        """中键 chord：仅在旗帜数匹配时展开。"""
        if self.state in (GameState.WON, GameState.LOST):
            return
        if not self.revealed[r][c]:
            return
        adj_flags = sum(1 for nr, nc in self._neighbors(r, c) if self.flags[nr][nc])
        if adj_flags == self.board[r][c]:
            self._chord_reveal(r, c)

    def _reveal(self, r: int, c: int):
        """揭开格子，使用迭代栈实现泛洪填充以避免递归溢出。"""
        stack = [(r, c)]
        while stack:
            r, c = stack.pop()
            if self.revealed[r][c] or self.flags[r][c]:
                continue

            self.revealed[r][c] = True
            self.revealed_count += 1
            btn = self.buttons[r][c]
            val = self.board[r][c]

            if val == 9:
                self._game_over(r, c)
                return

            btn.config(
                relief="sunken", bg=self.CELL_REVEALED,
                activebackground=self.CELL_REVEALED,
                disabledforeground="black", state="disabled",
            )

            if val > 0:
                btn.config(text=str(val), fg=self.COLORS.get(val, "black"))
            else:
                for nr, nc in self._neighbors(r, c):
                    stack.append((nr, nc))

    def _chord_reveal(self, r: int, c: int):
        for nr, nc in self._neighbors(r, c):
            self._reveal(nr, nc)

    def _on_right_click(self, r: int, c: int):
        if self.state in (GameState.WON, GameState.LOST):
            return
        if self.revealed[r][c]:
            return

        btn = self.buttons[r][c]
        self.flags[r][c] = not self.flags[r][c]

        if self.flags[r][c]:
            btn.config(text="🚩", font=("Segoe UI Emoji", 12), fg="white", bg=self.FLAG_BG)
            self.flag_count += 1
        else:
            btn.config(text="", bg=self.CELL_UNREVEALED)
            self.flag_count -= 1

        self.mine_label.config(text=f"{self.num_mines - self.flag_count:03d}")

    def _game_over(self, r: int, c: int):
        self.state = GameState.LOST
        self._stop_timer()

        for mr, mc in self.mine_positions:
            if not self.flags[mr][mc]:
                btn = self.buttons[mr][mc]
                if mr == r and mc == c:
                    btn.config(text="💥", font=("Segoe UI Emoji", 12),
                               relief="sunken", bg=self.MINE_BG, state="disabled")
                else:
                    btn.config(text="💣", font=("Segoe UI Emoji", 12),
                               relief="sunken", bg=self.CELL_REVEALED,
                               disabledforeground="black", state="disabled")

        for fr, fc in self.mine_positions:
            if self.flags[fr][fc] and self.board[fr][fc] != 9:
                self.buttons[fr][fc].config(
                    text="❌", font=("Segoe UI Emoji", 10), bg=self.FLAG_BG
                )

        self.restart_btn.config(text="😵")
        messagebox.showinfo("游戏结束", "💥 你踩到地雷了！")

    def _check_win(self):
        if self.revealed_count == self.rows * self.cols - self.num_mines:
            self.state = GameState.WON
            self._stop_timer()
            for mr, mc in self.mine_positions:
                if not self.flags[mr][mc]:
                    self.buttons[mr][mc].config(
                        text="🚩", font=("Segoe UI Emoji", 12), bg=self.FLAG_BG
                    )
                    self.flags[mr][mc] = True
                    self.flag_count += 1
            self.mine_label.config(text="000")
            self.restart_btn.config(text="😎")
            messagebox.showinfo("恭喜", "🎉 你赢了！")

    # ─── Timer ───────────────────────────────────────────────────

    def _start_timer(self):
        self.start_time = time.time()
        self._tick()

    def _stop_timer(self):
        if self.timer_id is not None:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None

    def _tick(self):
        if self.state != GameState.PLAYING:
            return
        elapsed = int(time.time() - self.start_time)
        self.timer_label.config(text=f"{min(elapsed, 999):03d}")
        self.timer_id = self.root.after(1000, self._tick)

    # ─── About & Image Preview ───────────────────────────────────

    def _show_about(self):
        about = tk.Toplevel(self.root)
        about.title("关于")
        about.configure(bg=self.WINDOW_BG)
        about.resizable(False, False)
        self._center_toplevel(about, 360, 300)

        tk.Label(about, text="🔷 扫雷", font=("微软雅黑", 18, "bold"),
                 fg=self.DARK_BLUE, bg=self.WINDOW_BG).pack(pady=(20, 5))
        tk.Label(about, text="v1.0 · 飞书蓝主题", font=("微软雅黑", 10),
                 fg=self.PRIMARY_BLUE, bg=self.WINDOW_BG).pack()

        if self.icon_img:
            try:
                small = self.icon_img.subsample(6, 6)
                tk.Label(about, image=small, bg=self.WINDOW_BG).pack(pady=10)
            except Exception:
                pass

        tk.Label(about, text="Python + tkinter 制作\n经典扫雷游戏 · 蓝色主题配色",
                 font=("微软雅黑", 9), fg="#555", bg=self.WINDOW_BG,
                 justify="center").pack(pady=5)

        self._make_primary_btn(about, "确定", about.destroy)

    def _show_image_preview(self):
        if not self.icon_img:
            messagebox.showinfo("提示", "未找到配图文件")
            return

        preview = tk.Toplevel(self.root)
        preview.title("扫雷配图")
        preview.configure(bg=self.WINDOW_BG)
        preview.resizable(False, False)
        self._center_toplevel(preview, 440, 360)

        try:
            scale = max(1, self.icon_img.width() // 400)
            small = self.icon_img.subsample(scale, scale)
            lbl = tk.Label(preview, image=small, bg=self.WINDOW_BG)
            lbl.image = small
            lbl.pack(padx=10, pady=(10, 0))
        except Exception:
            pass

        tk.Label(preview, text="配图 · 飞书蓝主题", font=("微软雅黑", 10),
                 fg=self.DARK_BLUE, bg=self.WINDOW_BG).pack(pady=(5, 10))

        self._make_primary_btn(preview, "关闭", preview.destroy)


if __name__ == "__main__":
    root = tk.Tk()
    Minesweeper(root)
