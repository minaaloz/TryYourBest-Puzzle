"""
TryYourBest - 15 levels. 15 secrets. One way forward.
Visual Programming project (Tkinter, tek dosya, sadece standart kutuphane)

Calistirmak icin:   python TryYourBest.py
Ilerleme 'progress.json' dosyasina, Level 7 dosyalari 'archive' klasorune
bu dosyanin yanina kaydedilir.
"""

import calendar
import datetime
import json
import os
import random
import time
import tkinter as tk
import webbrowser
from tkinter import messagebox

# ----------------------------------------------------------------------------
# Genel ayarlar
# ----------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAVE_FILE = os.path.join(BASE_DIR, "progress.json")
ARCHIVE_DIR = os.path.join(BASE_DIR, "archive")

BLACK = "#0d0d0d"
DARK_GRAY = "#1c1c1c"
GRAY = "#777777"
OFFWHITE = "#e8e6e1"
WHITE = "#ffffff"
RED = "#d62828"

FONT = "Consolas"
TOTAL_LEVELS = 15
MAX_HINTS = 2
WINDOW_SIZE = "720x520"


# ----------------------------------------------------------------------------
# Oyun durumu ve kayit sistemi
# ----------------------------------------------------------------------------
class GameManager:
    def __init__(self):
        self.current_level = 1
        self.completed_levels = []
        self.hints_used = {}
        self.load_progress()

    def load_progress(self):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.current_level = int(data.get("current_level", 1))
            self.completed_levels = [int(x) for x in data.get("completed_levels", [])]
            self.hints_used = {int(k): int(v) for k, v in data.get("hints_used", {}).items()}
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            # Dosya yok ya da bozuk: sifirdan basla, uygulama cokmesin.
            self.current_level = 1
            self.completed_levels = []
            self.hints_used = {}

    def save_progress(self):
        data = {
            "current_level": self.current_level,
            "completed_levels": self.completed_levels,
            "hints_used": {str(k): v for k, v in self.hints_used.items()},
        }
        try:
            with open(SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4)
        except OSError:
            pass

    def complete_level(self, level):
        if level not in self.completed_levels:
            self.completed_levels.append(level)
        self.current_level = max(self.current_level, level + 1)
        self.save_progress()

    def reset(self):
        self.current_level = 1
        self.completed_levels = []
        self.hints_used = {}
        self.save_progress()

    @property
    def finished(self):
        return self.current_level > TOTAL_LEVELS


# ----------------------------------------------------------------------------
# Yardimci: ortak buton
# ----------------------------------------------------------------------------
def make_button(parent, text, command, bg=DARK_GRAY, fg=OFFWHITE, width=None, state="normal"):
    btn = tk.Button(
        parent, text=text, command=command, bg=bg, fg=fg,
        activebackground=GRAY, activeforeground=WHITE,
        disabledforeground=GRAY, relief="flat", bd=0,
        font=(FONT, 11), padx=14, pady=6, cursor="hand2", state=state,
    )
    if width:
        btn.config(width=width)
    return btn


