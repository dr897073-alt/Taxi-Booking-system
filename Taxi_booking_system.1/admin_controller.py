"""admin_controller.py - admin login details + All bookings, Assign driver, Drivers, Customers."""
import tkinter as tk
from tkinter import ttk
from datetime import datetime, timedelta
import database as db
import styles as S
from styles import F

# ===== CHANGE THE ADMIN LOGIN HERE =====
ADMIN_ID = "admin@rideeasy.com"
ADMIN_PASSWORD = "admin123"
ADMIN_NAME = "Administrator"
# =======================================

BOOKING_COLS = [("id", "Trip ID", 75), ("cust", "Customer", 120), ("pickup", "Pickup", 130), ("drop", "Drop-off", 130),
                ("date", "Date", 90), ("time", "Time", 60), ("driver", "Driver", 170), ("st", "Status", 90)]


def availability(b):
    """List of (driver dict, busy text or None) for this booking's time slot."""
    when = datetime.strptime(b["date"] + " " + b["time"], "%Y-%m-%d %H:%M")
    out = []
    for d in db.q("SELECT * FROM users WHERE role='driver' ORDER BY name"):
        busy = None
        for x in db.q("SELECT * FROM bookings WHERE driver_id=? AND status!='Cancelled' AND id!=?", (d["id"], b["id"])):
            w = datetime.strptime(x["date"] + " " + x["time"], "%Y-%m-%d %H:%M")
            if abs((w - when).total_seconds()) < 3600:
                busy = f"Busy {w:%H:%M}-{(w + timedelta(hours=1)):%H:%M}"
        out.append((d, busy))
    return out


def open_assign(app, b, done):
    top = S.modal(app, "Assign driver", 900, 400)
    tk.Label(top, text=f"Assign driver  -  {db.trip_id(b['id'])}", bg=S.WHITE, fg=S.INK, font=F(18, True)
             ).pack(anchor="w", padx=28, pady=(24, 10))
    body = tk.Frame(top, bg=S.WHITE)
    body.pack(fill="both", expand=True, padx=28)
    body.grid_columnconfigure(0, weight=1, uniform="a")
    body.grid_columnconfigure(1, weight=1, uniform="a")
    left = tk.Frame(body, bg=S.WHITE)
    left.grid(row=0, column=0, sticky="nsew", padx=(0, 20))
    tk.Label(left, text="Booking", bg=S.WHITE, fg=S.INK, font=F(13, True)).pack(anchor="w")
    S.kv(left, "Customer", b["cname"])
    S.kv(left, "Pickup", b["pickup"])
    S.kv(left, "Drop-off", b["dropoff"])
    S.kv(left, "When", f"{b['date']} {b['time']}")
    right = tk.Frame(body, bg=S.WHITE)
    right.grid(row=0, column=1, sticky="nsew")
    tk.Label(right, text="Driver", bg=S.WHITE, fg=S.INK, font=F(13, True)).pack(anchor="w")
    avail = availability(b)
    var = tk.StringVar()
    combo = S.labeled_combo(right, "Choose driver", var,
                            [f"{d['name']} ({d.get('vehicle_model') or 'no vehicle'}, {d.get('vehicle_plate') or '-'}) - {busy or 'Available'}"
                             for d, busy in avail], readonly=True)
    err = tk.Label(right, text="", bg=S.WHITE, fg=S.ERR, font=F(9), anchor="w", wraplength=300, justify="left")
    err.pack(fill="x", pady=(8, 0))
    combo.bind("<<ComboboxSelected>>", lambda e: err.config(text=""))

    def assign():
        i = combo.current()
        if i < 0:
            err.config(text="Choose a driver first.")
            return
        driver, busy = avail[i]
        if busy:
            err.config(text="This driver already has a trip at this time. Choose another driver.")
            return
        db.run("UPDATE bookings SET driver_id=?,status='Assigned' WHERE id=?", (driver["id"], b["id"]))
        top.destroy()
        done()
        app.toast("Driver assigned")

    if not avail:
        err.config(text="No drivers yet. Add one on the Drivers page.")
    row = tk.Frame(right, bg=S.WHITE)
    row.pack(fill="x", pady=14)
    S.Btn(row, "Assign driver", assign).pack(side="left")
    S.Btn(row, "Close", top.destroy, "outlined").pack(side="left", padx=10)


