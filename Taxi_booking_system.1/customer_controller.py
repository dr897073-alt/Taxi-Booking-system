"""customer_controller.py - Dashboard, Book a taxi, My bookings (edit/cancel), Profile."""
import tkinter as tk
from tkinter import ttk
from datetime import datetime, date
import database as db
import styles as S
from styles import F

TIMES = [f"{h:02d}:{m:02d}" for h in range(24) for m in (0, 15, 30, 45)]


class BookingForm(tk.Frame):
    """Pickup, drop-off, date and time. validate() returns a dict, or None after showing an error."""
    def __init__(self, parent, values=None, on_change=None):
        super().__init__(parent, bg=S.WHITE)
        v = values or {}
        self.vars = {k: tk.StringVar(value=v.get(k, "")) for k in ("pickup", "dropoff", "date", "time")}
        self.pickup = S.labeled_entry(self, "Pickup location", self.vars["pickup"])
        self.dropoff = S.labeled_entry(self, "Drop-off location", self.vars["dropoff"])
        row = tk.Frame(self, bg=S.WHITE)
        row.pack(fill="x")
        left, right = tk.Frame(row, bg=S.WHITE), tk.Frame(row, bg=S.WHITE)
        left.pack(side="left", fill="x", expand=True, padx=(0, 8))
        right.pack(side="left", fill="x", expand=True)
        self.date = S.labeled_entry(left, "Date (YYYY-MM-DD)", self.vars["date"])
        S.labeled_combo(right, "Time (HH:MM)", self.vars["time"], TIMES)
        self.error = tk.Label(self, text="", bg=S.WHITE, fg=S.ERR, font=F(9), anchor="w",
                              wraplength=380, justify="left")
        self.error.pack(fill="x", pady=(8, 0))
        if on_change:
            for var in self.vars.values():
                var.trace_add("write", lambda *a: on_change())

    def _fail(self, msg, mark_date=False):
        self.error.config(text=msg)
        S.set_error(self.date, mark_date)
        return None

    def validate(self):
        d = {k: v.get().strip() for k, v in self.vars.items()}
        S.set_error(self.date, False)
        if not d["pickup"] or not d["dropoff"]:
            return self._fail("Enter the pickup and drop-off locations.")
        try:
            when = datetime.strptime(d["date"] + " " + d["time"], "%Y-%m-%d %H:%M")
        except ValueError:
            return self._fail("Enter the date as YYYY-MM-DD and the time as HH:MM (e.g. 2026-12-20 and 14:30).", True)
        if when <= datetime.now():
            return self._fail("Date and time must be in the future.", True)
        self.error.config(text="")
        d["date"], d["time"] = when.strftime("%Y-%m-%d"), when.strftime("%H:%M")
        return d


# ------------------------------------------------------------------ dashboard
def page_dashboard(app, parent):
    now = datetime.now()
    up = db.rows(db.BOOKING_SQL + "WHERE b.customer_id=? AND b.status!='Cancelled' "
                 "AND (b.date>? OR (b.date=? AND b.time>=?)) ORDER BY b.date,b.time",
                 (app.user["id"], date.today().isoformat(), date.today().isoformat(), now.strftime("%H:%M")))
    top = tk.Frame(parent, bg=S.BG)
    top.pack(fill="x")
    top.grid_columnconfigure(0, weight=2)
    top.grid_columnconfigure(1, weight=1)
    hero = S.card(top, bg=S.YELLOW, pad=28)
    hero.grid(row=0, column=0, sticky="nsew", padx=(0, 20))
    tk.Label(hero, text="Book a taxi", bg=S.YELLOW, fg=S.INK, font=F(24, True)).pack(anchor="w")
    tk.Label(hero, text="Pick a time and place, we handle the rest.", bg=S.YELLOW, fg=S.INK, font=F(11)).pack(anchor="w", pady=(4, 14))
    S.Btn(hero, "Book now", lambda: app.navigate("book"), "dark").pack(anchor="w")
    cnt = S.card(top)
    cnt.grid(row=0, column=1, sticky="nsew")
    tk.Label(cnt, text="Upcoming trips", bg=S.WHITE, fg=S.MUTED, font=F(10)).pack(anchor="w")
    tk.Label(cnt, text=str(len(up)), bg=S.WHITE, fg=S.INK, font=F(40, True)).pack(anchor="w")
    nxt = S.card(parent)
    nxt.pack(fill="x", pady=(20, 0))
    tk.Label(nxt, text="Next trip", bg=S.WHITE, fg=S.INK, font=F(15, True)).pack(anchor="w", pady=(0, 6))
    if up:
        b = up[0]
        S.kv(nxt, "Pickup", b["pickup"])
        S.kv(nxt, "Drop-off", b["dropoff"])
        S.kv(nxt, "Date", b["date"])
        S.kv(nxt, "Time", b["time"])
        if b["dname"]:
            S.kv(nxt, "Driver", db.driver_label(b))
            S.kv(nxt, "Vehicle", " ".join(x for x in (b["dcolor"], b["dmodel"]) if x) or "-")
        S.kv(nxt, "Status", status=b["st"])
    else:
        tk.Label(nxt, text="No upcoming trips.", bg=S.WHITE, fg=S.MUTED, font=F(11)).pack(anchor="w")