# ----------------------------------------------------------------------------
# Level taban sinifi (ortak arayuz: baslik, ipucu, mesaj, giris alani)
# ----------------------------------------------------------------------------
class Level(tk.Frame):
    number = 0
    hints = ("", "")
    bg = BLACK
    fg = OFFWHITE
    muted = GRAY
    accent = RED
    success = ""
    has_search = False  # True ise footer'a Google butonu eklenir

    def __init__(self, app):
        super().__init__(app.container, bg=self.bg)
        self.app = app
        self.solved = False

        tk.Label(self, text=f"LEVEL {self.number:02d}", bg=self.bg, fg=self.muted,
                 font=(FONT, 10)).pack(anchor="w", padx=16, pady=(12, 0))

        # Footer once pack edilir ki pencere kuculunce kaybolmasin
        self.footer = tk.Frame(self, bg=self.bg)
        self.footer.pack(side="bottom", fill="x", padx=16, pady=10)
        self.hint_label = tk.Label(self.footer, text="", bg=self.bg, fg=self.muted,
                                   font=(FONT, 10), justify="left", wraplength=640)
        self.hint_label.pack(anchor="w")
        row = tk.Frame(self.footer, bg=self.bg)
        row.pack(fill="x", pady=(6, 0))
        self.hint_btn = make_button(row, "Hint", self.show_hint)
        self.hint_btn.pack(side="left")
        if self.has_search:
            make_button(row, "Search Google", self.open_google).pack(side="left", padx=(8, 0))
        self.message = tk.Label(row, text="", bg=self.bg, fg=self.accent, font=(FONT, 11))
        self.message.pack(side="left", padx=14)
        make_button(row, "Menu", self.app.show_menu).pack(side="right")

        self.body = tk.Frame(self, bg=self.bg)
        self.body.pack(fill="both", expand=True)

        self.build()
        self.refresh_hints()

    # -- alt siniflar ezer -------------------------------------------------
    def build(self):
        raise NotImplementedError

    # -- ipucu sistemi -----------------------------------------------------
    def show_hint(self):
        used = self.app.game.hints_used.get(self.number, 0)
        if used < MAX_HINTS:
            self.app.game.hints_used[self.number] = used + 1
            self.app.game.save_progress()
        self.refresh_hints()

    def refresh_hints(self):
        used = self.app.game.hints_used.get(self.number, 0)
        text = "\n".join(f'Hint {i + 1}: "{self.hints[i]}"' for i in range(used))
        self.hint_label.config(text=text)
        left = MAX_HINTS - used
        if left > 0:
            self.hint_btn.config(text=f"Hint ({left} left)", state="normal")
        else:
            self.hint_btn.config(text="No hints left", state="disabled")

    def open_google(self):
        try:
            webbrowser.open("https://www.google.com")
        except Exception:
            self.flash("Could not open the browser.")

    # -- geri bildirim -----------------------------------------------------
    def flash(self, text, ms=1500):
        self.message.config(text=text)

        def clear():
            if self.winfo_exists():
                self.message.config(text="")

        self.after(ms, clear)

    def solve(self):
        if self.solved:
            return
        self.solved = True
        self.app.level_complete(self.number, self.success)

    # -- ortak giris alani -------------------------------------------------
    @staticmethod
    def normalize(text):
        return " ".join(text.upper().split())

    def add_entry(self, parent, expected, width=26, show_prompt=True):
        box = tk.Frame(parent, bg=self.bg)
        var = tk.StringVar()
        entry = tk.Entry(box, textvariable=var, width=width, justify="center",
                         font=(FONT, 16), bg=DARK_GRAY if self.bg == BLACK else "#f0f0f0",
                         fg=self.fg, insertbackground=self.fg, relief="flat")
        entry.pack(pady=(0, 8), ipady=6)
        make_button(box, "Submit", lambda: self.check_entry(var, expected)).pack()
        entry.bind("<Return>", lambda e: self.check_entry(var, expected))
        box.entry = entry
        return box

    def check_entry(self, var, expected):
        if self.normalize(var.get()) == self.normalize(expected):
            self.solve()
        else:
            var.set("")
            self.flash("Wrong answer. Try again.")


# ----------------------------------------------------------------------------
# LEVEL 1 - The Beginning (gorsel gozlem)
# ----------------------------------------------------------------------------
class Level01(Level):
    number = 1
    bg = WHITE
    fg = BLACK
    muted = "#999999"
    hints = ("Are you sure nothing is here?", "Look beyond the center.")
    success = "You noticed."

    def build(self):
        self.canvas = tk.Canvas(self.body, bg=WHITE, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self.draw())
        self.canvas.bind("<Button-1>", self.on_click)
        self.dot = (0, 0)

    def draw(self):
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        c.create_text(w / 2, h / 2, text="NOTHING IS HERE.", fill=BLACK,
                      font=(FONT, 34, "bold"))
        self.dot = (w - 16, h - 16)
        x, y = self.dot
        c.create_oval(x - 3, y - 3, x + 3, y + 3, fill=RED, outline=RED)

    def on_click(self, event):
        x, y = self.dot
        if (event.x - x) ** 2 + (event.y - y) ** 2 <= 10 ** 2:
            self.solve()
        else:
            self.flash("Nothing.")


