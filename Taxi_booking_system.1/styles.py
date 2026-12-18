"""styles.py - colours, fonts and reusable styled widgets for RideEasy (Tkinter).
Change the colours below to restyle the whole app."""
import os
import tkinter as tk
from tkinter import ttk

try:
    from PIL import Image, ImageOps, ImageTk
    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False

YELLOW, YELLOW_H = "#FFC21A", "#E8A800"
INK, BG, WHITE = "#1B1A17", "#F6F4EE", "#FFFFFF"
BORDER, MUTED, ERR, OK = "#DDD8CB", "#6B675D", "#B3261E", "#2E7D32"
FONT = "Segoe UI"
PILL = {"Pending": ("#FFF1CC", "#8A5A00"), "Assigned": ("#DCF0DD", "#2E7D32"),
        "Cancelled": ("#E8E6E0", "#6B675D"), "Completed": ("#DCE8FB", "#1F55B5")}
HERE = os.path.dirname(os.path.abspath(__file__))
_base = {"img": None}


def F(size=10, bold=False):
    return (FONT, size, "bold") if bold else (FONT, size)


def apply(root):
    """Global ttk styling (tables, dropdowns)."""
    root.configure(bg=BG)
    st = ttk.Style(root)
    try:
        st.theme_use("clam")
    except tk.TclError:
        pass
    st.configure("Treeview", background=WHITE, fieldbackground=WHITE, foreground=INK,
                 rowheight=36, font=F(10), borderwidth=0)
    st.configure("Treeview.Heading", background=BG, foreground=MUTED, font=F(10, True),
                 relief="flat", padding=8)
    st.map("Treeview", background=[("selected", "#FFE08A")], foreground=[("selected", INK)])
    st.map("Treeview.Heading", background=[("active", BORDER)])
    st.configure("TCombobox", fieldbackground=WHITE, background=WHITE, foreground=INK,
                 bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER, arrowcolor=INK, padding=6)
    st.map("TCombobox", fieldbackground=[("readonly", WHITE)], bordercolor=[("focus", INK)])
    root.option_add("*TCombobox*Listbox.font", F(10))


class Btn(tk.Label):
    """Flat button. kind: primary (yellow), outlined, danger (red), dark."""
    KINDS = {"primary": (YELLOW, YELLOW_H, INK), "outlined": (WHITE, BG, INK),
             "danger": (ERR, "#8F1D17", "#FFFFFF"), "dark": (INK, "#000000", "#FFFFFF")}

    def __init__(self, parent, text, command, kind="primary", small=False):
        bg, hover, fg = self.KINDS[kind]
        super().__init__(parent, text=text, bg=bg, fg=fg, font=F(10 if small else 11, True),
                         padx=12 if small else 20, pady=6 if small else 10, cursor="hand2",
                         highlightthickness=1 if kind == "outlined" else 0, highlightbackground=BORDER)
        self.cmd, self.base, self.hover, self.fg0, self.enabled = command, bg, hover, fg, True
        self.bind("<Enter>", lambda e: self.enabled and self.config(bg=self.hover))
        self.bind("<Leave>", lambda e: self.enabled and self.config(bg=self.base))
        self.bind("<Button-1>", lambda e: self.enabled and self.cmd())

    def set_enabled(self, on):
        self.enabled = on
        self.config(bg=self.base if on else BG, fg=self.fg0 if on else MUTED,
                    cursor="hand2" if on else "arrow")


def card(parent, bg=WHITE, pad=24):
    return tk.Frame(parent, bg=bg, highlightthickness=1, highlightbackground=BORDER, padx=pad, pady=pad)


def pill(parent, status):
    bg, fg = PILL[status]
    return tk.Label(parent, text=status, bg=bg, fg=fg, font=F(9, True), padx=10, pady=2)


def labeled_entry(parent, label, var=None, show=None, bg=WHITE):
    """Label + input. Returns the Entry. Use set_error(entry, True) for the error state."""
    tk.Label(parent, text=label, bg=bg, fg=INK, font=F(10, True), anchor="w").pack(fill="x", pady=(12, 4))
    e = tk.Entry(parent, textvariable=var, show=show or "", font=F(11), relief="flat", bd=0,
                 bg=WHITE, fg=INK, insertbackground=INK, highlightthickness=1,
                 highlightbackground=BORDER, highlightcolor=INK)
    e.pack(fill="x", ipady=9)
    e._err = False
    e.bind("<Enter>", lambda ev: None if e._err else e.config(highlightbackground=MUTED))
    e.bind("<Leave>", lambda ev: e.config(highlightbackground=ERR if e._err else BORDER))
    return e


def labeled_combo(parent, label, var, values, bg=WHITE, readonly=False):
    tk.Label(parent, text=label, bg=bg, fg=INK, font=F(10, True), anchor="w").pack(fill="x", pady=(12, 4))
    c = ttk.Combobox(parent, textvariable=var, values=values, font=F(11),
                     state="readonly" if readonly else "normal")
    c.pack(fill="x")
    return c


