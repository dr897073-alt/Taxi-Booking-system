"""taxi_booking_system.py - RideEasy (Tkinter). Run:  python taxi_booking_system.py"""
import sys
import tkinter as tk
from tkinter import messagebox
import database as db
import styles as S
from styles import F
import auth_controller
import customer_controller
import driver_controller
import admin_controller

ROLE_PAGES = {"customer": customer_controller.PAGES, "driver": driver_controller.PAGES,
              "admin": admin_controller.PAGES}


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("RideEasy - Taxi Booking System")
        self.geometry("1280x800")
        self.minsize(1100, 780)
        S.apply(self)
        self.user, self.pages, self._toast = None, [], None
        self.show_login()

    # ---- screens
    def clear(self):
        for w in self.winfo_children():
            w.destroy()

    def show_login(self, role="customer"):
        self.user = None
        self.clear()
        auth_controller.LoginScreen(self, role).pack(fill="both", expand=True)

    def show_register(self):
        self.clear()
        auth_controller.RegisterScreen(self).pack(fill="both", expand=True)

    def login(self, user):
        self.user = user
        self.pages = ROLE_PAGES[user["role"]]
        self.show_shell()
        self.navigate(self.pages[0][0])

    def logout(self):
        self.show_login()

    # ---- app shell: sidebar + page area
    def show_shell(self):
        self.clear()
        shell = tk.Frame(self, bg=S.BG)
        shell.pack(fill="both", expand=True)
        side = tk.Frame(shell, bg=S.WHITE, width=260)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Frame(shell, bg=S.BORDER, width=1).pack(side="left", fill="y")
        logo = tk.Frame(side, bg=S.WHITE)
        logo.pack(fill="x", padx=20, pady=(24, 20))
        tk.Label(logo, text=" 🚕 ", bg=S.YELLOW, font=F(14)).pack(side="left")
        tk.Label(logo, text="RideEasy", bg=S.WHITE, fg=S.INK, font=F(17, True)).pack(side="left", padx=10)

        self.nav_items = {}
        for key, label, icon, *_ in self.pages:
            item = tk.Label(side, text=f"{icon}   {label}", bg=S.WHITE, fg=S.INK, font=F(11), anchor="w",
                            padx=16, pady=12, cursor="hand2")
            item.pack(fill="x", padx=12, pady=2)
            item.bind("<Enter>", lambda e, k=key: self.nav_items[k].cget("bg") == S.WHITE and self.nav_items[k].config(bg=S.BG))
            item.bind("<Leave>", lambda e, k=key: self.nav_items[k].cget("bg") == S.BG and self.nav_items[k].config(bg=S.WHITE))
            item.bind("<Button-1>", lambda e, k=key: self.navigate(k))
            self.nav_items[key] = item

        me = tk.Frame(side, bg=S.WHITE)
        me.pack(side="bottom", fill="x", padx=16, pady=16)
        tk.Frame(me, bg=S.BORDER, height=1).pack(fill="x", pady=(0, 14))
        who = tk.Frame(me, bg=S.WHITE)
        who.pack(fill="x")
        self.av_lbl = tk.Label(who, bg=S.YELLOW, fg=S.INK, font=F(13, True), width=3, height=1)
        self.av_lbl.pack(side="left")
        txt = tk.Frame(who, bg=S.WHITE)
        txt.pack(side="left", padx=10)
        self.name_lbl = tk.Label(txt, bg=S.WHITE, fg=S.INK, font=F(11, True), anchor="w")
        self.name_lbl.pack(fill="x")
        tk.Label(txt, text=self.user["role"].capitalize(), bg=S.WHITE, fg=S.MUTED, font=F(9), anchor="w").pack(fill="x")
        S.Btn(me, "Log out", self.logout, "outlined", small=True).pack(fill="x", pady=(12, 0))
        self.refresh_user()

        main = tk.Frame(shell, bg=S.BG)
        main.pack(side="left", fill="both", expand=True, padx=40, pady=28)
        self.title_lbl = tk.Label(main, bg=S.BG, fg=S.INK, font=F(24, True), anchor="w")
        self.title_lbl.pack(fill="x")
        self.sub_lbl = tk.Label(main, bg=S.BG, fg=S.MUTED, font=F(11), anchor="w")
        self.sub_lbl.pack(fill="x", pady=(2, 20))
        self.content = tk.Frame(main, bg=S.BG)
        self.content.pack(fill="both", expand=True)

    def refresh_user(self):
        self.name_lbl.config(text=self.user["name"])
        self.av_lbl.config(text=self.user["name"][:1].upper())

    def navigate(self, key):
        page = next(p for p in self.pages if p[0] == key)
        for k, item in self.nav_items.items():
            item.config(bg=S.YELLOW if k == key else S.WHITE, font=F(11, k == key))
        self.title_lbl.config(text=page[3](self) if callable(page[3]) else page[3])
        self.sub_lbl.config(text=page[4])
        for w in self.content.winfo_children():
            w.destroy()
        page[5](self, self.content)

    # ---- toast message (top-right)
    def toast(self, msg, kind="success"):
        try:
            if self._toast:
                self._toast.destroy()
        except tk.TclError:
            pass
        t = tk.Label(self, text=msg, bg=S.ERR if kind == "error" else S.INK, fg="white",
                     font=F(11, True), padx=20, pady=12)
        t.place(relx=1.0, x=-24, y=24, anchor="ne")
        t.lift()
        self._toast = t
        self.after(3200, lambda: t.winfo_exists() and t.destroy())


def main():
    try:
        db.init()
    except Exception as ex:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("RideEasy - database error",
                             f"Could not connect to the database.\n\n{ex}\n\n"
                             "Check that MySQL is running and the password in database.py is correct.\n"
                             "(To test without MySQL, set the environment variable RIDEEASY_DB=sqlite.)")
        sys.exit(1)
    App().mainloop()


if __name__ == "__main__":
    main()