# ----------------------------------------------------------------------------
# LEVEL 2 - One of a Kind (oruntu tanima)
# ----------------------------------------------------------------------------
class Level02(Level):
    number = 2
    hints = ("They look almost identical.", "Check their shapes, not their positions.")
    success = "Difference is everywhere."
    ROWS, COLS = 4, 5

    def build(self):
        tk.Label(self.body, text="One of them is not like the others.", bg=self.bg, fg=self.muted,
                 font=(FONT, 11)).pack(pady=(30, 10))
        grid = tk.Frame(self.body, bg=self.bg)
        grid.pack(pady=10)
        odd = random.randrange(self.ROWS * self.COLS)
        for i in range(self.ROWS * self.COLS):
            letter = "Q" if i == odd else "O"
            cmd = self.solve if letter == "Q" else (lambda: self.flash("Not that one."))
            b = tk.Button(grid, text=letter, command=cmd, width=3, bg=BLACK, fg=OFFWHITE,
                          activebackground=DARK_GRAY, activeforeground=WHITE, relief="flat",
                          bd=0, font=(FONT, 26, "bold"), cursor="hand2")
            b.grid(row=i // self.COLS, column=i % self.COLS, padx=4, pady=4)


# ----------------------------------------------------------------------------
# LEVEL 3 - Read Between the Lines (metin analizi) -> LOOK
# ----------------------------------------------------------------------------
class Level03(Level):
    number = 3
    hints = ("The beginning matters.", "Read vertically.")
    success = "Words have patterns."
    LINES = (
        "Lights stay on in empty rooms.",
        "Open doors are rarely noticed.",
        "Often the answer is in plain sight.",
        "Keep reading until the end.",
    )

    def build(self):
        box = tk.Frame(self.body, bg=self.bg)
        box.pack(pady=(40, 20))
        for line in self.LINES:
            tk.Label(box, text=line, bg=self.bg, fg=self.fg, font=(FONT, 17)).pack(anchor="w", pady=3)
        form = self.add_entry(self.body, "LOOK")
        form.pack(pady=10)
        form.entry.focus_set()


# ----------------------------------------------------------------------------
# LEVEL 4 - Knock Twice (klavye etkilesimi)
# ----------------------------------------------------------------------------
class Level04(Level):
    number = 4
    hints = ("You don't need the mouse.", "What sound do you make on a door?")
    success = "Someone heard you."
    WINDOW = 0.8  # iki vurus arasi maksimum sure (sn)

    def build(self):
        self.last_press = 0.0
        tk.Label(self.body, text="Some doors require more than a key.", bg=self.bg, fg=self.fg,
                 font=(FONT, 16)).pack(pady=(30, 10))
        self.door = tk.Canvas(self.body, width=120, height=190, bg=self.bg, highlightthickness=0)
        self.door.pack(pady=10)
        self.door_rect = self.door.create_rectangle(10, 10, 110, 185, outline=OFFWHITE, width=3)
        self.door.create_oval(86, 100, 98, 112, outline=OFFWHITE, width=2)
        tk.Label(self.body, text="Knock. Knock.", bg=self.bg, fg=self.muted,
                 font=(FONT, 10)).pack(pady=6)
        self.app.bind("<space>", self.on_space)

    def on_space(self, event):
        now = time.time()
        self.door.itemconfig(self.door_rect, outline=RED)
        self.after(120, lambda: self.door.winfo_exists() and
                   self.door.itemconfig(self.door_rect, outline=OFFWHITE))
        if now - self.last_press <= self.WINDOW:
            self.last_press = 0.0
            self.solve()
        else:
            self.last_press = now


# ----------------------------------------------------------------------------
# LEVEL 5 - Don't Touch Anything (mouse hover)
# ----------------------------------------------------------------------------
class Level05(Level):
    number = 5
    hints = ("Your cursor can do more than click.", "Move slowly over the letters.")
    success = "Touch was never necessary."
    WORD = "NOTHING"

    def build(self):
        tk.Label(self.body, text="Touch nothing.", bg=self.bg, fg=self.muted,
                 font=(FONT, 12)).pack(pady=(30, 0))
        grid = tk.Frame(self.body, bg=self.bg)
        grid.pack(pady=20)
        for col, ch in enumerate(self.WORD):
            top = tk.Label(grid, text=ch, bg=self.bg, fg=OFFWHITE, font=(FONT, 52, "bold"), width=2)
            top.grid(row=0, column=col)
            under = tk.Label(grid, text=" ", bg=self.bg, fg=RED, font=(FONT, 22, "bold"))
            under.grid(row=1, column=col)
            top.bind("<Button-1>", lambda e: None)  # tiklamak hicbir sey yapmaz
            if ch == "I":
                top.bind("<Enter>", lambda e, t=top, u=under: self.reveal(t, u, True))
                top.bind("<Leave>", lambda e, t=top, u=under: self.reveal(t, u, False))
        form = self.add_entry(self.body, "N", width=6)
        form.pack(pady=10)

    @staticmethod
    def reveal(top, under, show):
        top.config(fg=RED if show else OFFWHITE)
        under.config(text="N" if show else " ")


# ----------------------------------------------------------------------------
# LEVEL 6 - Shift (sifre cozme) -> BEHIND
# ----------------------------------------------------------------------------
class Level06(Level):
    number = 6
    hints = ("Letters can move.", "Try shifting everything one position backward.")
    success = "You know how to decode."

    @staticmethod
    def shift(text, k):
        out = []
        for ch in text:
            if ch.isalpha():
                out.append(chr((ord(ch.upper()) - 65 + k) % 26 + 65))
            else:
                out.append(ch)
        return "".join(out)

    def build(self):
        encoded = self.shift("BEHIND", 1)  # CFIJOE
        tk.Label(self.body, text=encoded, bg=self.bg, fg=OFFWHITE,
                 font=(FONT, 44, "bold")).pack(pady=(50, 8))
        tk.Label(self.body, text="Everything is one step ahead.", bg=self.bg, fg=self.muted,
                 font=(FONT, 13)).pack(pady=(0, 24))
        form = self.add_entry(self.body, "BEHIND")
        form.pack()
        form.entry.focus_set()


# ----------------------------------------------------------------------------
# LEVEL 7 - Forgotten Notes (dosya inceleme) -> THE
# ----------------------------------------------------------------------------
class Level07(Level):
    number = 7
    hints = ("Don't judge a file by its name.", "Open the file called nothing.")
    success = "Nothing is rarely nothing."
    FILES = {
        "important.txt": "Remember to water the plants.\nNothing else here.",
        "nothing.txt": "Not empty after all.\n\nThe answer is THE.",
        "old_record.txt": "Record deleted.\nNo further entries.",
    }

    def build(self):
        self.ensure_files()
        tk.Label(self.body,
                 text=("ARCHIVE NOTE #07\n\nI left the answer where\nnobody would look.\n\n"
                       "The file is not empty.\nThe name is misleading."),
                 bg=self.bg, fg=OFFWHITE, font=(FONT, 12), justify="left").pack(
                     side="left", anchor="n", padx=30, pady=30)

        right = tk.Frame(self.body, bg=self.bg)
        right.pack(side="left", fill="both", expand=True, padx=(0, 30), pady=30)
        self.listbox = tk.Listbox(right, height=3, bg=DARK_GRAY, fg=OFFWHITE, font=(FONT, 13),
                                  selectbackground=RED, selectforeground=WHITE,
                                  relief="flat", highlightthickness=0, exportselection=False)
        for name in sorted(os.listdir(ARCHIVE_DIR)):
            if name.endswith(".txt"):
                self.listbox.insert("end", name)
        self.listbox.pack(fill="x")
        self.listbox.bind("<<ListboxSelect>>", self.open_selected)

        self.viewer = tk.Text(right, height=5, bg=BLACK, fg=OFFWHITE, font=(FONT, 12),
                              relief="flat", highlightthickness=1, highlightbackground=GRAY,
                              state="disabled", wrap="word")
        self.viewer.pack(fill="x", pady=10)

        form = self.add_entry(right, "THE", width=14)
        form.pack(pady=4)

    def ensure_files(self):
        os.makedirs(ARCHIVE_DIR, exist_ok=True)
        for name, content in self.FILES.items():
            path = os.path.join(ARCHIVE_DIR, name)
            if not os.path.exists(path):
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)

    def open_selected(self, event):
        sel = self.listbox.curselection()
        if not sel:
            return
        name = self.listbox.get(sel[0])
        try:
            with open(os.path.join(ARCHIVE_DIR, name), "r", encoding="utf-8") as f:
                content = f.read()
        except OSError:
            content = "(could not open file)"
        self.viewer.config(state="normal")
        self.viewer.delete("1.0", "end")
        self.viewer.insert("end", content)
        self.viewer.config(state="disabled")


