import tkinter as tk
from tkinter import messagebox
import threading
import time

try:
    from plyer import notification
except ImportError:
    notification = None


class PomodoroTimer:
    # 赛博朋克配色
    BG = "#0a0e17"
    BG2 = "#111827"
    NEON_CYAN = "#00f0ff"
    NEON_MAGENTA = "#ff00aa"
    NEON_GREEN = "#00ff66"
    NEON_PURPLE = "#aa00ff"
    DIM_CYAN = "#003344"
    DIM_MAGENTA = "#330022"
    TEXT_DIM = "#445566"
    TEXT_BRIGHT = "#c8d6e5"

    COLORS = {
        "work": {"main": NEON_CYAN, "dim": DIM_CYAN, "label": "WORK"},
        "break": {"main": NEON_GREEN, "dim": "#003322", "label": "BREAK"},
        "long_break": {"main": NEON_MAGENTA, "dim": DIM_MAGENTA, "label": "LONG BREAK"},
    }

    def __init__(self, root):
        self.root = root
        self.root.title("Pomodoro // CYBER")
        self.root.overrideredirect(True)  # 无边框
        self.root.attributes("-topmost", True)

        # 窗口拖拽
        self.drag_x = 0
        self.drag_y = 0

        # 计时参数
        self.work_min = 25
        self.break_min = 5
        self.long_break_min = 15
        self.sessions_before_long_break = 4

        self.mode = "work"
        self.remaining = self.work_min * 60
        self.running = False
        self.paused = False
        self.session_count = 0

        # 脉搏动画
        self.pulse = 0
        self.pulse_dir = 1

        # 构建UI
        self.setup_ui()
        self.update_display()
        self.animate_pulse()

        # 窗口居中
        self.root.update_idletasks()
        w, h = 340, 420
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def setup_ui(self):
        # 主画布
        self.cv = tk.Canvas(self.root, width=340, height=420,
                            bg=self.BG, highlightthickness=0)
        self.cv.pack()

        # 背景
        self.cv.create_rectangle(0, 0, 340, 420, fill=self.BG, width=0)

        # 装饰网格线
        for i in range(0, 340, 20):
            self.cv.create_line(i, 0, i, 420, fill="#0d1520", width=1)
        for i in range(0, 420, 20):
            self.cv.create_line(0, i, 340, i, fill="#0d1520", width=1)

        # 外边框（发光效果 — 多层叠加）
        for offset, w in [(0, 2), (3, 1), (5, 1)]:
            self.cv.create_rectangle(
                2 - offset, 2 - offset,
                338 + offset, 418 + offset,
                outline=self.DIM_CYAN if offset else self.NEON_CYAN,
                width=w, tags="border"
            )

        # 顶部装饰条
        self.cv.create_line(10, 20, 330, 20, fill=self.NEON_CYAN, width=1, tags="topline")
        self.cv.create_line(10, 22, 330, 22, fill=self.DIM_CYAN, width=1)

        # 标题
        self.cv.create_text(170, 14, text="// POMODORO",
                            fill=self.TEXT_DIM, font=("Consolas", 8, "bold"),
                            anchor="center")

        # 关闭按钮 (X)
        self.close_btn = self.cv.create_text(322, 14, text="✕",
                                             fill=self.TEXT_DIM,
                                             font=("Arial", 10),
                                             anchor="center",
                                             tags="close")
        self.cv.tag_bind("close", "<Button-1>", lambda e: self.root.destroy())
        self.cv.tag_bind("close", "<Enter>",
                         lambda e: self.cv.itemconfig("close", fill="#ff0044"))
        self.cv.tag_bind("close", "<Leave>",
                         lambda e: self.cv.itemconfig("close", fill=self.TEXT_DIM))

        # 模式标签
        self.mode_text = self.cv.create_text(170, 48,
                                             text="[ WORK ]",
                                             fill=self.NEON_CYAN,
                                             font=("Consolas", 11, "bold"),
                                             anchor="center",
                                             tags="mode")

        # Session计数
        self.session_text = self.cv.create_text(170, 68,
                                                text="SESSIONS: 0",
                                                fill=self.TEXT_DIM,
                                                font=("Consolas", 8),
                                                anchor="center")

        # 时间显示
        self.time_text = self.cv.create_text(170, 165,
                                             text="25:00",
                                             fill=self.NEON_CYAN,
                                             font=("Consolas", 64, "bold"),
                                             anchor="center",
                                             tags="time")

        # 时间底部发光
        self.time_glow = self.cv.create_text(170, 165,
                                             text="25:00",
                                             fill=self.DIM_CYAN,
                                             font=("Consolas", 64, "bold"),
                                             anchor="center",
                                             tags="timeglow")

        # 进度条背景
        px, py = 30, 210
        pw = 280
        self.cv.create_rectangle(px, py, px + pw, py + 8,
                                 fill=self.BG2, outline=self.TEXT_DIM, width=1)
        # 进度条填充
        self.progress_bar = self.cv.create_rectangle(px + 1, py + 1,
                                                     px + 1, py + 7,
                                                     fill=self.NEON_CYAN,
                                                     width=0,
                                                     tags="progress")
        self.progress_bg = (px, py, pw)

        # 按钮
        self.buttons = {}
        btn_data = [
            ("start", 60, 255, "▶ START"),
            ("reset", 170, 255, "↺ RESET"),
            ("skip", 280, 255, "⏭ SKIP"),
        ]
        for name, bx, by, label in btn_data:
            btn = self.cv.create_rectangle(bx - 40, by - 14, bx + 40, by + 14,
                                           outline=self.NEON_CYAN,
                                           fill=self.BG,
                                           width=1,
                                           tags=f"btn_{name}")
            txt = self.cv.create_text(bx, by, text=label,
                                      fill=self.NEON_CYAN,
                                      font=("Consolas", 9, "bold"),
                                      anchor="center",
                                      tags=f"txt_{name}")
            self.buttons[name] = {"btn": btn, "txt": txt, "x": bx, "y": by}
            self.cv.tag_bind(f"btn_{name}", "<Button-1>",
                             lambda e, n=name: self.handle_btn(n))
            self.cv.tag_bind(f"txt_{name}", "<Button-1>",
                             lambda e, n=name: self.handle_btn(n))
            self.cv.tag_bind(f"btn_{name}", "<Enter>",
                             lambda e, n=name: self.btn_hover(n, True))
            self.cv.tag_bind(f"txt_{name}", "<Enter>",
                             lambda e, n=name: self.btn_hover(n, True))
            self.cv.tag_bind(f"btn_{name}", "<Leave>",
                             lambda e, n=name: self.btn_hover(n, False))
            self.cv.tag_bind(f"txt_{name}", "<Leave>",
                             lambda e, n=name: self.btn_hover(n, False))

        # 设置区域
        sy = 300
        self.cv.create_line(20, sy - 5, 320, sy - 5, fill=self.BG2, width=1)

        # 输入框
        self.entries = {}
        settings = [
            ("work_spin", "WORK", self.work_min, 50),
            ("break_spin", "BREAK", self.break_min, 150),
            ("long_spin", "LONG", self.long_break_min, 250),
        ]
        for name, label, val, ex in settings:
            self.cv.create_text(ex, sy + 6, text=label,
                                fill=self.TEXT_DIM,
                                font=("Consolas", 7, "bold"),
                                anchor="center")
            e = tk.Entry(self.root, width=3,
                         bg=self.BG2, fg=self.TEXT_BRIGHT,
                         insertbackground=self.NEON_CYAN,
                         relief="flat", bd=0,
                         font=("Consolas", 12, "bold"),
                         justify="center",
                         highlightthickness=1,
                         highlightbackground=self.TEXT_DIM,
                         highlightcolor=self.NEON_CYAN)
            e.insert(0, str(val))
            e.place(x=ex - 18, y=sy + 16, width=36, height=26)
            e.bind("<FocusOut>", self.update_settings)
            e.bind("<Return>", self.update_settings)
            self.entries[name] = e

        # 设置标签
        self.cv.create_text(170, sy + 56,
                            text=f"LONG BREAK EVERY {self.sessions_before_long_break} SESSIONS",
                            fill=self.TEXT_DIM,
                            font=("Consolas", 7))

        # 窗口拖拽
        self.cv.tag_bind("mode", "<Button-1>", self.start_drag)
        self.cv.tag_bind("mode", "<B1-Motion>", self.do_drag)
        self.cv.tag_bind("mode", "<ButtonRelease-1>", self.stop_drag)

    # ---- 拖拽 ----
    def start_drag(self, event):
        self.drag_x = event.x
        self.drag_y = event.y

    def do_drag(self, event):
        x = self.root.winfo_x() + event.x - self.drag_x
        y = self.root.winfo_y() + event.y - self.drag_y
        self.root.geometry(f"+{x}+{y}")

    def stop_drag(self, event):
        pass

    # ---- 按钮交互 ----
    def handle_btn(self, name):
        {"start": self.toggle, "reset": self.reset, "skip": self.skip}[name]()

    def btn_hover(self, name, enter):
        color = self.COLORS[self.mode]["main"]
        if enter:
            self.cv.itemconfig(self.buttons[name]["btn"],
                               fill=self.BG, outline=color)
            self.cv.itemconfig(self.buttons[name]["txt"], fill=color)
        else:
            self.cv.itemconfig(self.buttons[name]["btn"],
                               fill=self.BG, outline=color)
            self.cv.itemconfig(self.buttons[name]["txt"], fill=color)

    # ---- 显示更新 ----
    def update_display(self):
        mins = self.remaining // 60
        secs = self.remaining % 60
        ts = f"{mins:02d}:{secs:02d}"
        color = self.COLORS[self.mode]["main"]
        dim = self.COLORS[self.mode]["dim"]

        self.cv.itemconfig(self.time_text, text=ts, fill=color)
        self.cv.itemconfig(self.time_glow, text=ts, fill=dim)

        # 模式标签
        label = self.COLORS[self.mode]["label"]
        self.cv.itemconfig(self.mode_text,
                           text=f"[ {label} ]",
                           fill=color)

        # Session
        self.cv.itemconfig(self.session_text,
                           text=f"SESSIONS: {self.session_count}")

        # 进度条
        total = {"work": self.work_min * 60,
                 "break": self.break_min * 60,
                 "long_break": self.long_break_min * 60}[self.mode]
        px, py, pw = self.progress_bg
        if total > 0:
            ratio = 1 - (self.remaining / total)
            w = max(2, int(pw * ratio))
            self.cv.coords(self.progress_bar, px + 1, py + 1, px + w, py + 7)
            self.cv.itemconfig(self.progress_bar, fill=color)

        # 边框颜色
        self.cv.itemconfig("border", outline=color)
        self.cv.itemconfig("topline", fill=color)

        # 按钮边框颜色
        for name in self.buttons:
            self.cv.itemconfig(self.buttons[name]["btn"], outline=color)
            self.cv.itemconfig(self.buttons[name]["txt"], fill=color)

        # 更新按钮文字
        if self.running and not self.paused:
            self.cv.itemconfig(self.buttons["start"]["txt"], text="⏸ PAUSE")
        elif self.running and self.paused:
            self.cv.itemconfig(self.buttons["start"]["txt"], text="▶ RESUME")
        else:
            self.cv.itemconfig(self.buttons["start"]["txt"], text="▶ START")

    # ---- 脉搏动画 ----
    def animate_pulse(self):
        if self.running and not self.paused:
            self.pulse += self.pulse_dir * 0.04
            if self.pulse > 1 or self.pulse < 0:
                self.pulse_dir *= -1
                self.pulse = max(0, min(1, self.pulse))

            # 脉冲呼吸：在亮色和暗色之间切换
            glow = self.DIM_CYAN if self.pulse < 0.5 else self.BG2
            self.cv.itemconfig("timeglow", fill=glow)

        self.root.after(50, self.animate_pulse)

    @staticmethod
    def _hex_to_rgb(h):
        h = h.lstrip("#")[:6]
        return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

    # ---- 计时逻辑 ----
    def toggle(self):
        if not self.running:
            self.running = True
            self.paused = False
            self._disable_settings(True)
            threading.Thread(target=self._countdown, daemon=True).start()
        elif self.paused:
            self.paused = False
        else:
            self.paused = True
        self.update_display()

    def _countdown(self):
        while self.running and self.remaining > 0:
            if not self.paused:
                time.sleep(1)
                self.remaining -= 1
                self.root.after(0, self.update_display)
            else:
                time.sleep(0.1)

        if self.running and self.remaining <= 0:
            self.root.after(0, self._on_complete)

    def _on_complete(self):
        self.running = False

        if self.mode == "work":
            self.session_count += 1
            if self.session_count % self.sessions_before_long_break == 0:
                self.mode = "long_break"
                self.remaining = self.long_break_min * 60
            else:
                self.mode = "break"
                self.remaining = self.break_min * 60
            self._notify("WORK COMPLETE", f"Session {self.session_count} done! Time for {self.mode.replace('_', ' ')}.")
        else:
            self.mode = "work"
            self.remaining = self.work_min * 60
            self._notify("BREAK OVER", "Back to work, choom!")

        self._disable_settings(False)
        self.update_display()

    def _notify(self, title, message):
        if notification:
            try:
                notification.notify(title=title, message=message, timeout=5)
            except Exception:
                pass
        # 弹窗
        was_top = self.root.attributes("-topmost")
        self.root.attributes("-topmost", False)
        # 闪烁窗口吸引注意
        self._flash_window()
        messagebox.showinfo(title, message)
        self.root.attributes("-topmost", was_top)

    def _flash_window(self):
        """任务栏闪烁"""
        self.root.iconify()
        self.root.deiconify()

    def reset(self):
        self.running = False
        self.paused = False
        total = {"work": self.work_min * 60,
                 "break": self.break_min * 60,
                 "long_break": self.long_break_min * 60}[self.mode]
        self.remaining = total
        self._disable_settings(False)
        self.update_display()

    def skip(self):
        if self.running:
            self.running = False
            self.remaining = 1
            self._disable_settings(False)

    def update_settings(self, event=None):
        try:
            self.work_min = max(1, int(self.entries["work_spin"].get()))
            self.break_min = max(1, int(self.entries["break_spin"].get()))
            self.long_break_min = max(1, int(self.entries["long_spin"].get()))
        except ValueError:
            pass

        if not self.running:
            total = {"work": self.work_min * 60,
                     "break": self.break_min * 60,
                     "long_break": self.long_break_min * 60}[self.mode]
            self.remaining = total
            self.update_display()

    def _disable_settings(self, disabled):
        state = "disabled" if disabled else "normal"
        bg = "#1a1a2e" if disabled else self.BG2
        for e in self.entries.values():
            e.config(state=state, bg=bg)


if __name__ == "__main__":
    root = tk.Tk()
    app = PomodoroTimer(root)
    root.mainloop()
