"""NoodleBuddy Clean 1.0 - a desktop pal. No ads, no tracking, no network code.
Run: python noodlebuddy.py   (Python 3.8+ with Tkinter). Right-click for options.
"""
import ctypes
import math
import random
import shutil
import subprocess
import sys
import time
import tkinter as tk
from tkinter import messagebox, simpledialog

W, H = 360, 400
BG = "#2f8f8a"
INK = "#14232b"
COLORS = {  # body, belly, gills and feet
    "Pink": ("#ffb3c6", "#ffe0e8", "#e0567a"),
    "Gold": ("#ffd866", "#fff1bd", "#e0921f"),
    "Mint": ("#a8e6c1", "#def7e8", "#3a9d6c"),
    "Sky": ("#a9d4ff", "#ddeeff", "#3f7fc4"),
}
JOKES = [
    "Why did the computer get cold? It left its Windows open.",
    "Why don't fish play basketball? They're afraid of the net.",
    "I tried to catch some fog. I mist.",
    "What do you call a sleeping bull? A bulldozer.",
    "Parallel lines have so much in common. Shame they'll never meet.",
]
FACTS = [
    "Axolotls can regrow lost limbs.",
    "Wild axolotls come from the Xochimilco area of Mexico City.",
    "An octopus has three hearts.",
    "A day on Venus is longer than its year.",
    "Sea otters often hold paws while resting.",
]


# ---------- screen effects (Windows GDI) ----------
# These only paint over the picture on screen. No files or settings are touched.
# Color changes are kept to about one per second.
SECONDS_PER_EFFECT = 4
SRCCOPY, SRCPAINT, SRCAND = 0x00CC0020, 0x00EE0086, 0x008800C6
PATINVERT, DSTINVERT = 0x005A0049, 0x00550009


def load_windows():
    """Return (user32, gdi32) with argument types set (needed on 64-bit)."""
    from ctypes import wintypes as wt
    user32 = ctypes.WinDLL("user32")
    gdi32 = ctypes.WinDLL("gdi32")
    i, dc, obj, dw = ctypes.c_int, wt.HDC, wt.HGDIOBJ, wt.DWORD

    def sig(fn, result, *args):
        fn.restype, fn.argtypes = result, args

    sig(user32.GetDC, dc, wt.HWND)
    sig(user32.ReleaseDC, i, wt.HWND, dc)
    sig(user32.GetSystemMetrics, i, i)
    sig(user32.GetAsyncKeyState, ctypes.c_short, i)
    sig(user32.LoadIconW, wt.HICON, wt.HINSTANCE, ctypes.c_void_p)
    sig(user32.DrawIcon, wt.BOOL, dc, i, i, wt.HICON)
    sig(user32.RedrawWindow, wt.BOOL, wt.HWND, ctypes.c_void_p, ctypes.c_void_p, wt.UINT)
    sig(gdi32.BitBlt, wt.BOOL, dc, i, i, i, i, dc, i, i, dw)
    sig(gdi32.StretchBlt, wt.BOOL, dc, i, i, i, i, dc, i, i, i, i, dw)
    sig(gdi32.PlgBlt, wt.BOOL, dc, ctypes.POINTER(wt.POINT), dc, i, i, i, i, wt.HBITMAP, i, i)
    sig(gdi32.PatBlt, wt.BOOL, dc, i, i, i, i, dw)
    sig(gdi32.CreateSolidBrush, wt.HBRUSH, dw)
    sig(gdi32.SelectObject, obj, dc, obj)
    sig(gdi32.DeleteObject, wt.BOOL, obj)
    sig(gdi32.Ellipse, wt.BOOL, dc, i, i, i, i)
    return user32, gdi32