# ----------------------------------------------------------------------------
# LEVEL 8 - Order Matters (surukle-birak) -> SCREEN
# ----------------------------------------------------------------------------
class Level08(Level):
    number = 8
    hints = ("What do these numbers have in common?", "Start with the earliest.")
    success = "Order creates meaning."
    PITCH = 100
    X0 = 10
    DATA = [("13:30", "E"), ("08:15", "S"), ("18:45", "N"),
            ("11:05", "R"), ("16:20", "E"), ("09:40", "C")]  # kronolojik sirayla: SCREEN

    def build(self):
        tk.Label(self.body, text="Time never lies. Arrange the truth.", bg=self.bg, fg=self.fg,
                 font=(FONT, 15)).pack(pady=(30, 6))
        tk.Label(self.body, text="Drag the cards.", bg=self.bg, fg=self.muted,
                 font=(FONT, 10)).pack()

        self.board = tk.Frame(self.body, bg=self.bg, width=620, height=170)
        self.board.pack(pady=14)

        self.cards = []
        self.reveals = []
        for t, letter in self.DATA:
            card = tk.Label(self.board, text=t, bg=DARK_GRAY, fg=OFFWHITE, width=5,
                            font=(FONT, 16, "bold"), pady=26, cursor="fleur")
            card.time, card.letter = t, letter
            card.bind("<ButtonPress-1>", self.on_press)
            card.bind("<B1-Motion>", self.on_motion)
            card.bind("<ButtonRelease-1>", self.on_release)
            self.cards.append(card)
            self.reveals.append(tk.Label(self.board, text="", bg=self.bg, fg=RED,
                                         font=(FONT, 22, "bold")))
        self.order = list(self.cards)
        self.layout()

        self.form = self.add_entry(self.body, "SCREEN", width=14)  # dogru siralaninca gosterilir

    def layout(self):
        for i, card in enumerate(self.order):
            card.place(x=self.X0 + i * self.PITCH, y=10)
            self.reveals[i].place(x=self.X0 + i * self.PITCH + 30, y=110)

    def on_press(self, event):
        card = event.widget
        card._dx = event.x
        card.lift()

    def on_motion(self, event):
        card = event.widget
        card.place(x=card.winfo_x() + event.x - card._dx)

    def on_release(self, event):
        card = event.widget
        idx = round((card.winfo_x() - self.X0) / self.PITCH)
        idx = max(0, min(len(self.order) - 1, idx))
        self.order.remove(card)
        self.order.insert(idx, card)
        self.layout()
        self.check_order()

    def check_order(self):
        times = [c.time for c in self.order]
        if times == sorted(times):
            for lbl, card in zip(self.reveals, self.order):
                lbl.config(text=card.letter)
            self.form.pack(pady=6)
            self.form.entry.focus_set()
            self.flash("The back of each card speaks.")
        else:
            for lbl in self.reveals:
                lbl.config(text="")
            self.form.pack_forget()


