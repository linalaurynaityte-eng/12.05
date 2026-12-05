"""Paprastas skaičiuotuvas (tkinter)."""
import tkinter as tk
import tkinter.font as tkfont
from decimal import Decimal, DivisionByZero, InvalidOperation, getcontext

getcontext().prec = 28

# --- Superlist stilius: žetonai (pagal handoff v1, tokens.css) ---
THEMES = {
    "light": {
        "SURFACE_PAGE": "#fffdf9", "SURFACE_RAISED": "#ffffff", "SURFACE_SUNKEN": "#f0eeea",
        "SURFACE_BLUSH": "#faeee7", "SURFACE_INVERSE": "#c2410c",   # oranžinė (originaliai #181824)
        "INK": "#181825", "INK_SECONDARY": "#59575c", "INK_MUTED": "#8e8da0",
        "INK_INVERSE": "#ffffff",
    },
    # [data-theme="dark"]: ink-muted tamsioje temoje nekeičiamas
    "dark": {
        "SURFACE_PAGE": "#181824", "SURFACE_RAISED": "#26253b", "SURFACE_SUNKEN": "#26253b",
        "SURFACE_BLUSH": "#26253b", "SURFACE_INVERSE": "#fffdf9",
        "INK": "#ffffff", "INK_SECONDARY": "#d6d4df", "INK_MUTED": "#8e8da0",
        "INK_INVERSE": "#181825",
    },
}
SURFACE_PAGE = SURFACE_RAISED = SURFACE_SUNKEN = SURFACE_BLUSH = SURFACE_INVERSE = ""
INK = INK_SECONDARY = INK_MUTED = INK_INVERSE = ""
INK_ON_BRAND = "#ffffff"
BRAND_TOP = "#ff5231"      # brand-gradient-top (sRGB atsarginė)
BRAND_BOTTOM = "#d70000"   # brand-gradient-bottom (sRGB atsarginė)

SPACE_2, SPACE_5 = 8, 24
KEY_W, KEY_H = 72, 60

# --font-display / --font-sans; parenkami pirmi įdiegti (žr. _pick_fonts)
FONT_DISPLAY_STACK = ("Haffer XH", "Inter Tight", "Inter", "Segoe UI Variable Display", "Segoe UI")
FONT_SANS_STACK = ("Inter", "Segoe UI Variable Text", "Segoe UI")
FONT_DISPLAY = "Segoe UI"
FONT_SANS = "Segoe UI"


def _apply_theme(name):
    globals().update(THEMES[name])


def _pick_fonts(root):
    global FONT_DISPLAY, FONT_SANS
    have = set(tkfont.families(root))
    FONT_DISPLAY = next((f for f in FONT_DISPLAY_STACK if f in have), "TkDefaultFont")
    FONT_SANS = next((f for f in FONT_SANS_STACK if f in have), "TkDefaultFont")