def set_error(entry, on):
    entry._err = on
    entry.config(highlightbackground=ERR if on else BORDER, highlightcolor=ERR if on else INK)


def kv(parent, label, value="", status=None, bg=WHITE):
    """One 'label ........ value' row. Returns the row; row.val is the value Label."""
    row = tk.Frame(parent, bg=bg)
    row.pack(fill="x", pady=7)
    tk.Label(row, text=label, bg=bg, fg=MUTED, font=F(10)).pack(side="left")
    row.val = None
    if status:
        pill(row, status).pack(side="right")
    else:
        row.val = tk.Label(row, text=value, bg=bg, fg=INK, font=F(10, True), wraplength=300, justify="right")
        row.val.pack(side="right")
    tk.Frame(parent, bg=BORDER, height=1).pack(fill="x")
    return row


def make_table(parent, columns, height=12):
    """columns = [(id, heading, width)]. Returns (frame, treeview)."""
    box = tk.Frame(parent, bg=WHITE, highlightthickness=1, highlightbackground=BORDER)
    tree = ttk.Treeview(box, columns=[c[0] for c in columns], show="headings", height=height, selectmode="browse")
    for cid, head, w in columns:
        tree.heading(cid, text=head, anchor="w")
        tree.column(cid, width=w, anchor="w", stretch=True)
    sb = ttk.Scrollbar(box, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=sb.set)
    tree.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    tree.tag_configure("Cancelled", foreground=MUTED)
    return box, tree


def modal(app, title, w, h):
    """Centered pop-up window that blocks the main window until closed."""
    top = tk.Toplevel(app)
    top.title(title)
    top.configure(bg=WHITE)
    top.transient(app)
    top.resizable(False, False)
    x = app.winfo_rootx() + max((app.winfo_width() - w) // 2, 0)
    y = app.winfo_rooty() + max((app.winfo_height() - h) // 2, 0)
    top.geometry(f"{w}x{h}+{x}+{y}")
    top.update_idletasks()
    try:
        top.wait_visibility()
        top.grab_set()
    except tk.TclError:
        pass
    return top


class ScrollFrame(tk.Frame):
    """A vertically scrolling area. Put widgets in .inner"""
    def __init__(self, parent, bg=BG):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        sb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(win, width=e.width))
        self.canvas.configure(yscrollcommand=sb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.canvas.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", self._wheel))
        self.canvas.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

    def _wheel(self, e):
        self.canvas.yview_scroll(int(-e.delta / 120), "units")


def find_image():
    """Look for the login background picture. Returns a path, or None.
    Checks static/taxi.png, taxi.png, the parent folder, then any png/jpg inside static/."""
    import glob
    names = [os.path.join(HERE, "static", "taxi.png"), os.path.join(HERE, "taxi.png"),
             os.path.join(HERE, "..", "static", "taxi.png"), os.path.join(HERE, "..", "taxi.png")]
    for ext in ("png", "jpg", "jpeg"):
        names += sorted(glob.glob(os.path.join(HERE, "static", "*." + ext)))
        names += sorted(glob.glob(os.path.join(HERE, "*." + ext)))
    for p in names:
        if os.path.isfile(p):
            return os.path.abspath(p)
    return None


VEHICLE_TYPES = ["Sedan", "Hatchback", "SUV", "Van", "Motorbike / Scooter"]


def vehicle_inputs(parent, values=None):
    """The vehicle detail inputs (stacked). Returns {column name: StringVar}."""
    v = values or {}
    out = {k: tk.StringVar(value=v.get(k) or "") for k in
           ("vehicle_model", "vehicle_plate", "license_no", "vehicle_type", "vehicle_color")}
    labeled_entry(parent, "Vehicle model (e.g. Toyota Corolla)", out["vehicle_model"])
    labeled_entry(parent, "Number plate (e.g. BA 1 KHA 1234)", out["vehicle_plate"])
    labeled_entry(parent, "Driving licence number", out["license_no"])
    labeled_combo(parent, "Vehicle type", out["vehicle_type"], VEHICLE_TYPES, readonly=True)
    labeled_entry(parent, "Colour", out["vehicle_color"])
    return out


def read_vehicle(vars_):
    d = {k: v.get().strip() for k, v in vars_.items()}
    d["vehicle_plate"] = d["vehicle_plate"].upper()
    return d


def background(w, h):
    """Return (photo, message). The picture is cropped to fill w x h and darkened a little.
    If something is wrong, photo is None and message explains what."""
    path = find_image()
    if not path:
        return None, "Background picture not found. Put taxi.png in:  " + os.path.join(HERE, "static")
    try:
        if HAVE_PIL:
            if _base["img"] is None:
                _base["img"] = Image.open(path).convert("RGB")
            img = ImageOps.fit(_base["img"], (max(w, 1), max(h, 1)), Image.BILINEAR)
            img = Image.blend(img, Image.new("RGB", img.size, (27, 26, 23)), 0.35)
            return ImageTk.PhotoImage(img), ""
        return tk.PhotoImage(file=path), "Install Pillow for a full-size picture:  pip install pillow"
    except Exception as ex:
        return None, f"Could not load background picture: {ex}"