# ----------------------------------------------------------------------------
# LEVEL 9 - Perspective (arayuz kesfi) -> NOW
# ----------------------------------------------------------------------------
class Level09(Level):
    number = 9
    hints = ("The interface has limitations.", "Try changing the size of your window.")
    success = "Perspective changes everything."

    def build(self):
        # Pencereyi dar baslangic boyutuna al ki gizli metin kesik gorunsun
        try:
            self.app.state("normal")
        except tk.TclError:
            pass
        self.app.geometry(WINDOW_SIZE)

        tk.Label(self.body, text="YOU CANNOT SEE EVERYTHING.", bg=self.bg, fg=OFFWHITE,
                 font=(FONT, 24, "bold")).pack(pady=(70, 20))
        form = self.add_entry(self.body, "NOW", width=14)
        form.pack()

        # Pencere genisleyene kadar govdeye siğmayan, yani kesilen metin
        self.cut_text = tk.Label(self.body, text="THE ANSWER IS NOW", bg=self.bg, fg=GRAY,
                                 font=(FONT, 14))
        self.cut_text.place(x=610, y=250)


# ----------------------------------------------------------------------------
# LEVEL 10 - The Last Attempt (meta puzzle)
# ----------------------------------------------------------------------------
class Level10(Level):
    number = 10
    hints = ("Think about the words you have found.", "Put them in the order you found them.")
    success = "The truth was always there."

    def build(self):
        tk.Label(self.body,
                 text="You have seen.\nYou have read.\nYou have searched.\n\n"
                      "But did you understand?\n\nPut everything together.",
                 bg=self.bg, fg=OFFWHITE, font=(FONT, 16), justify="center").pack(pady=(30, 18))
        form = self.add_entry(self.body, "LOOK BEHIND THE SCREEN NOW", width=34)
        form.pack()
        form.entry.focus_set()


# ----------------------------------------------------------------------------
# LEVEL 11 - Ahead of Its Time (takvim) -> bir gun geri
# ----------------------------------------------------------------------------
class Level11(Level):
    number = 11
    hints = ("Time moves forward. But does it always have to?", "Try yesterday.")
    success = "Time is relative."
    SELECTED = datetime.date(2026, 6, 24)
    TARGET = SELECTED - datetime.timedelta(days=1)  # 23 Haziran (finalde kullanilir)

    def build(self):
        tk.Label(self.body, text="Ahead of its time.\nYesterday is the answer.", bg=self.bg,
                 fg=self.fg, font=(FONT, 15), justify="center").pack(pady=(18, 8))
        tk.Label(self.body, text=self.SELECTED.strftime("%B %Y").upper(), bg=self.bg,
                 fg=self.muted, font=(FONT, 12)).pack()
        grid = tk.Frame(self.body, bg=self.bg)
        grid.pack(pady=8)
        for c, name in enumerate(("MO", "TU", "WE", "TH", "FR", "SA", "SU")):
            tk.Label(grid, text=name, bg=self.bg, fg=self.muted, font=(FONT, 10), width=4).grid(row=0, column=c)
        weeks = calendar.Calendar(0).monthdayscalendar(self.SELECTED.year, self.SELECTED.month)
        for r, week in enumerate(weeks, start=1):
            for c, day in enumerate(week):
                if day == 0:
                    continue
                d = datetime.date(self.SELECTED.year, self.SELECTED.month, day)
                selected = d == self.SELECTED
                tk.Button(grid, text=str(day), width=4, command=lambda d=d: self.pick(d),
                          bg=RED if selected else DARK_GRAY, fg=WHITE if selected else OFFWHITE,
                          activebackground=GRAY, relief="flat", bd=0, font=(FONT, 11),
                          cursor="hand2").grid(row=r, column=c, padx=2, pady=2)

    def pick(self, d):
        if d == self.TARGET:
            self.solve()
        else:
            self.flash("Not that day.")