def _fill(tree, data):
    for b in data:
        tree.insert("", "end", iid=str(b["id"]), tags=(b["st"],),
                    values=(db.trip_id(b["id"]), b["cname"], b["pickup"], b["dropoff"], b["date"], b["time"],
                            db.driver_label(b) if b["dname"] else "Unassigned", b["st"]))


def _assign_selected(app, tree, data, refresh):
    sel = tree.selection()
    if not sel:
        app.toast("Select a booking in the table first.", "error")
        return
    b = next(x for x in data if str(x["id"]) == sel[0])
    if b["st"] != "Pending":
        app.toast("Select an unassigned (Pending) booking.", "error")
        return
    open_assign(app, b, refresh)


def page_all(app, parent):
    bar = tk.Frame(parent, bg=S.BG)
    bar.pack(fill="x", pady=(0, 12))
    st_var, date_var, q_var = tk.StringVar(value="All statuses"), tk.StringVar(), tk.StringVar()
    ttk.Combobox(bar, textvariable=st_var, state="readonly", width=16, font=F(11),
                 values=["All statuses", "Pending", "Assigned", "Cancelled", "Completed"]).pack(side="left", ipady=4)
    tk.Label(bar, text="Date", bg=S.BG, fg=S.MUTED, font=F(10)).pack(side="left", padx=(16, 4))
    tk.Entry(bar, textvariable=date_var, width=12, font=F(11), relief="flat", highlightthickness=1,
             highlightbackground=S.BORDER, highlightcolor=S.INK).pack(side="left", ipady=7)
    tk.Label(bar, text="Search", bg=S.BG, fg=S.MUTED, font=F(10)).pack(side="left", padx=(16, 4))
    tk.Entry(bar, textvariable=q_var, width=22, font=F(11), relief="flat", highlightthickness=1,
             highlightbackground=S.BORDER, highlightcolor=S.INK).pack(side="left", ipady=7)
    holder = tk.Frame(parent, bg=S.BG)
    holder.pack(fill="both", expand=True)

    def render(*_):
        for w in holder.winfo_children():
            w.destroy()
        data = db.rows(db.BOOKING_SQL + "ORDER BY b.date DESC,b.time DESC")
        s, d, k = st_var.get(), date_var.get().strip(), q_var.get().strip().lower()
        data = [b for b in data if (s == "All statuses" or b["st"] == s) and b["date"].startswith(d) and
                (not k or k in (b["cname"] + b["pickup"] + b["dropoff"] + str(b["dname"])).lower())]
        frame, tree = S.make_table(holder, BOOKING_COLS, height=13)
        frame.pack(fill="both", expand=True)
        _fill(tree, data)
        if not data:
            tk.Label(holder, text="No bookings found.", bg=S.BG, fg=S.MUTED, font=F(11)).pack(pady=12)
        go = lambda *a: _assign_selected(app, tree, data, render)
        tree.bind("<Double-1>", go)
        btn.cmd = go

    btn = S.Btn(bar, "Assign driver", lambda: None, small=True)
    btn.pack(side="right")
    for v in (st_var, date_var, q_var):
        v.trace_add("write", render)
    render()


def page_assign(app, parent):
    holder = tk.Frame(parent, bg=S.BG)
    holder.pack(fill="both", expand=True)

    def render():
        for w in holder.winfo_children():
            w.destroy()
        data = [b for b in db.rows(db.BOOKING_SQL + "ORDER BY b.date,b.time") if b["st"] == "Pending"]
        if not data:
            box = S.card(holder, pad=48)
            box.pack(fill="x")
            tk.Label(box, text="All caught up.", bg=S.WHITE, fg=S.INK, font=F(18, True)).pack()
            tk.Label(box, text="No unassigned bookings.", bg=S.WHITE, fg=S.MUTED, font=F(11)).pack()
            return
        bar = tk.Frame(holder, bg=S.BG)
        bar.pack(fill="x", pady=(0, 12))
        frame, tree = S.make_table(holder, BOOKING_COLS, height=13)
        frame.pack(fill="both", expand=True)
        _fill(tree, data)
        go = lambda *a: _assign_selected(app, tree, data, render)
        S.Btn(bar, "Assign driver", go, small=True).pack(side="right")
        tk.Label(bar, text="Select a booking, then click Assign driver (or double-click it).", bg=S.BG, fg=S.MUTED,
                 font=F(10)).pack(side="left")
        tree.bind("<Double-1>", go)

    render()