class ScreenShow:
    """Runs 10 effects one after another. Esc stops it at any moment."""

    def __init__(self, root, done):
        from ctypes import wintypes
        self.POINT = wintypes.POINT
        self.root, self.done = root, done
        self.user32, self.gdi32 = load_windows()
        self.w = self.user32.GetSystemMetrics(0)  # primary screen
        self.h = self.user32.GetSystemMetrics(1)
        self.effects = [self.tunnel, self.melt, self.shake, self.slices, self.tint,
                        self.wave, self.tilt, self.invert_blocks, self.icons, self.circles]
        self.frame = 0
        self.start = time.time()
        self.user32.GetAsyncKeyState(0x1B)  # forget earlier Esc presses
        self.step()

    def step(self):
        number = int((time.time() - self.start) / SECONDS_PER_EFFECT)
        if self.user32.GetAsyncKeyState(0x1B) or number >= len(self.effects):
            self.stop()
            return
        dc = self.user32.GetDC(None)
        try:
            self.effects[number](dc)
        finally:
            self.user32.ReleaseDC(None, dc)
        self.frame += 1
        self.root.after(50, self.step)

    def stop(self):
        # ask every window to repaint, which wipes the effects away
        self.user32.RedrawWindow(None, None, None, 0x0001 | 0x0004 | 0x0080 | 0x0100)
        self.done()

    def blit(self, dc, x, y, w, h, sx, sy, rop=SRCCOPY):
        self.gdi32.BitBlt(dc, x, y, w, h, dc, sx, sy, rop)

    def with_brush(self, dc, draw):
        r, g, b = (random.randrange(256) for _ in range(3))
        brush = self.gdi32.CreateSolidBrush(r | g << 8 | b << 16)
        old = self.gdi32.SelectObject(dc, brush)
        draw()
        self.gdi32.SelectObject(dc, old)
        self.gdi32.DeleteObject(brush)

    # the ten effects
    def tunnel(self, dc):
        w, h = self.w, self.h
        self.gdi32.StretchBlt(dc, w // 40, h // 40, w - w // 20, h - h // 20,
                              dc, 0, 0, w, h, SRCCOPY)

    def melt(self, dc):
        for _ in range(12):
            x = random.randrange(self.w)
            self.blit(dc, x, random.randint(4, 20), random.randint(30, 120), self.h, x, 0)

    def shake(self, dc):
        self.blit(dc, random.randint(-10, 10), random.randint(-10, 10), self.w, self.h, 0, 0)

    def slices(self, dc):
        for _ in range(5):
            y, height = random.randrange(self.h), random.randint(10, 60)
            self.blit(dc, random.randint(-60, 60), y, self.w, height, 0, y)

    def tint(self, dc):
        if self.frame % 20 == 0:
            self.with_brush(dc, lambda: self.gdi32.PatBlt(dc, 0, 0, self.w, self.h, PATINVERT))

    def wave(self, dc):
        for y in range(0, self.h, 24):
            shift = int(math.sin(self.frame / 3 + y / 90) * 12)
            self.blit(dc, shift, y, self.w, 24, 0, y)

    def tilt(self, dc):
        w, h = self.w, self.h
        lean = 25 if self.frame // 20 % 2 else -25
        corners = (self.POINT * 3)((lean, -lean), (w + lean, lean), (-lean, h - lean))
        self.gdi32.PlgBlt(dc, corners, dc, 0, 0, w, h, None, 0, 0)

    def invert_blocks(self, dc):
        if self.frame % 8 == 0:
            self.gdi32.PatBlt(dc, random.randrange(self.w), random.randrange(self.h),
                              250, 180, DSTINVERT)

    def icons(self, dc):
        for _ in range(4):
            icon = self.user32.LoadIconW(None, random.choice((32513, 32514, 32515, 32516)))
            self.user32.DrawIcon(dc, random.randrange(self.w), random.randrange(self.h), icon)

    def circles(self, dc):
        x = int((math.sin(self.frame / 9) + 1) / 2 * (self.w - 200))
        y = int((math.cos(self.frame / 7) + 1) / 2 * (self.h - 200))
        self.with_brush(dc, lambda: self.gdi32.Ellipse(dc, x, y, x + 200, y + 200))