# ----------------------------------------------------------------------------
# LEVEL 12 - Do You Want to Know a Secret? (kimlik dogrulama) -> the beatles / 1963
# ----------------------------------------------------------------------------
class Level12(Level):
    number = 12
    hints = ("The answer is in the name.", "Think about the year.")
    success = "Secrets have names."
    USERNAME = "THE BEATLES"
    PASSWORD = "1963"  # finalde de kullanilir
    has_search = True

    def build(self):
        bug = tk.Canvas(self.body, width=110, height=70, bg=self.bg, highlightthickness=0)
        bug.pack(pady=(14, 0))
        bug.create_oval(40, 22, 70, 62, fill=OFFWHITE, outline=OFFWHITE)       # govde
        bug.create_oval(47, 8, 63, 24, fill=OFFWHITE, outline=OFFWHITE)        # kafa
        bug.create_line(55, 22, 55, 62, fill=BLACK)
        for y in (30, 42, 54):                                                  # bacaklar
            bug.create_line(40, y, 26, y - 6, fill=OFFWHITE, width=2)
            bug.create_line(70, y, 84, y - 6, fill=OFFWHITE, width=2)
        bug.create_line(51, 9, 44, 1, fill=OFFWHITE, width=2)                  # antenler
        bug.create_line(59, 9, 66, 1, fill=OFFWHITE, width=2)

        tk.Label(self.body, text="DO YOU WANT TO KNOW A SECRET?", bg=self.bg, fg=self.fg,
                 font=(FONT, 17, "bold")).pack(pady=(6, 4))
        tk.Label(self.body, text="ACCESS TERMINAL\nIDENTIFICATION REQUIRED", bg=self.bg, fg=self.muted,
                 font=(FONT, 10), justify="center").pack(pady=(0, 10))

        form = tk.Frame(self.body, bg=self.bg)
        form.pack()
        self.user_var, self.pass_var = tk.StringVar(), tk.StringVar()
        for r, (label, var, show) in enumerate((("USERNAME", self.user_var, ""),
                                                ("PASSWORD", self.pass_var, "\u2022"))):
            tk.Label(form, text=label, bg=self.bg, fg=self.muted, font=(FONT, 10), width=10,
                     anchor="e").grid(row=r, column=0, padx=6, pady=4)
            e = tk.Entry(form, textvariable=var, show=show, width=22, font=(FONT, 13), bg=DARK_GRAY,
                         fg=self.fg, insertbackground=self.fg, relief="flat")
            e.grid(row=r, column=1, ipady=4)
            e.bind("<Return>", lambda ev: self.check())
        make_button(self.body, "ACCESS", self.check).pack(pady=12)

    def check(self):
        if (self.normalize(self.user_var.get()) == self.USERNAME
                and self.pass_var.get().strip() == self.PASSWORD):
            self.solve()
        else:
            self.pass_var.set("")
            self.flash("ACCESS DENIED.")


