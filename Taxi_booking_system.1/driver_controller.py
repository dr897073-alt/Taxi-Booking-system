"""driver_controller.py - Driver screens: My trips (customer details, mark completed, history) and Profile."""
import tkinter as tk
from datetime import date, timedelta
import database as db
import styles as S
from styles import F


def confirm_complete(app, b, done):
    top = S.modal(app, "Complete trip", 460, 280)
    tk.Label(top, text="Mark this trip as completed?", bg=S.WHITE, fg=S.INK, font=F(17, True)).pack(anchor="w", padx=28, pady=(26, 8))
    tk.Label(top, text=f"{b['cname']}\n{b['pickup']} to {b['dropoff']}\n{b['date']} at {b['time']}",
             bg=S.WHITE, fg=S.MUTED, font=F(11), justify="left").pack(anchor="w", padx=28)

    def ok():
        db.run("UPDATE bookings SET status='Completed' WHERE id=? AND driver_id=?", (b["id"], app.user["id"]))
        top.destroy()
        done()
        app.toast("Trip marked as completed")

    row = tk.Frame(top, bg=S.WHITE)
    row.pack(fill="x", padx=28, pady=22)
    S.Btn(row, "Mark completed", ok).pack(side="left")
    S.Btn(row, "Not yet", top.destroy, "outlined").pack(side="left", padx=10)


def trip_card(app, parent, x, today, render):
    c = S.card(parent, pad=16)
    c.pack(fill="x", pady=4, padx=(0, 12))
    left = tk.Frame(c, bg=S.WHITE, width=110, height=58)
    left.pack(side="left")
    left.pack_propagate(False)
    tk.Label(left, text=x["time"], bg=S.WHITE, fg=S.INK, font=F(20, True), anchor="w").pack(anchor="w")
    tk.Label(left, text=x["date"], bg=S.WHITE, fg=S.MUTED, font=F(9)).pack(anchor="w")
    mid = tk.Frame(c, bg=S.WHITE)
    mid.pack(side="left", fill="x", expand=True, padx=(10, 0))
    tk.Label(mid, text=x["cname"], bg=S.WHITE, fg=S.INK, font=F(11, True), anchor="w").pack(fill="x")
    tk.Label(mid, text=f"Phone: {x['cphone'] or '-'}", bg=S.WHITE, fg=S.MUTED, font=F(10), anchor="w").pack(fill="x")
    tk.Label(mid, text=f"{x['pickup']}   to   {x['dropoff']}", bg=S.WHITE, fg=S.INK, font=F(10), anchor="w").pack(fill="x")
    right = tk.Frame(c, bg=S.WHITE)
    right.pack(side="right")
    S.pill(right, x["st"]).pack(anchor="e")
    if x["st"] == "Assigned" and x["date"] <= today:
        S.Btn(right, "Mark completed", lambda: confirm_complete(app, x, render), small=True).pack(anchor="e", pady=(8, 0))