class Deado(ScreenShow):
    """20 effects at the same time for 10 seconds. Esc stops it.
    Smooth movement only: no color flips, no random jumping."""

    def step(self):
        if self.user32.GetAsyncKeyState(0x1B) or time.time() - self.start > 10:
            self.stop()
            return
        dc = self.user32.GetDC(None)
        try:
            self.tunnel(dc)                  # effect 1
            self.wave(dc)                    # effect 2
            for n in range(8):               # effects 3-10: melting columns
                x = (n * self.w // 8 + self.frame * 7) % self.w
                self.blit(dc, x, 8, 70, self.h, x, 0)
            for n in range(6):               # effects 11-16: sliding strips
                y = n * self.h // 6
                shift = int(math.sin(self.frame / 8 + n) * 18)
                self.blit(dc, shift, y, self.w, 45, 0, y)
            for n in range(4):               # effects 17-20: flying icons
                x = int((math.sin(self.frame / 11 + n * 1.6) + 1) / 2 * (self.w - 40))
                y = int((math.cos(self.frame / 9 + n * 2.3) + 1) / 2 * (self.h - 40))
                self.user32.DrawIcon(dc, x, y, self.user32.LoadIconW(None, 32513 + n))
        finally:
            self.user32.ReleaseDC(None, dc)
        self.frame += 1
        self.root.after(100, self.step)


class Walker:
    """Noodle walks along the bottom of the main screen until closed."""

    def __init__(self, root, color, done):
        self.done, self.color = done, color
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        key = "#ff00fe"  # this color becomes see-through on Windows
        if sys.platform == "win32":
            self.win.attributes("-transparentcolor", key)
        else:
            key = BG
        self.cv = tk.Canvas(self.win, width=200, height=180, bg=key, highlightthickness=0)
        self.cv.pack()
        self.x, self.step_x = 0, 4
        self.sw, self.sh = root.winfo_screenwidth(), root.winfo_screenheight()
        menu = tk.Menu(self.win, tearoff=0)
        menu.add_command(label="Close Noodle's walk", command=self.close)
        self.cv.bind("<Button-3>", lambda e: menu.tk_popup(e.x_root, e.y_root))
        self.cv.bind("<Button-2>", lambda e: menu.tk_popup(e.x_root, e.y_root))
        self.win.bind("<Escape>", lambda e: self.close())
        self.win.focus_force()
        self.job = None
        self.walk()

    def walk(self):
        self.x += self.step_x
        if not 0 <= self.x <= self.sw - 200:
            self.step_x = -self.step_x
        self.win.geometry(f"+{int(self.x)}+{self.sh - 230}")
        t = time.time()
        self.cv.delete("all")
        draw_noodle(self.cv, 100, 75 - abs(math.sin(t * 8)) * 6, self.color,
                    t % 4 < 0.15, math.sin(t * 8) * 7)
        self.job = self.win.after(40, self.walk)

    def close(self):
        self.win.after_cancel(self.job)
        self.win.destroy()
        self.done()


def draw_noodle(c, x, y, color, eyes_shut, step=0):
    body, belly, trim = COLORS[color]

    def oval(cx, cy, rx, ry, fill):
        c.create_oval(x + cx - rx, y + cy - ry, x + cx + rx, y + cy + ry, fill=fill, outline="")

    def line(points, **kw):
        c.create_line(*[v for px, py in points for v in (x + px, y + py)], **kw)

    for side in (-1, 1):  # gills
        for a, b in (((45, -35), (82, -60)), ((52, -15), (90, -20)), ((45, 3), (78, 18))):
            line([(side * a[0], a[1]), (side * b[0], b[1])], fill=trim, width=10, capstyle="round")
    line([(15, 75), (60, 90), (92, 45)], fill=trim, width=18, smooth=True, capstyle="round")
    oval(0, 50, 42, 40, body)
    oval(0, 58, 25, 26, belly)
    oval(-30, 88 - max(step, 0), 18, 9, trim)
    oval(30, 88 - max(-step, 0), 18, 9, trim)
    oval(0, -15, 62, 50, body)
    for side in (-1, 1):  # eyes
        ex = side * 28
        if eyes_shut:
            line([(ex - 9, -20), (ex, -15), (ex + 9, -20)], fill=INK, width=3, smooth=True)
        else:
            oval(ex, -20, 8, 8, INK)
            oval(ex + 3, -23, 3, 3, "white")
    line([(-22, 3), (0, 22), (22, 3)], fill=INK, width=4, smooth=True, capstyle="round")


class Buddy:
    def __init__(self, root):
        self.root = root
        root.title("NoodleBuddy Clean 1.0")
        root.resizable(False, False)
        self.cv = tk.Canvas(root, width=W, height=H, bg=BG, highlightthickness=0)
        self.cv.pack()
        self.hi_button = tk.Button(root, text="Hi...", font=("Helvetica", 12), command=self.hi)
        self.hi_button.pack(fill="x")

        self.x, self.y = W / 2, 240
        self.color = tk.StringVar(value="Pink")
        self.voice = tk.BooleanVar(value=False)
        self.on_top = tk.BooleanVar(value=False)
        self.message = "Hi! I'm Noodle. Right-click for options."
        self.dance_until = 0
        self.napping = False
        self.timer_id = None
        self.speaker = None
        self.grab = None

        self.build_menu()
        for button in ("<Button-3>", "<Button-2>", "<Control-Button-1>"):
            # macOS uses Button-2 for right-click; elsewhere it is middle-click
            if button == "<Button-2>" and sys.platform != "darwin":
                continue
            self.cv.bind(button, self.show_menu)
        self.cv.bind("<Button-1>", self.start_drag)
        self.cv.bind("<B1-Motion>", self.drag)
        self.cv.bind("<Double-Button-1>", lambda e: self.joke())
        self.tick()

    # ---------- menu ----------
    def build_menu(self):
        m = tk.Menu(self.root, tearoff=0)
        m.add_command(label="Tell a joke", command=self.joke)
        m.add_command(label="Fun fact", command=self.fact)
        m.add_command(label="What time is it?", command=self.tell_time)
        m.add_command(label="Say something...", command=self.ask_words)
        m.add_separator()
        m.add_command(label="Dance", command=self.dance)
        m.add_command(label="Nap / wake up", command=self.nap)
        m.add_command(label="Deado", command=self.deado)
        m.add_command(label="Set a timer...", command=self.ask_timer)
        m.add_command(label="Cancel timer", command=self.cancel_timer)
        m.add_separator()
        colors = tk.Menu(m, tearoff=0)
        for name in COLORS:
            colors.add_radiobutton(label=name, value=name, variable=self.color)
        m.add_cascade(label="Color", menu=colors)
        m.add_checkbutton(label="Voice", variable=self.voice)
        m.add_checkbutton(label="Always on top", variable=self.on_top,
                          command=lambda: self.root.attributes("-topmost", self.on_top.get()))
        m.add_separator()
        m.add_command(label="Exit", command=self.root.destroy)
        self.menu = m

    def show_menu(self, event):
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    # ---------- actions ----------
    def say(self, text):
        self.message = text
        self.napping = False
        if self.voice.get():
            self.speak(text)

    def speak(self, text):
        """Use the voice built into the computer. Text goes in via stdin."""
        if sys.platform == "win32":
            cmd = ["powershell", "-NoProfile", "-Command",
                   "Add-Type -AssemblyName System.Speech;"
                   "(New-Object System.Speech.Synthesis.SpeechSynthesizer)"
                   ".Speak([Console]::In.ReadToEnd())"]
        elif sys.platform == "darwin":
            cmd = ["say"]
        else:
            tool = shutil.which("espeak-ng") or shutil.which("espeak")
            if not tool:
                self.message = text + "\n(Install espeak-ng to hear me.)"
                return
            cmd = [tool, "--stdin"]
        try:
            if self.speaker and self.speaker.poll() is None:
                self.speaker.terminate()
            self.speaker = subprocess.Popen(
                cmd, stdin=subprocess.PIPE,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            self.speaker.stdin.write(text.encode("ascii", "ignore"))
            self.speaker.stdin.close()
        except OSError:
            self.message = text + "\n(Voice isn't available here.)"

    def joke(self):
        self.say(random.choice(JOKES))

    def fact(self):
        self.say(random.choice(FACTS))

    def tell_time(self):
        self.say(time.strftime("It's %H:%M."))

    def ask_words(self):
        words = simpledialog.askstring("Say something", "What should Noodle say?", parent=self.root)
        if words and words.strip():
            self.say(words.strip()[:200])

    def dance(self):
        self.say("Wiggle time!")
        self.dance_until = time.time() + 4

    def nap(self):
        if self.napping:
            self.say("I'm awake!")
        else:
            self.say("Zzz...")
            self.napping = True

    def ask_timer(self):
        minutes = simpledialog.askinteger("Timer", "How many minutes?", parent=self.root,
                                          minvalue=1, maxvalue=600)
        if minutes:
            self.cancel_timer(quiet=True)
            self.timer_id = self.root.after(minutes * 60_000, self.ring)
            self.say(f"Timer set for {minutes} min.")

    def ring(self):
        self.timer_id = None
        self.root.deiconify()
        self.root.lift()
        self.root.bell()
        self.say("Ding! Time's up.")

    def cancel_timer(self, quiet=False):
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None
            if not quiet:
                self.say("Timer cancelled.")
        elif not quiet:
            self.say("No timer is running.")

    # ---------- the "Hi..." button ----------
    def hi(self):
        self.hi_button.config(state="disabled")
        self.say("You shouldn't have done that...")
        self.root.after(2000, self.confirm)

    def confirm(self):
        yes = messagebox.askyesno(
            "Confirm you're ready",
            "This action contains a lot of flashing lights.\n\nPress Esc to stop.",
            icon="error", default="no", parent=self.root)
        if not yes:
            self.root.iconify()
            Walker(self.root, self.color.get(), self.back)
        elif sys.platform == "win32":
            self.root.iconify()
            self.root.after(500, lambda: ScreenShow(self.root, self.back))
        else:
            self.say("The screen effects only work on Windows.")
            self.back()

    def deado(self):
        if str(self.hi_button["state"]) == "disabled":
            return  # something else is already running
        if sys.platform != "win32":
            self.say("The screen effects only work on Windows.")
            return
        if messagebox.askyesno(
                "Deado",
                "20 screen effects at once, with lots of movement.\n"
                "Don't continue if you are sensitive to flashing or motion.\n\n"
                "Press Esc to stop. Continue?",
                icon="warning", default="no", parent=self.root):
            self.hi_button.config(state="disabled")
            self.root.iconify()
            self.root.after(500, lambda: Deado(self.root, self.back))

    def back(self):
        self.root.deiconify()
        self.hi_button.config(state="normal")

    # ---------- dragging ----------
    def start_drag(self, e):
        near = abs(e.x - self.x) < 100 and abs(e.y - self.y) < 110
        self.grab = (e.x - self.x, e.y - self.y) if near else None

    def drag(self, e):
        if self.grab:
            self.x = min(max(e.x - self.grab[0], 95), W - 95)
            self.y = min(max(e.y - self.grab[1], 200), H - 110)

    # ---------- drawing ----------
    def tick(self):
        self.draw()
        self.root.after(40, self.tick)

    def draw(self):
        c, t = self.cv, time.time()
        c.delete("all")
        dancing = t < self.dance_until
        x = self.x + (math.sin(t * 12) * 22 if dancing else 0)
        y = self.y + math.sin(t * 2) * 4
        draw_noodle(c, x, y, self.color.get(), self.napping or t % 4 < 0.15)

        text = c.create_text(W / 2, 62, text=self.message, width=W - 60, fill=INK,
                             font=("Helvetica", 12), justify="center")
        x1, y1, x2, y2 = c.bbox(text)
        box = c.create_rectangle(x1 - 12, y1 - 10, x2 + 12, y2 + 10,
                                 fill="#ffffe1", outline=INK, width=2)
        c.tag_lower(box, text)


if __name__ == "__main__":
    if sys.platform == "win32":
        ctypes.windll.user32.SetProcessDPIAware()  # so effects cover the whole screen
    root = tk.Tk()
    Buddy(root)
    root.mainloop()