def _system_theme():
    """Windows programų tema: 'dark' arba 'light'."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            return "light" if winreg.QueryValueEx(k, "AppsUseLightTheme")[0] else "dark"
    except Exception:
        return "light"


def _dark_title_bar(win, dark):
    """Tamsi Windows lango antraštė (jei palaikoma)."""
    try:
        import ctypes
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id())
        val = ctypes.c_int(1 if dark else 0)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(val), ctypes.sizeof(val))
    except Exception:
        pass


_apply_theme("light")


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _mix(a, b, t):
    """Sumaišo dvi spalvas: t=0 -> a, t=1 -> b."""
    ra, rb = _rgb(a), _rgb(b)
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(ra, rb))


def _shade(h, amount):
    """Pašviesina (amount>0) arba patamsina (amount<0) spalvą."""
    return _mix(h, "#ffffff" if amount > 0 else "#000000", abs(amount))


class PillButton(tk.Canvas):
    """Piliulės formos mygtukas (radius-pill), piešiamas eilutėmis su švelnintais kraštais."""

    def __init__(self, master, text, command, fill, fg, primary=False, font_size=20):
        """fill ir fg – žetonų vardai (pvz. 'SURFACE_SUNKEN'), kad tema keistųsi gyvai."""
        super().__init__(master, width=KEY_W, height=KEY_H, highlightthickness=0, bd=0,
                         cursor="hand2")
        self.text, self.command = text, command
        self.fill_token, self.fg_token, self.primary = fill, fg, primary
        self.font_size = font_size
        self.hover = self.pressed = False
        self.draw()
        self.bind("<Enter>", lambda e: self._state(hover=True))
        self.bind("<Leave>", lambda e: self._state(hover=False, pressed=False))
        self.bind("<ButtonPress-1>", lambda e: self._state(pressed=True))
        self.bind("<ButtonRelease-1>", self._release)

    def _state(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)
        self.draw()

    def _release(self, e):
        fire = self.pressed and 0 <= e.x < KEY_W and 0 <= e.y < KEY_H
        self._state(pressed=False)
        if fire:
            self.command()

    def flash(self):
        """Trumpai parodo paspaudimą (naudojama klaviatūrai)."""
        self._state(pressed=True)
        self.after(90, lambda: self._state(pressed=False))

    def _pill(self, w, h, yoff, color_at, bg):
        """Piešia piliulę (radius-pill) eilutėmis su glotnintais kraštais."""
        r = h / 2
        for y in range(h):
            dy = abs(y + 0.5 - r)
            if dy >= r:
                continue
            color = color_at(y)
            hc = (r * r - dy * dy) ** 0.5
            x0, x1 = r - hc, w - r + hc
            ix0, ix1 = int(x0) + 1, int(x1)
            yy = y + yoff
            if ix1 > ix0:
                self.create_line(ix0, yy, ix1, yy, fill=color)
            cov_l, cov_r = ix0 - x0, x1 - ix1
            if cov_l > 0.02:
                self.create_line(ix0 - 1, yy, ix0, yy, fill=_mix(bg(y), color, cov_l))
            if cov_r > 0.02:
                self.create_line(ix1, yy, ix1 + 1, yy, fill=_mix(bg(y), color, cov_r))

    def draw(self):
        self.delete("all")
        self.configure(bg=SURFACE_PAGE)
        if self.primary:
            top, bottom = BRAND_TOP, BRAND_BOTTOM
        else:
            top = bottom = globals()[self.fill_token]
        if self.pressed:
            top, bottom = _shade(top, -0.08), _shade(bottom, -0.08)
        elif self.hover:
            dark = sum(_rgb(top)) < 300
            top, bottom = _shade(top, 0.08 if dark else -0.04), _shade(bottom, 0.08 if dark else -0.04)
        off = 1 if self.pressed else 0          # paspaudus – translateY(1px)
        w, h = KEY_W, KEY_H - 2
        page = lambda y: SURFACE_PAGE

        def face(y):
            c = _mix(top, bottom, y / (h - 1))
            # inset 0 .5px 0 rgba(255,255,255,.45) – tik primary
            return _mix(c, "#ffffff", 0.22) if self.primary and y == 0 else c

        if self.primary and not self.pressed:
            # --shadow-button: 0 1px 1px rgba(0,0,0,.1), 0 2px 4px rgba(0,0,0,.05)
            self._pill(w, h, 2, lambda y: _mix(SURFACE_PAGE, "#000000", 0.05), page)
            self._pill(w, h, 1, lambda y: _mix(SURFACE_PAGE, "#000000", 0.10), page)
        self._pill(w, h, off, face, page)
        weight = "bold" if self.primary or self.fill_token == "SURFACE_INVERSE" else "normal"
        fg = INK_ON_BRAND if self.primary else globals()[self.fg_token]
        self.create_text(w / 2, h / 2 + off, text=self.text, fill=fg,
                         font=(FONT_SANS, self.font_size, weight))


class Calculator(tk.Tk):
    def __init__(self):
        super().__init__()
        _pick_fonts(self)
        self.theme = _system_theme()
        _apply_theme(self.theme)
        self.title("Skaičiuotuvas")
        self.configure(bg=SURFACE_PAGE, padx=SPACE_5, pady=SPACE_5)
        self.resizable(False, False)

        self.current = "0"      # rodomas skaičius
        self.stored = None      # pirmasis operandas
        self.op = None          # laukianti operacija
        self.new_entry = True   # ar kitas skaitmuo pradeda naują skaičių

        self.expr_var = tk.StringVar(value="")
        self.disp_var = tk.StringVar(value="0")

        # Ekranas: išraiška (ink-muted) ir rezultatas (display, ink)
        self.expr_label = tk.Label(self, textvariable=self.expr_var, anchor="e", bg=SURFACE_PAGE,
                                   fg=INK_MUTED, font=(FONT_SANS, 11, "bold"))
        self.expr_label.grid(row=0, column=0, columnspan=4, sticky="ew", padx=SPACE_2)
        self.disp_font = tkfont.Font(family=FONT_DISPLAY, size=40, weight="bold")
        self.disp_label = tk.Label(self, textvariable=self.disp_var, anchor="e", bg=SURFACE_PAGE,
                                   fg=INK, font=self.disp_font, height=1)
        self.disp_label.grid(row=1, column=0, columnspan=4, sticky="ew",
                             padx=SPACE_2, pady=(0, SPACE_5))

        # (fill žetonas, fg žetonas, primary)
        num = ("SURFACE_SUNKEN", "INK", False)
        fn = ("SURFACE_BLUSH", "INK", False)
        op = ("SURFACE_INVERSE", "INK_INVERSE", False)
        eq = (None, None, True)                 # vienintelis primary ekrane
        layout = [
            [("C", fn, self.clear), ("⌫", fn, self.backspace),
             ("%", fn, self.percent), ("÷", op, lambda: self.set_op("÷"))],
            [("7",), ("8",), ("9",), ("×", op, lambda: self.set_op("×"))],
            [("4",), ("5",), ("6",), ("−", op, lambda: self.set_op("−"))],
            [("1",), ("2",), ("3",), ("+", op, lambda: self.set_op("+"))],
            [("±", num, self.negate), ("0",), (",", num, self.decimal), ("=", eq, self.equals)],
        ]
        self.keys = {}
        for r, row in enumerate(layout, start=2):
            for c, spec in enumerate(row):
                if len(spec) == 1:
                    d = spec[0]
                    spec = (d, num, lambda d=d: self.digit(d))
                text, (fill, fg, primary), cmd = spec
                btn = PillButton(self, text, cmd, fill, fg, primary=primary)
                btn.grid(row=r, column=c, padx=SPACE_2 // 2, pady=SPACE_2 // 2)
                self.keys[text] = btn

        # Klaviatūros valdymas
        def bind(key, name, action):
            def handler(e):
                if name in self.keys:
                    self.keys[name].flash()
                action()
            self.bind(key, handler)

        for d in "0123456789":
            bind(d, d, lambda d=d: self.digit(d))
        for key, o in (("+", "+"), ("-", "−"), ("*", "×"), ("/", "÷")):
            bind(key, o, lambda o=o: self.set_op(o))
        for key in ("<Return>", "<KP_Enter>", "="):
            bind(key, "=", self.equals)
        bind("<BackSpace>", "⌫", self.backspace)
        bind("<Escape>", "C", self.clear)
        bind("<Delete>", "C", self.clear)
        bind(".", ",", self.decimal)
        bind(",", ",", self.decimal)
        bind("%", "%", self.percent)
        self.bind("<Control-t>", lambda e: self.toggle_theme())   # šviesi ⇄ tamsi

        _dark_title_bar(self, self.theme == "dark")

    def toggle_theme(self):
        self.theme = "dark" if self.theme == "light" else "light"
        _apply_theme(self.theme)
        self.configure(bg=SURFACE_PAGE)
        self.expr_label.configure(bg=SURFACE_PAGE, fg=INK_MUTED)
        self.disp_label.configure(bg=SURFACE_PAGE, fg=INK)
        for btn in self.keys.values():
            btn.draw()
        _dark_title_bar(self, self.theme == "dark")

    # --- pagalbinės ---
    def show(self, text=None):
        text = self.current.replace(".", ",") if text is None else text
        max_w = 4 * KEY_W + 3 * SPACE_2 - 2 * SPACE_2
        size = 40
        while size > 16 and tkfont.Font(family=FONT_DISPLAY, size=size, weight="bold").measure(text) > max_w:
            size -= 2
        self.disp_font.configure(size=size)
        self.disp_var.set(text)

    @staticmethod
    def fmt(value: Decimal) -> str:
        if value == value.to_integral_value() and abs(value) < Decimal("1e16"):
            return str(value.quantize(Decimal(1)))
        s = format(value.normalize(), "f")
        if len(s) > 16:
            s = format(value, ".10g")
        return s

    def error(self):
        self.current, self.stored, self.op, self.new_entry = "0", None, None, True
        self.expr_var.set("")
        self.show("Klaida")

    # --- veiksmai ---
    def digit(self, d):
        if self.new_entry or self.current == "0":
            self.current = d
            self.new_entry = False
        elif len(self.current.replace("-", "").replace(".", "")) < 16:
            self.current += d
        self.show()

    def decimal(self):
        if self.new_entry:
            self.current, self.new_entry = "0.", False
        elif "." not in self.current:
            self.current += "."
        self.show()

    def negate(self):
        if self.current not in ("0", "0."):
            self.current = self.current[1:] if self.current.startswith("-") else "-" + self.current
            self.show()

    def percent(self):
        val = Decimal(self.current) / 100
        if self.stored is not None and self.op in ("+", "−"):
            val = self.stored * val
        self.current, self.new_entry = self.fmt(val), True
        self.show()

    def backspace(self):
        if self.new_entry:
            return
        self.current = self.current[:-1]
        if self.current in ("", "-"):
            self.current, self.new_entry = "0", True
        self.show()

    def clear(self):
        self.current, self.stored, self.op, self.new_entry = "0", None, None, True
        self.expr_var.set("")
        self.show()

    def compute(self):
        a, b = self.stored, Decimal(self.current)
        if self.op == "+":
            return a + b
        if self.op == "−":
            return a - b
        if self.op == "×":
            return a * b
        if self.op == "÷":
            if b == 0:
                raise DivisionByZero
            return a / b
        return b

    def set_op(self, op):
        try:
            if self.op is not None and not self.new_entry:
                self.current = self.fmt(self.compute())
            self.stored = Decimal(self.current)
        except (DivisionByZero, InvalidOperation):
            self.error()
            return
        self.op, self.new_entry = op, True
        self.expr_var.set(f"{self.current.replace('.', ',')} {op}")
        self.show()

    def equals(self):
        if self.op is None:
            return
        expr = f"{self.fmt(self.stored)} {self.op} {self.current}".replace(".", ",")
        try:
            result = self.fmt(self.compute())
        except (DivisionByZero, InvalidOperation):
            self.error()
            return
        self.expr_var.set(expr + " =")
        self.current, self.stored, self.op, self.new_entry = result, None, None, True
        self.show()


if __name__ == "__main__":
    Calculator().mainloop()