def page_trips(app, parent):
    u = app.user
    state = {"tab": "upcoming"}
    holder = tk.Frame(parent, bg=S.BG)
    holder.pack(fill="both", expand=True)

    def render():
        for w in holder.winfo_children():
            w.destroy()
        today = date.today().isoformat()
        tom = (date.today() + timedelta(1)).isoformat()
        allr = db.rows(db.BOOKING_SQL + "WHERE b.driver_id=? AND b.status!='Cancelled' ORDER BY b.date,b.time", (u["id"],))
        todo = [x for x in allr if x["st"] == "Assigned"]
        done = [x for x in allr if x["st"] == "Completed"][::-1]
        stats = tk.Frame(holder, bg=S.BG)
        stats.pack(fill="x")
        for i, (label, val) in enumerate((("Today", sum(1 for x in todo if x["date"] == today)),
                                          ("Upcoming", len(todo)), ("Completed", len(done)))):
            stats.grid_columnconfigure(i, weight=1, uniform="s")
            card = S.card(stats, pad=14)
            card.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 12, 0))
            tk.Label(card, text=label, bg=S.WHITE, fg=S.MUTED, font=F(10)).pack(anchor="w")
            tk.Label(card, text=str(val), bg=S.WHITE, fg=S.INK, font=F(24, True)).pack(anchor="w")
        strip = S.card(holder, pad=12)
        strip.pack(fill="x", pady=(12, 0))
        if u.get("vehicle_plate"):
            txt = "  ·  ".join(x for x in (u.get("vehicle_color"), u.get("vehicle_model"), u.get("vehicle_type")) if x)
            txt += f"      Plate: {u['vehicle_plate']}"
        else:
            txt = "No vehicle details yet."
        tk.Label(strip, text="🚕  " + txt, bg=S.WHITE, fg=S.INK, font=F(11, True)).pack(side="left")
        S.Btn(strip, "Edit in profile", lambda: app.navigate("profile"), "outlined", small=True).pack(side="right")
        bar = tk.Frame(holder, bg=S.BG)
        bar.pack(fill="x", pady=12)
        for key, label in (("upcoming", "Upcoming"), ("completed", "Completed")):
            on = state["tab"] == key
            t = tk.Label(bar, text=label, bg=S.INK if on else S.WHITE, fg="white" if on else S.INK, font=F(10, True),
                         padx=16, pady=7, cursor="hand2", highlightthickness=1,
                         highlightbackground=S.INK if on else S.BORDER)
            t.pack(side="left", padx=(0, 8))
            t.bind("<Button-1>", lambda e, k=key: (state.update(tab=k), render()))
        if state["tab"] == "upcoming":
            groups = (("Overdue", [x for x in todo if x["date"] < today]), ("Today", [x for x in todo if x["date"] == today]),
                      ("Tomorrow", [x for x in todo if x["date"] == tom]), ("Later", [x for x in todo if x["date"] > tom]))
            empty = "No trips assigned yet."
        else:
            groups = (("Completed trips", done),)
            empty = "No completed trips yet."
        if not any(g[1] for g in groups):
            box = S.card(holder, pad=36)
            box.pack(fill="x")
            tk.Label(box, text=empty, bg=S.WHITE, fg=S.INK, font=F(16, True)).pack()
            return
        sf = S.ScrollFrame(holder)
        sf.pack(fill="both", expand=True)
        for name, items in groups:
            if items:
                tk.Label(sf.inner, text=name, bg=S.BG, fg=S.INK, font=F(14, True)).pack(anchor="w", pady=(8, 6))
                for x in items:
                    trip_card(app, sf.inner, x, today, render)

    render()


def page_profile(app, parent):
    u = app.user
    parent.grid_columnconfigure(0, weight=1, uniform="p")
    parent.grid_columnconfigure(1, weight=1, uniform="p")
    left = S.card(parent)
    left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
    right = S.card(parent)
    right.grid(row=0, column=1, sticky="nsew")
    tk.Label(left, text="Personal details", bg=S.WHITE, fg=S.INK, font=F(14, True)).pack(anchor="w")
    f = {k: S.labeled_entry(left, label, tk.StringVar(value=u.get(k) or ""))
         for k, label in (("name", "Name"), ("phone", "Phone"), ("email", "Email"), ("address", "Address"))}
    pw = S.labeled_entry(left, "New password (leave empty to keep the current one)", show="•")
    tk.Label(right, text="Vehicle details", bg=S.WHITE, fg=S.INK, font=F(14, True)).pack(anchor="w")
    veh = S.vehicle_inputs(right, u)
    err = tk.Label(parent, text="", bg=S.BG, fg=S.ERR, font=F(10), anchor="w")
    err.grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 0))

    def save():
        d = {k: e.get().strip() for k, e in f.items()}
        d["email"] = d["email"].lower()
        v, newpw = S.read_vehicle(veh), pw.get()
        if not d["name"] or not d["phone"] or "@" not in d["email"]:
            return err.config(text="Name, phone and a valid email are required.")
        if newpw and len(newpw) < 6:
            return err.config(text="The new password must be at least 6 characters.")
        msg = db.vehicle_error(v, u["id"])
        if msg:
            return err.config(text=msg)
        try:
            db.run("UPDATE users SET name=?,phone=?,email=?,address=?,vehicle_model=?,vehicle_plate=?,vehicle_type=?,"
                   "vehicle_color=?,license_no=? WHERE id=?",
                   (d["name"], d["phone"], d["email"], d["address"], v["vehicle_model"], v["vehicle_plate"],
                    v["vehicle_type"], v["vehicle_color"], v["license_no"], u["id"]))
        except db.IntegrityError:
            return err.config(text="That email is already in use.")
        if newpw:
            db.run("UPDATE users SET pw=? WHERE id=?", (db.hash_pw(newpw), u["id"]))
        u.update(d)
        u.update(v)
        pw.delete(0, "end")
        err.config(text="")
        app.refresh_user()
        app.toast("Profile saved")

    S.Btn(parent, "Save changes", save).grid(row=2, column=0, sticky="w", pady=(10, 0))


PAGES = [
    ("trips", "My trips", "🧭", "My trips", "Your assigned trips, customer details and history.", page_trips),
    ("profile", "Profile", "👤", "Profile", "Your details and vehicle.", page_profile),
]