def _people(parent, people, drivers=False, height=12):
    cols = [("name", "Name", 150), ("phone", "Phone", 110), ("email", "Email", 200)]
    if drivers:
        cols += [("vehicle", "Vehicle", 200), ("plate", "Number plate", 110)]
    cols.append(("n", "Trips", 60))
    frame, tree = S.make_table(parent, cols, height=height)
    frame.pack(fill="both", expand=True)
    for p in people:
        vals = [p["name"], p["phone"] or "", p["email"]]
        if drivers:
            kind = f"({p['vehicle_type']})" if p.get("vehicle_type") else ""
            vehicle = " ".join(x for x in (p.get("vehicle_color"), p.get("vehicle_model"), kind) if x)
            vals += [vehicle or "Not added", p.get("vehicle_plate") or ""]
        vals.append(p["n"])
        tree.insert("", "end", values=vals)


def page_drivers(app, parent):
    form = S.card(parent, pad=18)
    form.pack(fill="x", pady=(0, 12))
    tk.Label(form, text="Add driver", bg=S.WHITE, fg=S.INK, font=F(15, True)).pack(anchor="w")
    f, veh = {}, {k: tk.StringVar() for k in ("vehicle_model", "vehicle_plate", "license_no", "vehicle_type", "vehicle_color")}

    def row(spec):
        grid = tk.Frame(form, bg=S.WHITE)
        grid.pack(fill="x")
        for i, (k, label, show) in enumerate(spec):
            col = tk.Frame(grid, bg=S.WHITE)
            col.grid(row=0, column=i, sticky="ew", padx=(0, 12 if i < len(spec) - 1 else 0))
            grid.grid_columnconfigure(i, weight=1, uniform="d")
            if k == "vehicle_type":
                S.labeled_combo(col, label, veh[k], S.VEHICLE_TYPES, readonly=True)
            elif k in veh:
                S.labeled_entry(col, label, veh[k])
            else:
                f[k] = S.labeled_entry(col, label, show=show)

    row((("name", "Name", None), ("phone", "Phone", None), ("email", "Email (login)", None), ("password", "Password", "•")))
    row((("vehicle_model", "Vehicle model", None), ("vehicle_plate", "Number plate", None),
         ("license_no", "Licence no.", None), ("vehicle_type", "Vehicle type", None), ("vehicle_color", "Colour", None)))
    err = tk.Label(form, text="", bg=S.WHITE, fg=S.ERR, font=F(9), anchor="w")
    err.pack(fill="x", pady=(6, 0))

    def add():
        d = {k: e.get().strip() for k, e in f.items()}
        v = S.read_vehicle(veh)
        if not d["name"] or not d["phone"] or "@" not in d["email"] or len(d["password"]) < 4:
            err.config(text="Enter name, phone, a valid email and a password (min 4 characters).")
            return
        msg = db.vehicle_error(v)
        if msg:
            err.config(text=msg)
            return
        try:
            db.run("INSERT INTO users(role,name,email,phone,pw,vehicle_model,vehicle_plate,vehicle_type,vehicle_color,license_no)"
                   " VALUES('driver',?,?,?,?,?,?,?,?,?)",
                   (d["name"], d["email"].lower(), d["phone"], db.hash_pw(d["password"]), v["vehicle_model"],
                    v["vehicle_plate"], v["vehicle_type"], v["vehicle_color"], v["license_no"]))
        except db.IntegrityError:
            err.config(text="That email is already registered.")
            return
        app.navigate("drivers")
        app.toast("Driver added")

    S.Btn(form, "Add driver", add, small=True).pack(anchor="w", pady=(6, 0))
    _people(parent, db.q("SELECT u.*,(SELECT COUNT(*) FROM bookings WHERE driver_id=u.id) n "
                         "FROM users u WHERE role='driver' ORDER BY name"), drivers=True, height=5)


def page_customers(app, parent):
    _people(parent, db.q("SELECT u.*,(SELECT COUNT(*) FROM bookings WHERE customer_id=u.id) n "
                         "FROM users u WHERE role='customer' ORDER BY name"))


PAGES = [
    ("all", "All bookings", "📋", "All bookings", "Every booking in the system.", page_all),
    ("assign", "Assign driver", "📌", "Assign driver", "Bookings waiting for a driver.", page_assign),
    ("drivers", "Drivers", "🚖", "Drivers", "Add drivers and see their workload.", page_drivers),
    ("customers", "Customers", "👥", "Customers", "Everyone who has registered.", page_customers),
]