# ------------------------------------------------------------------ book a taxi
def page_book(app, parent):
    parent.grid_columnconfigure(0, weight=2, uniform="c")
    parent.grid_columnconfigure(1, weight=1, uniform="c")
    left = S.card(parent)
    left.grid(row=0, column=0, sticky="nsew", padx=(0, 20))
    right = S.card(parent)
    right.grid(row=0, column=1, sticky="nsew")
    tk.Label(right, text="Trip summary", bg=S.WHITE, fg=S.INK, font=F(15, True)).pack(anchor="w", pady=(0, 6))
    rows = {k: S.kv(right, label, "-") for k, label in
            (("pickup", "Pickup"), ("dropoff", "Drop-off"), ("date", "Date"), ("time", "Time"))}

    def update():
        for k, r in rows.items():
            r.val.config(text=form.vars[k].get().strip() or "-")

    form = BookingForm(left, on_change=update)
    form.pack(fill="x")

    def confirm():
        d = form.validate()
        if not d:
            return
        db.run("INSERT INTO bookings(customer_id,pickup,dropoff,date,time) VALUES(?,?,?,?,?)",
               (app.user["id"], d["pickup"], d["dropoff"], d["date"], d["time"]))
        app.navigate("bookings")
        app.toast("Booking confirmed")

    S.Btn(left, "Confirm booking", confirm).pack(anchor="w", pady=(8, 0))


# ------------------------------------------------------------------ my bookings
def open_edit(app, b, done):
    top = S.modal(app, "Edit booking", 480, 470)
    tk.Label(top, text="Edit booking", bg=S.WHITE, fg=S.INK, font=F(18, True)).pack(anchor="w", padx=28, pady=(24, 0))
    form = BookingForm(top, b)
    form.pack(fill="x", padx=28)

    def save():
        d = form.validate()
        if not d:
            return
        db.run("UPDATE bookings SET pickup=?,dropoff=?,date=?,time=?,driver_id=NULL,status='Pending' WHERE id=?",
               (d["pickup"], d["dropoff"], d["date"], d["time"], b["id"]))
        top.destroy()
        done()
        app.toast("Booking updated")

    row = tk.Frame(top, bg=S.WHITE)
    row.pack(fill="x", padx=28, pady=18)
    S.Btn(row, "Save changes", save).pack(side="left")
    S.Btn(row, "Keep booking", top.destroy, "outlined").pack(side="left", padx=10)


def open_cancel(app, b, done):
    top = S.modal(app, "Cancel trip", 460, 240)
    tk.Label(top, text="Cancel this trip?", bg=S.WHITE, fg=S.INK, font=F(18, True)).pack(anchor="w", padx=28, pady=(26, 6))
    tk.Label(top, text=f"{b['pickup']} to {b['dropoff']}\n{b['date']} at {b['time']}", bg=S.WHITE, fg=S.MUTED,
             font=F(11), justify="left").pack(anchor="w", padx=28)

    def confirm():
        db.run("UPDATE bookings SET status='Cancelled' WHERE id=? AND customer_id=?", (b["id"], app.user["id"]))
        top.destroy()
        done()
        app.toast("Trip cancelled")

    row = tk.Frame(top, bg=S.WHITE)
    row.pack(fill="x", padx=28, pady=22)
    S.Btn(row, "Cancel trip", confirm, "danger").pack(side="left")
    S.Btn(row, "Keep trip", top.destroy, "outlined").pack(side="left", padx=10)