# ----------------------------------------------------------------------------
# LEVEL 13 - Draw Your Way Out (cizim / canvas) -> UNLOCK
# ----------------------------------------------------------------------------
class Level13(Level):
    number = 13
    hints = ("The dots are not decoration.", "Connect them in the right order.")
    success = "Some things must be drawn."
    # Bir anahtar siluetinin kosesi. Herhangi bir noktadan, iki yonden birinde
    # ardisik olarak birlestirilirse sekil tamamlanir (son cizgi otomatik kapanir).
    DOTS = [(80, 25), (140, 25), (160, 60), (340, 60), (340, 115), (310, 115), (310, 85),
            (280, 85), (280, 115), (250, 115), (250, 85), (160, 85), (140, 120), (80, 120), (60, 73)]
    HIT = 13

    def build(self):
        tk.Label(self.body, text="Some things can only be revealed by drawing them.", bg=self.bg,
                 fg=self.fg, font=(FONT, 13)).pack(pady=(14, 4))
        self.canvas = tk.Canvas(self.body, width=400, height=190, bg=self.bg, highlightthickness=0)
        self.canvas.pack()
        self.dot_ids = []
        for x, y in self.DOTS:
            self.dot_ids.append(self.canvas.create_oval(x - 4, y - 4, x + 4, y + 4,
                                                        fill=GRAY, outline=GRAY))
        self.seq = []        # ziyaret edilen nokta indeksleri
        self.direction = 0   # +1 / -1
        self.prev = None
        self.done = False
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_motion)
        self.canvas.bind("<ButtonRelease-1>", lambda e: self.canvas.delete("rubber"))
        make_button(self.body, "Reset", self.reset).pack(pady=4)
        self.form = self.add_entry(self.body, "UNLOCK", width=12)  # cizim bitince gosterilir

    # -- fare olaylari ------------------------------------------------------
    def on_press(self, event):
        self.prev = (event.x, event.y)
        self.touch(event.x, event.y)

    def on_motion(self, event):
        if self.done:
            return
        # Fare hizli giderse arada nokta atlanmasin: iki olay arasini orneklerle tara
        px, py = self.prev if self.prev else (event.x, event.y)
        dist = ((event.x - px) ** 2 + (event.y - py) ** 2) ** 0.5
        steps = max(1, int(dist // 4))
        for k in range(1, steps + 1):
            self.touch(px + (event.x - px) * k / steps, py + (event.y - py) * k / steps)
            if self.done:
                return
        self.prev = (event.x, event.y)
        self.canvas.delete("rubber")
        if self.seq:
            lx, ly = self.DOTS[self.seq[-1]]
            self.canvas.create_line(lx, ly, event.x, event.y, fill=GRAY, dash=(2, 3), tags="rubber")

    # -- mantik ----------------------------------------------------------------
    def hit(self, x, y):
        for i, (dx, dy) in enumerate(self.DOTS):
            if (x - dx) ** 2 + (y - dy) ** 2 <= self.HIT ** 2:
                return i
        return None

    def touch(self, x, y):
        if self.done:
            return
        i = self.hit(x, y)
        if i is None or i in self.seq:
            return
        n = len(self.DOTS)
        if not self.seq:
            self.add_dot(i)
            return
        start = self.seq[0]
        if len(self.seq) == 1:
            if i == (start + 1) % n:
                self.direction = 1
                self.add_dot(i)
            elif i == (start - 1) % n:
                self.direction = -1
                self.add_dot(i)
            else:
                self.reset()      # komsu olmayan nokta: yeni baslangic say
                self.add_dot(i)
            return
        expected = (start + self.direction * len(self.seq)) % n
        if i == expected:
            self.add_dot(i)
            if len(self.seq) == n:
                self.close_shape()
        else:
            self.flash("Wrong order.")

    def add_dot(self, i):
        if self.seq:
            (x1, y1), (x2, y2) = self.DOTS[self.seq[-1]], self.DOTS[i]
            self.canvas.create_line(x1, y1, x2, y2, fill=OFFWHITE, width=2, tags="path")
        self.seq.append(i)
        self.canvas.itemconfig(self.dot_ids[i], fill=RED, outline=RED)

    def reset(self):
        if self.done:
            return
        self.canvas.delete("path")
        self.canvas.delete("rubber")
        self.seq = []
        self.direction = 0
        for item in self.dot_ids:
            self.canvas.itemconfig(item, fill=GRAY, outline=GRAY)

    def close_shape(self):
        (x1, y1), (x2, y2) = self.DOTS[self.seq[-1]], self.DOTS[self.seq[0]]
        self.canvas.create_line(x1, y1, x2, y2, fill=OFFWHITE, width=2, tags="path")
        self.complete()

    def complete(self):
        self.done = True
        self.canvas.delete("rubber")
        flat = [c for pt in self.DOTS for c in pt]
        self.canvas.create_polygon(flat, fill=DARK_GRAY, outline=OFFWHITE, width=3)
        self.canvas.create_oval(88, 60, 112, 86, fill=self.bg, outline=OFFWHITE, width=2)
        self.canvas.create_text(200, 160, text="UNLOCK", fill=RED, font=(FONT, 22, "bold"))
        self.flash("Something appeared.")
        self.form.pack(pady=6)
        self.form.entry.focus_set()


# ----------------------------------------------------------------------------
# LEVEL 14 - Numbers Don't Lie (tablo + arastirma) -> 2019
# ----------------------------------------------------------------------------
class Level14(Level):
    number = 14
    hints = ("The table is a search query.",
             "Find out what these objects are. Then find when one of them was first seen.")
    success = "Answers are out there."
    has_search = True
    # Yaklasik, kamuya acik astronomi verileri (kutle: Gunes kutlesi cinsinden)
    HEADERS = ("OBJECT", "MASS (x SUN)", "DISTANCE (LIGHT-YEARS)")
    ROWS = (("SGR A*", "4.3 million", "27,000"),
            ("M87*", "6.5 billion", "55 million"),
            ("CYG X-1", "21", "7,200"))

    def build(self):
        tk.Label(self.body, text="These numbers tell a story\nabout something dark.",
                 bg=self.bg, fg=self.fg, font=(FONT, 16), justify="center").pack(pady=(22, 14))
        table = tk.Frame(self.body, bg=DARK_GRAY, padx=2, pady=2)
        table.pack()
        for c, head in enumerate(self.HEADERS):
            tk.Label(table, text=head, bg=BLACK, fg=self.muted, font=(FONT, 10),
                     width=24 if c == 2 else 16, pady=6).grid(row=0, column=c, padx=1, pady=1)
        for r, row in enumerate(self.ROWS, start=1):
            for c, value in enumerate(row):
                tk.Label(table, text=value, bg=BLACK, fg=self.fg, font=(FONT, 13),
                         width=24 if c == 2 else 16, pady=6).grid(row=r, column=c, padx=1, pady=1)
        tk.Label(self.body, text="When was it first seen?", bg=self.bg, fg=OFFWHITE,
                 font=(FONT, 14)).pack(pady=(20, 6))
        form = self.add_entry(self.body, "2019", width=10)
        form.pack()


# ----------------------------------------------------------------------------
# LEVEL 15 - The Final Piece (Morse -> ASCII -> anagram) -> ORIGIN
# ----------------------------------------------------------------------------
class Level15(Level):
    number = 15
    hints = ("Ever heard of ASCII?", "Look up Anagram")
    success = "YOU MADE IT."
    has_search = True
    MORSE = (".---- ----- ...-- / .---- ----- ..... / .---- ----- ..... / "
             ".---- .---- ----- / .---- .---- ....- / .---- .---- .----")

    def build(self):
        tk.Label(self.body, text=self.MORSE, bg=self.bg, fg=OFFWHITE, font=(FONT, 16, "bold"),
                 wraplength=640, justify="center").pack(pady=(70, 40))
        form = self.add_entry(self.body, "ORIGIN", width=16)
        form.pack()
        form.entry.focus_set()


LEVELS = {1: Level01, 2: Level02, 3: Level03, 4: Level04, 5: Level05,
          6: Level06, 7: Level07, 8: Level08, 9: Level09, 10: Level10,
          11: Level11, 12: Level12, 13: Level13, 14: Level14, 15: Level15}


# ----------------------------------------------------------------------------
# Uygulama: menu, seviye gecisleri, final
# ----------------------------------------------------------------------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("TryYourBest")
        self.geometry(WINDOW_SIZE)
        self.minsize(640, 480)
        self.configure(bg=BLACK)
        self.game = GameManager()
        self.container = tk.Frame(self, bg=BLACK)
        self.container.pack(fill="both", expand=True)
        self.current = None
        self.show_menu()

    # -- ekran yonetimi --------------------------------------------------
    def clear(self):
        self.unbind("<space>")
        if self.current is not None:
            self.current.destroy()
            self.current = None

    def show_frame(self, frame):
        self.current = frame
        frame.pack(fill="both", expand=True)

    # -- ana menu ---------------------------------------------------------
    def show_menu(self):
        self.clear()
        f = tk.Frame(self.container, bg=BLACK)
        tk.Label(f, text="TryYourBest.", bg=BLACK, fg=OFFWHITE, font=(FONT, 44, "bold")).pack(pady=(70, 4))
        tk.Label(f, text="15 levels. 15 secrets. One way forward.", bg=BLACK, fg=GRAY,
                 font=(FONT, 12)).pack(pady=(0, 36))

        if self.game.finished:
            make_button(f, "Final", self.show_final, width=18).pack(pady=5)
        elif self.game.current_level > 1:
            make_button(f, f"Continue (Level {self.game.current_level})",
                        lambda: self.start_level(self.game.current_level), width=18).pack(pady=5)
        else:
            make_button(f, "Start", lambda: self.start_level(1), width=18).pack(pady=5)
        make_button(f, "Level Select", self.show_level_select, width=18).pack(pady=5)
        make_button(f, "New Game", self.new_game, width=18).pack(pady=5)
        make_button(f, "Quit", self.destroy, width=18).pack(pady=5)
        self.show_frame(f)

    def show_level_select(self):
        self.clear()
        f = tk.Frame(self.container, bg=BLACK)
        tk.Label(f, text="Level Select", bg=BLACK, fg=OFFWHITE, font=(FONT, 26, "bold")).pack(pady=(60, 24))
        grid = tk.Frame(f, bg=BLACK)
        grid.pack()
        for n in range(1, TOTAL_LEVELS + 1):
            unlocked = n <= self.game.current_level or n in self.game.completed_levels
            done = n in self.game.completed_levels
            text = f"{n:02d}" + (" ✓" if done else "")
            btn = make_button(grid, text, lambda n=n: self.start_level(n), width=7,
                              state="normal" if unlocked else "disabled")
            btn.grid(row=(n - 1) // 5, column=(n - 1) % 5, padx=5, pady=5)
        make_button(f, "Back", self.show_menu).pack(pady=28)
        self.show_frame(f)

    def new_game(self):
        if messagebox.askyesno("New Game", "All progress will be erased. Continue?"):
            self.game.reset()
            self.show_menu()

    # -- seviye akisi -----------------------------------------------------
    def start_level(self, n):
        self.clear()
        self.show_frame(LEVELS[n](self))

    def level_complete(self, n, message):
        self.game.complete_level(n)
        if n >= TOTAL_LEVELS:
            self.show_final()
            return
        self.clear()
        f = tk.Frame(self.container, bg=BLACK)
        tk.Label(f, text=message, bg=BLACK, fg=OFFWHITE, font=(FONT, 28, "bold")).pack(expand=True)
        self.show_frame(f)
        self.after(1400, lambda: self.start_level(n + 1) if self.current is f else None)

    def show_final(self):
        self.clear()
        f = tk.Frame(self.container, bg=BLACK)
        tk.Label(f, text="YOU MADE IT.", bg=BLACK, fg=OFFWHITE, font=(FONT, 36, "bold")).pack(pady=(90, 20))
        tk.Label(f, text="You didn't follow instructions.\nYou found them.", bg=BLACK, fg=OFFWHITE,
                 font=(FONT, 16), justify="center").pack(pady=10)
        tk.Label(f, text="15 / 15", bg=BLACK, fg=RED, font=(FONT, 28, "bold")).pack(pady=14)
        tk.Label(f, text="You tried your best.", bg=BLACK, fg=GRAY, font=(FONT, 14)).pack()
        make_button(f, "Menu", self.show_menu).pack(pady=30)
        self.show_frame(f)


if __name__ == "__main__":
    App().mainloop()
