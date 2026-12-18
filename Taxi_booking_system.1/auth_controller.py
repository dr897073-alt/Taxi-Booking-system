"""auth_controller.py - login and register screens (Customer / Driver / Admin)."""
import tkinter as tk
import database as db
import styles as S
from styles import F
import admin_controller


def attempt_login(role, ident, pw):
    """Return the user dict if the details are right, else None."""
    if role == "admin":
        if ident == admin_controller.ADMIN_ID and pw == admin_controller.ADMIN_PASSWORD:
            return {"id": 0, "role": "admin", "name": admin_controller.ADMIN_NAME,
                    "email": ident, "phone": "", "address": ""}
        return None
    u = db.one("SELECT * FROM users WHERE email=? AND role=?", (ident.lower(), role))
    if u and db.check_pw(u["pw"], pw):
        return u
    return None


class AuthScreen(tk.Frame):
    """Full-window taxi photo with a white card on the right."""
    def __init__(self, app, tagline):
        super().__init__(app, bg=S.INK)
        self.app = app
        self.canvas = tk.Canvas(self, highlightthickness=0, bg=S.INK)
        self.canvas.pack(fill="both", expand=True)
        self.bg_id = self.canvas.create_image(0, 0, anchor="center")
        self.msg_id = self.canvas.create_text(20, 16, anchor="nw", fill="#FFC21A", font=F(10, True), text="")
        self.tag_id = self.canvas.create_text(50, 0, text=tagline, anchor="sw", fill="white", font=F(30, True))
        self.card = tk.Frame(self.canvas, bg=S.WHITE, padx=36, pady=28)
        self.win = self.canvas.create_window(0, 0, window=self.card, anchor="center")
        tk.Frame(self.card, width=380, height=1, bg=S.WHITE).pack()
        self.photo, self.size = None, None
        self.canvas.bind("<Configure>", self._resize)

    def _resize(self, e):
        w, h = e.width, e.height
        if self.size != (w, h):
            self.size = (w, h)
            self.photo, note = S.background(w, h)
            self.canvas.itemconfig(self.msg_id, text=note)
            if self.photo:
                self.canvas.itemconfig(self.bg_id, image=self.photo)
            self.canvas.coords(self.bg_id, w // 2, h // 2)
        self.reposition()

    def reposition(self):
        """Keep the card on the right (and fully visible), even when it gets wider."""
        if not self.size:
            return
        w, h = self.size
        rw = self.card.winfo_reqwidth()
        cx = max(w - rw // 2 - 50 if w >= 1000 else w // 2, rw // 2 + 10)
        self.canvas.coords(self.win, cx, h // 2)
        self.canvas.coords(self.tag_id, 50, h - 50)
        self.canvas.itemconfig(self.tag_id, state="normal" if cx - rw // 2 > 620 else "hidden")


class LoginScreen(AuthScreen):
    def __init__(self, app, role="customer"):
        super().__init__(app, "Your ride, one tap away.")
        c = self.card
        tk.Label(c, text="🚕  RideEasy", bg=S.WHITE, fg=S.INK, font=F(16, True)).pack(anchor="w")
        tk.Label(c, text="Welcome back", bg=S.WHITE, fg=S.INK, font=F(22, True)).pack(anchor="w", pady=(14, 0))
        tk.Label(c, text="Log in as:", bg=S.WHITE, fg=S.MUTED, font=F(10)).pack(anchor="w", pady=(2, 6))
        self.role = tk.StringVar(value=role)
        row = tk.Frame(c, bg=S.WHITE)
        row.pack(fill="x")
        for r in ("customer", "driver", "admin"):
            tk.Radiobutton(row, text=r.capitalize(), variable=self.role, value=r, indicatoron=0,
                           bg=S.WHITE, fg=S.INK, selectcolor=S.YELLOW, activebackground=S.BG,
                           font=F(10, True), padx=14, pady=8, relief="solid", bd=1
                           ).pack(side="left", expand=True, fill="x", padx=2)
        self.email = S.labeled_entry(c, "Email / ID")
        self.pw = S.labeled_entry(c, "Password", show="•")
        self.err = tk.Label(c, text="", bg=S.WHITE, fg=S.ERR, font=F(9), anchor="w", wraplength=380, justify="left")
        self.err.pack(fill="x", pady=(8, 0))
        S.Btn(c, "Log in", self.submit).pack(fill="x", pady=(8, 0))
        link = tk.Label(c, text="New customer?  Create an account", bg=S.WHITE, fg=S.INK,
                        font=F(10, True), cursor="hand2")
        link.pack(pady=(16, 0))
        link.bind("<Button-1>", lambda e: app.show_register())
        for e in (self.email, self.pw):
            e.bind("<Return>", lambda ev: self.submit())
        self.email.focus_set()

    def submit(self):
        ident, pw = self.email.get().strip(), self.pw.get()
        if not ident or not pw:
            self.err.config(text="Enter your email / ID and password.")
            return
        try:
            user = attempt_login(self.role.get(), ident, pw)
        except Exception as ex:
            self.err.config(text=f"Database error: {ex}")
            return
        if user:
            self.app.login(user)
        else:
            self.err.config(text="Wrong ID or password for this role.")


class RegisterScreen(AuthScreen):
    """Customers and drivers register here. Choosing Driver adds the vehicle details."""
    def __init__(self, app):
        super().__init__(app, "Join RideEasy.")
        c = self.card
        c.config(pady=20)
        tk.Label(c, text="🚕  RideEasy", bg=S.WHITE, fg=S.INK, font=F(16, True)).pack(anchor="w")
        tk.Label(c, text="Create account", bg=S.WHITE, fg=S.INK, font=F(22, True)).pack(anchor="w", pady=(8, 0))
        tk.Label(c, text="Register as:", bg=S.WHITE, fg=S.MUTED, font=F(10)).pack(anchor="w", pady=(2, 6))
        self.role = tk.StringVar(value="customer")
        row = tk.Frame(c, bg=S.WHITE)
        row.pack(fill="x")
        for r in ("customer", "driver"):
            tk.Radiobutton(row, text=r.capitalize(), variable=self.role, value=r, indicatoron=0, command=self.toggle,
                           bg=S.WHITE, fg=S.INK, selectcolor=S.YELLOW, activebackground=S.BG,
                           font=F(10, True), padx=14, pady=6, relief="solid", bd=1
                           ).pack(side="left", expand=True, fill="x", padx=2)
        cols = tk.Frame(c, bg=S.WHITE)
        cols.pack(fill="x")
        self.left = tk.Frame(cols, bg=S.WHITE)
        self.left.grid(row=0, column=0, sticky="n")
        tk.Frame(self.left, width=380, height=1, bg=S.WHITE).pack()
        self.f = {}
        for key, label, show in (("name", "Full name", None), ("email", "Email", None), ("phone", "Phone", None),
                                 ("address", "Address", None), ("password", "Password (min 6 characters)", "•")):
            self.f[key] = S.labeled_entry(self.left, label, show=show)
        self.right = tk.Frame(cols, bg=S.WHITE)
        tk.Frame(self.right, width=380, height=1, bg=S.WHITE).pack()
        tk.Label(self.right, text="Vehicle details", bg=S.WHITE, fg=S.INK, font=F(13, True)).pack(anchor="w", pady=(12, 0))
        self.vehicle = S.vehicle_inputs(self.right)
        self.err = tk.Label(c, text="", bg=S.WHITE, fg=S.ERR, font=F(9), anchor="w", wraplength=380, justify="left")
        self.err.pack(fill="x", pady=(8, 0))
        S.Btn(c, "Register", self.submit).pack(fill="x", pady=(8, 0))
        link = tk.Label(c, text="Have an account?  Log in", bg=S.WHITE, fg=S.INK, font=F(10, True), cursor="hand2")
        link.pack(pady=(12, 0))
        link.bind("<Button-1>", lambda e: app.show_login())
        self.f["name"].focus_set()

    def toggle(self):
        if self.role.get() == "driver":
            self.right.grid(row=0, column=1, sticky="n", padx=(30, 0))
        else:
            self.right.grid_remove()
        self.err.config(text="")
        self.update_idletasks()
        self.reposition()

    def submit(self):
        role = self.role.get()
        d = {k: e.get().strip() for k, e in self.f.items()}
        d["password"] = self.f["password"].get()
        veh = S.read_vehicle(self.vehicle) if role == "driver" else {}
        try:
            if not d["name"] or not d["email"] or not d["phone"] or not d["password"]:
                return self.err.config(text="Name, email, phone and password are required.")
            if "@" not in d["email"] or "." not in d["email"]:
                return self.err.config(text="Enter a valid email address.")
            if len(d["password"]) < 6:
                return self.err.config(text="Password must be at least 6 characters.")
            if role == "driver":
                msg = db.vehicle_error(veh)
                if msg:
                    return self.err.config(text=msg)
            db.run("INSERT INTO users(role,name,email,phone,address,pw,vehicle_model,vehicle_plate,vehicle_type,"
                   "vehicle_color,license_no) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                   (role, d["name"], d["email"].lower(), d["phone"], d["address"], db.hash_pw(d["password"]),
                    veh.get("vehicle_model"), veh.get("vehicle_plate"), veh.get("vehicle_type"),
                    veh.get("vehicle_color"), veh.get("license_no")))
        except db.IntegrityError:
            return self.err.config(text="That email is already registered.")
        except Exception as ex:
            return self.err.config(text=f"Database error: {ex}")
        self.app.show_login(role)
        self.app.toast("Account created. Please log in.")