def page_bookings(app, parent):
    state = {"tab": "all"}
    holder = tk.Frame(parent, bg=S.BG)
    holder.pack(fill="both", expand=True)

    def render():
        for w in holder.winfo_children():
            w.destroy()
        data = db.rows(db.BOOKING_SQL + "WHERE b.customer_id=? ORDER BY b.date DESC,b.time DESC", (app.user["id"],))
        if state["tab"] == "upcoming":
            data = [b for b in data if b["st"] in ("Pending", "Assigned")]
        elif state["tab"] == "cancelled":
            data = [b for b in data if b["st"] == "Cancelled"]
        bar = tk.Frame(holder, bg=S.BG)
        bar.pack(fill="x", pady=(0, 12))
        for key, label in (("all", "All"), ("upcoming", "Upcoming"), ("cancelled", "Cancelled")):
            on = state["tab"] == key
            t = tk.Label(bar, text=label, bg=S.INK if on else S.WHITE, fg="white" if on else S.INK,
                         font=F(10, True), padx=16, pady=7, cursor="hand2", highlightthickness=1,
                         highlightbackground=S.INK if on else S.BORDER)
            t.pack(side="left", padx=(0, 8))
            t.bind("<Button-1>", lambda e, k=key: (state.update(tab=k), render()))
        if not data:
            box = S.card(holder, pad=48)
            box.pack(fill="x")
            tk.Label(box, text="No bookings yet.", bg=S.WHITE, fg=S.INK, font=F(18, True)).pack()
            tk.Label(box, text="Book your first taxi.", bg=S.WHITE, fg=S.MUTED, font=F(11)).pack(pady=(4, 14))
            S.Btn(box, "Book a taxi", lambda: app.navigate("book")).pack()
            return
        frame, tree = S.make_table(holder, [("id", "Trip ID", 80), ("pickup", "Pickup", 170), ("drop", "Drop-off", 170),
                                            ("date", "Date", 100), ("time", "Time", 70), ("driver", "Driver", 200),
                                            ("st", "Status", 100)], height=12)

        def selected():
            sel = tree.selection()
            if not sel:
                app.toast("Select a booking in the table first.", "error")
                return None
            return next(b for b in data if str(b["id"]) == sel[0])

        def act(fn):
            b = selected()
            if not b:
                return
            if b["st"] not in ("Pending", "Assigned"):
                app.toast("Only upcoming trips can be changed.", "error")
                return
            if datetime.strptime(b["date"] + " " + b["time"], "%Y-%m-%d %H:%M") <= datetime.now():
                app.toast("This trip time has already passed.", "error")
                return
            fn(app, b, render)

        S.Btn(bar, "Cancel", lambda: act(open_cancel), "danger", small=True).pack(side="right")
        S.Btn(bar, "Edit", lambda: act(open_edit), "outlined", small=True).pack(side="right", padx=8)
        frame.pack(fill="both", expand=True)
        for b in data:
            tree.insert("", "end", iid=str(b["id"]), tags=(b["st"],),
                        values=(db.trip_id(b["id"]), b["pickup"], b["dropoff"], b["date"], b["time"],
                                db.driver_label(b), b["st"]))
        tree.bind("<Double-1>", lambda e: act(open_edit))

    render()


# ------------------------------------------------------------------ profile
def page_profile(app, parent):
    box = S.card(parent)
    box.pack(anchor="nw")
    tk.Frame(box, width=460, height=1, bg=S.WHITE).pack()
    u = app.user
    f = {}
    for key, label in (("name", "Name"), ("address", "Address"), ("phone", "Phone"), ("email", "Email")):
        f[key] = S.labeled_entry(box, label, tk.StringVar(value=u.get(key) or ""))
    err = tk.Label(box, text="", bg=S.WHITE, fg=S.ERR, font=F(9), anchor="w")
    err.pack(fill="x", pady=(8, 0))

    def save():
        d = {k: e.get().strip() for k, e in f.items()}
        if not d["name"] or not d["phone"] or "@" not in d["email"]:
            err.config(text="Name, phone and a valid email are required.")
            return
        try:
            db.run("UPDATE users SET name=?,address=?,phone=?,email=? WHERE id=?",
                   (d["name"], d["address"], d["phone"], d["email"].lower(), u["id"]))
        except db.IntegrityError:
            err.config(text="That email is already in use.")
            return
        u.update(d)
        u["email"] = d["email"].lower()
        err.config(text="")
        app.refresh_user()
        app.toast("Profile saved")

    S.Btn(box, "Save changes", save).pack(anchor="w", pady=(6, 0))


# key, sidebar label, icon, page title, subtitle, builder
PAGES = [
    ("dashboard", "Dashboard", "🏠", lambda app: f"Hi, {app.user['name'].split()[0]}", "Where are we going today?", page_dashboard),
    ("book", "Book a taxi", "🚕", "Book a taxi", "Tell us where and when.", page_book),
    ("bookings", "My bookings", "📋", "My bookings", "Edit or cancel upcoming trips.", page_bookings),
    ("profile", "Profile", "👤", "Profile", "Keep your details up to date.", page_profile),
]