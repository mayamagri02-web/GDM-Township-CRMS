"""
GDM Township CRMS - The window (Week 12: GUI with Tkinter)

Run this file to start the program.
All the logic lives in backend.py - this file only shows things and
calls the back end when buttons are clicked.
"""
import calendar
import os
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta

from backend import CRMS
from models import nice_time

# The data folder sits next to this file, no matter where VS Code runs it from
DATA_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

# ---------- GDM Township colors ----------
NAVY = "#1f4e79"
GREEN = "#2e8b57"
LIGHT = "#eef3f8"
WHITE = "#ffffff"
RED = "#c0392b"
GRAY = "#666666"

TIME_CHOICES = [datetime(2000, 1, 1, h).strftime("%I:%M %p") for h in range(8, 21)]
DATE_FORMAT = "%a %b %d, %Y"


def date_choices(days=60):
    today = datetime.now().date()
    return [(today + timedelta(days=i)).strftime(DATE_FORMAT) for i in range(days)]


def draw_logo(parent, size, bg):
    """Draws the GDM Township logo: a green circle with a house roof and 'GDM'."""
    c = tk.Canvas(parent, width=size, height=size, bg=bg, highlightthickness=0)
    c.create_oval(2, 2, size - 2, size - 2, fill=GREEN, outline=WHITE, width=2)
    c.create_polygon(size * .25, size * .45, size * .5, size * .2, size * .75, size * .45,
                     fill=WHITE, outline="")
    c.create_text(size / 2, size * .66, text="GDM", fill=WHITE,
                  font=("Arial", int(size / 5), "bold"))
    return c


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("GDM Township - Community Resources")
        self.root.geometry("1180x780")
        self.root.minsize(1000, 700)
        self.root.configure(bg=LIGHT)
        self.crms = CRMS(DATA_FOLDER)
        self.user = None
        self.selected_rid = None
        self.setup_style()
        self.show_login()
        self.root.after(60000, self.tick)

    # =================================================================
    # Look and feel
    # =================================================================
    def setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background=LIGHT)
        style.configure("TNotebook.Tab", padding=(14, 6), font=("Arial", 10, "bold"))
        style.map("TNotebook.Tab", background=[("selected", NAVY)],
                  foreground=[("selected", WHITE)])
        style.configure("Treeview", rowheight=24, font=("Arial", 10))
        style.configure("Treeview.Heading", background=NAVY, foreground=WHITE,
                        font=("Arial", 10, "bold"))
        style.map("Treeview.Heading", background=[("active", GREEN)])
        style.configure("Green.TButton", background=GREEN, foreground=WHITE,
                        font=("Arial", 10, "bold"))
        style.map("Green.TButton", background=[("active", "#256f46")])
        style.configure("TLabelframe", background=LIGHT)
        style.configure("TLabelframe.Label", background=LIGHT, foreground=NAVY,
                        font=("Arial", 11, "bold"))
        style.configure("TCheckbutton", background=LIGHT)

    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def make_tree(self, parent, columns, height=10):
        """A table with a scrollbar. columns = [(heading, width), ...]"""
        frame = tk.Frame(parent, bg=LIGHT)
        frame.pack(fill="both", expand=True, pady=5)
        tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings",
                            height=height, selectmode="browse")
        for name, width in columns:
            tree.heading(name, text=name)
            tree.column(name, width=width, anchor="w")
        bar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=bar.set)
        tree.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        tree.tag_configure("red", foreground=RED)
        tree.tag_configure("gray", foreground=GRAY)
        tree.tag_configure("green", foreground=GREEN)
        return tree

    @staticmethod
    def selected(tree):
        sel = tree.selection()
        return sel[0] if sel else None

    @staticmethod
    def fill_tree(tree, rows):
        """rows = [(iid, values, tag), ...]"""
        for item in tree.get_children():
            tree.delete(item)
        for iid, values, tag in rows:
            tree.insert("", "end", iid=str(iid), values=values, tags=(tag,) if tag else ())

    def label(self, parent, text="", **kw):
        kw.setdefault("bg", LIGHT)
        return tk.Label(parent, text=text, **kw)

    def show_msg(self, label, ok, message):
        label.config(text=message, fg=GREEN if ok else RED)

    # =================================================================
    # Login and register screens
    # =================================================================
    def show_login(self):
        self.clear_window()
        self.user = None
        self.selected_rid = None
        box = tk.Frame(self.root, bg=WHITE, padx=40, pady=30,
                       highlightbackground=NAVY, highlightthickness=2)
        box.place(relx=0.5, rely=0.5, anchor="center")

        draw_logo(box, 110, WHITE).pack()
        tk.Label(box, text="GDM Township", font=("Arial", 22, "bold"),
                 fg=NAVY, bg=WHITE).pack()
        tk.Label(box, text="Community Resource Management System",
                 font=("Arial", 11), fg=GRAY, bg=WHITE).pack(pady=(0, 15))

        tk.Label(box, text="Username", bg=WHITE).pack(anchor="w")
        username = ttk.Entry(box, width=32)
        username.pack(pady=(0, 8))
        tk.Label(box, text="Password", bg=WHITE).pack(anchor="w")
        password = ttk.Entry(box, width=32, show="*")
        password.pack(pady=(0, 8))
        message = tk.Label(box, text="", bg=WHITE, fg=RED)
        message.pack()

        def do_login(event=None):
            user, text = self.crms.login(username.get(), password.get())
            if user is None:
                message.config(text=text)
                return
            self.user = user
            self.show_main()
            self.show_login_alerts()

        ttk.Button(box, text="Log in", style="Green.TButton",
                   command=do_login).pack(fill="x", pady=5)
        ttk.Button(box, text="New here? Create an account",
                   command=self.show_register).pack(fill="x")
        tk.Label(box, text="Demo: admin / admin123   or   maya / maya123",
                 fg=GRAY, bg=WHITE, font=("Arial", 9)).pack(pady=(12, 0))

        username.focus()
        self.root.bind("<Return>", do_login)

    def show_register(self):
        self.clear_window()
        self.root.unbind("<Return>")
        box = tk.Frame(self.root, bg=WHITE, padx=40, pady=30,
                       highlightbackground=NAVY, highlightthickness=2)
        box.place(relx=0.5, rely=0.5, anchor="center")
        draw_logo(box, 70, WHITE).pack()
        tk.Label(box, text="Create an account", font=("Arial", 18, "bold"),
                 fg=NAVY, bg=WHITE).pack(pady=(5, 15))

        entries = {}
        for field, hidden in [("Username", False), ("Password", True),
                              ("Confirm password", True), ("Age", False)]:
            tk.Label(box, text=field, bg=WHITE).pack(anchor="w")
            entries[field] = ttk.Entry(box, width=32, show="*" if hidden else "")
            entries[field].pack(pady=(0, 8))
        message = tk.Label(box, text="", bg=WHITE, fg=RED, wraplength=260)
        message.pack()

        def do_register():
            if entries["Password"].get() != entries["Confirm password"].get():
                message.config(text="Passwords don't match.", fg=RED)
                return
            ok, text = self.crms.register(entries["Username"].get(),
                                          entries["Password"].get(), entries["Age"].get())
            message.config(text=text, fg=GREEN if ok else RED)
            if ok:
                self.root.after(1200, self.show_login)

        ttk.Button(box, text="Create account", style="Green.TButton",
                   command=do_register).pack(fill="x", pady=5)
        ttk.Button(box, text="Back to log in", command=self.show_login).pack(fill="x")

    def show_login_alerts(self):
        overdue = [b for b in self.crms.overdue_bookings()
                   if b.username == self.user.username]
        if overdue:
            names = ", ".join(self.crms.resource_name(b.resource_id) for b in overdue)
            messagebox.showwarning("Overdue!", f"Please return these items: {names}\n"
                                   f"Late fees are $1 per day/hour late.")
        notes = self.crms.notifications_for(self.user.username)
        if notes:
            text = "\n\n".join(n.message for n in notes[:3])
            messagebox.showinfo(f"You have {len(notes)} notification(s)",
                                text + "\n\n(See them all in the My Bookings tab.)")

    # =================================================================
    # Main screen with tabs
    # =================================================================
    def show_main(self):
        self.clear_window()
        self.root.unbind("<Return>")

        header = tk.Frame(self.root, bg=NAVY, height=70)
        header.pack(fill="x")
        draw_logo(header, 56, NAVY).pack(side="left", padx=12, pady=6)
        tk.Label(header, text="GDM Township Community Resources",
                 font=("Arial", 18, "bold"), fg=WHITE, bg=NAVY).pack(side="left")
        ttk.Button(header, text="Log out", command=self.show_login).pack(side="right", padx=12)
        self.header_info = tk.Label(header, text="", fg=WHITE, bg=NAVY, font=("Arial", 10),
                                    justify="right")
        self.header_info.pack(side="right", padx=10)

        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=8, pady=8)
        builders = [("Browse & Book", self.build_book_tab),
                    ("My Bookings", self.build_my_tab),
                    ("Events", self.build_events_tab),
                    ("Calendar", self.build_calendar_tab),
                    ("Reports", self.build_reports_tab),
                    ("My Account", self.build_account_tab)]
        if self.user.is_admin():
            builders.append(("Admin", self.build_admin_tab))
        for title, build in builders:
            tab = tk.Frame(self.tabs, bg=LIGHT)
            self.tabs.add(tab, text=title)
            build(tab)
        self.refresh()

    def refresh(self):
        """Update everything on screen after something changes."""
        if self.user is None:
            return
        self.user = self.crms.get_user(self.user.username)
        u = self.user
        warn = "  |  BANNED" if u.banned else ""
        self.header_info.config(
            text=f"Logged in as {u.username} ({u.role})\n"
                 f"{u.points} points - {u.level()}  |  Owes ${u.fees_owed:.2f}{warn}")
        self.refresh_resources()
        self.refresh_selected()
        self.refresh_my()
        self.refresh_events()
        self.draw_calendar()
        self.refresh_reports()
        self.refresh_account()
        if u.is_admin():
            self.refresh_admin()

    def tick(self):
        """Runs every minute: gives out waitlist spots and refreshes."""
        self.crms.update()
        if self.user:
            self.refresh()
        self.root.after(60000, self.tick)

    # =================================================================
    # TAB 1: Browse & Book
    # =================================================================
    def build_book_tab(self, tab):
        right = tk.Frame(tab, bg=LIGHT)
        right.pack(side="right", fill="y", padx=10, pady=10)
        left = tk.Frame(tab, bg=LIGHT)
        left.pack(side="left", fill="both", expand=True, padx=10, pady=10)

        # --- search and filter ---
        row = tk.Frame(left, bg=LIGHT)
        row.pack(fill="x")
        self.label(row, "Search:").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.refresh_resources())
        ttk.Entry(row, textvariable=self.search_var, width=20).pack(side="left", padx=5)
        self.label(row, "Type:").pack(side="left", padx=(10, 0))
        self.type_box = ttk.Combobox(row, values=["All"] + self.crms.types(),
                                     state="readonly", width=18)
        self.type_box.set("All")
        self.type_box.bind("<<ComboboxSelected>>", lambda e: self.refresh_resources())
        self.type_box.pack(side="left", padx=5)
        self.fav_only = tk.BooleanVar()
        ttk.Checkbutton(row, text="Favorites only", variable=self.fav_only,
                        command=self.refresh_resources).pack(side="left", padx=10)

        self.res_tree = self.make_tree(left, [("ID", 35), ("Name", 165), ("Type", 115),
                                              ("Location", 150), ("Owned", 50),
                                              ("Right now", 90), ("Rating", 60)], 24)
        self.res_tree.bind("<<TreeviewSelect>>", self.on_resource_select)

        # --- booking panel ---
        panel = ttk.LabelFrame(right, text="Book it", padding=10)
        panel.pack(fill="x")
        self.sel_name = self.label(panel, "Pick something from the list",
                                   font=("Arial", 13, "bold"), fg=NAVY)
        self.sel_name.grid(row=0, column=0, columnspan=3, sticky="w")
        self.sel_info = self.label(panel, "", fg=GRAY, justify="left", wraplength=330)
        self.sel_info.grid(row=1, column=0, columnspan=3, sticky="w")
        self.fav_button = ttk.Button(panel, text="Add to favorites", command=self.toggle_fav)
        self.fav_button.grid(row=2, column=0, columnspan=3, sticky="w", pady=4)

        self.label(panel, "Date:").grid(row=3, column=0, sticky="e")
        self.date_box = ttk.Combobox(panel, values=date_choices(), state="readonly", width=22)
        self.date_box.grid(row=3, column=1, columnspan=2, sticky="w", pady=2)
        self.label(panel, "Start time:").grid(row=4, column=0, sticky="e")
        self.time_box = ttk.Combobox(panel, values=TIME_CHOICES, state="readonly", width=22)
        self.time_box.grid(row=4, column=1, columnspan=2, sticky="w", pady=2)
        self.label(panel, "How long:").grid(row=5, column=0, sticky="e")
        length_row = tk.Frame(panel, bg=LIGHT)
        length_row.grid(row=5, column=1, columnspan=2, sticky="w", pady=2)
        self.length_box = ttk.Combobox(length_row, state="readonly", width=5)
        self.length_box.pack(side="left")
        self.unit_label = self.label(length_row, "")
        self.unit_label.pack(side="left", padx=5)

        buttons = tk.Frame(panel, bg=LIGHT)
        buttons.grid(row=6, column=0, columnspan=3, pady=6, sticky="w")
        ttk.Button(buttons, text="Check & Book", style="Green.TButton",
                   command=self.do_book).grid(row=0, column=0, columnspan=2,
                                              sticky="ew", pady=2)
        ttk.Button(buttons, text="Show free times",
                   command=self.show_free_times).grid(row=1, column=0, sticky="ew", padx=(0, 2))
        ttk.Button(buttons, text="Join waitlist",
                   command=self.do_waitlist).grid(row=1, column=1, sticky="ew", padx=(2, 0))

        self.book_result = self.label(panel, "", justify="left", wraplength=330,
                                      font=("Arial", 10, "bold"))
        self.book_result.grid(row=7, column=0, columnspan=3, sticky="w")
        self.free_list = tk.Listbox(panel, height=3, width=44)
        self.free_list.grid(row=8, column=0, columnspan=3, pady=4)
        self.free_list.bind("<<ListboxSelect>>", self.pick_free_time)
        self.free_times = []

        # --- reviews ---
        rev = ttk.LabelFrame(right, text="Reviews", padding=10)
        rev.pack(fill="both", expand=True, pady=(10, 0))
        self.review_list = tk.Listbox(rev, height=3, width=44)
        self.review_list.pack(fill="x")
        row = tk.Frame(rev, bg=LIGHT)
        row.pack(fill="x", pady=5)
        self.label(row, "Stars:").pack(side="left")
        self.stars_box = ttk.Combobox(row, values=["5", "4", "3", "2", "1"],
                                      state="readonly", width=4)
        self.stars_box.set("5")
        self.stars_box.pack(side="left", padx=4)
        self.comment_entry = ttk.Entry(row, width=18)
        self.comment_entry.pack(side="left", padx=4)
        ttk.Button(row, text="Add review", command=self.do_review).pack(side="left")
        self.review_result = self.label(rev, "", wraplength=330)
        self.review_result.pack(anchor="w")

    def refresh_resources(self):
        results = self.crms.search(self.search_var.get(), self.type_box.get(),
                                   self.user.username if self.fav_only.get() else None)
        rows = []
        for r in results:
            status = self.crms.status_now(r)
            avg = self.crms.average_rating(r.id)
            star = "* " if self.crms.is_favorite(self.user.username, r.id) else ""
            tag = "red" if status in ("booked", "in repair") else ""
            rows.append((r.id, (r.id, star + r.name, r.type, r.location, r.quantity, status,
                                f"{avg:.1f} / 5" if avg else "-"), tag))
        self.fill_tree(self.res_tree, rows)
        if self.selected_rid and self.res_tree.exists(str(self.selected_rid)):
            self.res_tree.selection_set(str(self.selected_rid))

    def on_resource_select(self, event=None):
        iid = self.selected(self.res_tree)
        if iid and int(iid) != self.selected_rid:
            self.selected_rid = int(iid)
            self.book_result.config(text="")
            self.review_result.config(text="")
            self.free_list.delete(0, tk.END)
            r = self.crms.get_resource(self.selected_rid)
            self.length_box["values"] = [str(i) for i in range(1, r.max_loan + 1)]
            self.length_box.set("1")
            self.unit_label.config(text=r.loan_unit)
            self.refresh_selected()

    def refresh_selected(self):
        r = self.crms.get_resource(self.selected_rid) if self.selected_rid else None
        if r is None:
            return
        self.sel_name.config(text=r.name)
        extra = "  |  IN REPAIR" if r.in_repair else ""
        kind = "place" if r.is_place else "borrow & return"
        self.sel_info.config(text=f"{r.type}  |  {r.location}\n"
                                  f"GDM owns {r.quantity}  |  max {r.max_loan} {r.loan_unit}  |  {kind}\n"
                                  f"Rules: {r.rules_text()}{extra}")
        fav = self.crms.is_favorite(self.user.username, r.id)
        self.fav_button.config(text="Remove from favorites" if fav else "Add to favorites")
        self.review_list.delete(0, tk.END)
        reviews = self.crms.reviews_for(r.id)
        for rv in reviews:
            self.review_list.insert(tk.END, f"{'*' * rv.stars}{'.' * (5 - rv.stars)}  "
                                            f"{rv.username}: {rv.comment}")
        if not reviews:
            self.review_list.insert(tk.END, "No reviews yet.")

    def chosen_start(self):
        """Read the date and time dropdowns. Returns None if not picked."""
        if not self.date_box.get() or not self.time_box.get():
            return None
        return datetime.strptime(self.date_box.get() + " " + self.time_box.get(),
                                 DATE_FORMAT + " %I:%M %p")

    def booking_inputs(self):
        if self.selected_rid is None:
            self.show_msg(self.book_result, False, "Pick something from the list first.")
            return None
        start = self.chosen_start()
        if start is None:
            self.show_msg(self.book_result, False, "Pick a date and a start time.")
            return None
        return start, int(self.length_box.get())

    def do_book(self):
        inputs = self.booking_inputs()
        if inputs:
            ok, msg = self.crms.book(self.user.username, self.selected_rid, *inputs)
            self.show_msg(self.book_result, ok, msg)
            self.refresh()

    def do_waitlist(self):
        inputs = self.booking_inputs()
        if inputs:
            ok, msg = self.crms.join_waitlist(self.user.username, self.selected_rid, *inputs)
            self.show_msg(self.book_result, ok, msg)
            self.refresh()

    def show_free_times(self):
        self.free_list.delete(0, tk.END)
        if self.selected_rid is None or not self.date_box.get():
            self.show_msg(self.book_result, False, "Pick something and a date first.")
            return
        r = self.crms.get_resource(self.selected_rid)
        day = datetime.strptime(self.date_box.get(), DATE_FORMAT).date()
        self.free_times = self.crms.free_slots(r, day, int(self.length_box.get()))
        for t in self.free_times:
            self.free_list.insert(tk.END, f"Free at {t.strftime('%I:%M %p')}  (click to pick)")
        if not self.free_times:
            self.free_list.insert(tk.END, "No free times that day. Try another day.")

    def pick_free_time(self, event=None):
        sel = self.free_list.curselection()
        if sel and sel[0] < len(self.free_times):
            self.time_box.set(self.free_times[sel[0]].strftime("%I:%M %p"))

    def toggle_fav(self):
        if self.selected_rid:
            self.crms.toggle_favorite(self.user.username, self.selected_rid)
            self.refresh()

    def do_review(self):
        if self.selected_rid is None:
            return
        ok, msg = self.crms.add_review(self.user.username, self.selected_rid,
                                       self.stars_box.get(), self.comment_entry.get().strip())
        self.show_msg(self.review_result, ok, msg)
        if ok:
            self.comment_entry.delete(0, tk.END)
        self.refresh()

    # =================================================================
    # TAB 2: My Bookings (return, cancel, waitlist, notifications)
    # =================================================================
    def build_my_tab(self, tab):
        self.stats_label = self.label(tab, "", font=("Arial", 12, "bold"), fg=NAVY)
        self.stats_label.pack(anchor="w", padx=10, pady=(10, 0))

        top = tk.Frame(tab, bg=LIGHT)
        top.pack(fill="both", expand=True, padx=10)
        self.my_tree = self.make_tree(top, [("ID", 40), ("Item", 200), ("Start", 180),
                                            ("Due / ends", 180), ("Status", 110),
                                            ("Late fee", 80)], 12)
        row = tk.Frame(tab, bg=LIGHT)
        row.pack(fill="x", padx=10)
        ttk.Button(row, text="Return selected", style="Green.TButton",
                   command=self.do_return).pack(side="left", padx=2)
        ttk.Button(row, text="Cancel selected", command=self.do_cancel).pack(side="left", padx=2)
        self.my_result = self.label(row, "", font=("Arial", 10, "bold"), justify="left")
        self.my_result.pack(side="left", padx=10)

        bottom = tk.Frame(tab, bg=LIGHT)
        bottom.pack(fill="both", expand=True, padx=10, pady=10)
        wl = ttk.LabelFrame(bottom, text="My waitlist", padding=8)
        wl.pack(side="left", fill="both", expand=True, padx=(0, 5))
        self.wait_list = tk.Listbox(wl, height=6)
        self.wait_list.pack(fill="both", expand=True)
        ttk.Button(wl, text="Leave waitlist", command=self.do_leave_waitlist).pack(anchor="w", pady=4)
        self.wait_ids = []

        nt = ttk.LabelFrame(bottom, text="Notifications", padding=8)
        nt.pack(side="left", fill="both", expand=True, padx=(5, 0))
        self.note_list = tk.Listbox(nt, height=6)
        self.note_list.pack(fill="both", expand=True)
        ttk.Button(nt, text="Clear all", command=self.do_clear_notes).pack(anchor="w", pady=4)

    def refresh_my(self):
        u = self.user
        self.stats_label.config(text=f"Points: {u.points} ({u.level()} level)     "
                                     f"Late fees owed: ${u.fees_owed:.2f}     "
                                     f"Late returns: {u.late_count}"
                                     + ("     ACCOUNT BANNED" if u.banned else ""))
        rows = []
        for b in self.crms.bookings_for(u.username):
            status = self.crms.booking_status(b)
            tag = {"OVERDUE": "red", "Returned late": "red", "In use": "green",
                   "Cancelled": "gray", "Returned": "gray", "Done": "gray"}.get(status, "")
            rows.append((b.id, (b.id, self.crms.resource_name(b.resource_id),
                                nice_time(b.start), nice_time(b.end), status,
                                f"${b.late_fee:.2f}" if b.late_fee else ""), tag))
        self.fill_tree(self.my_tree, rows)

        self.wait_list.delete(0, tk.END)
        self.wait_ids = []
        for w in self.crms.waitlist_for(u.username):
            r = self.crms.get_resource(w.resource_id)
            self.wait_list.insert(tk.END, f"{r.name} - {nice_time(w.start)} "
                                          f"for {w.length} {r.loan_unit}")
            self.wait_ids.append(w.id)

        self.note_list.delete(0, tk.END)
        for n in self.crms.notifications_for(u.username):
            self.note_list.insert(tk.END, f"{n.created.strftime('%b %d')}: {n.message}")

    def do_return(self):
        iid = self.selected(self.my_tree)
        if iid:
            ok, msg = self.crms.return_item(int(iid), self.user.username)
            self.show_msg(self.my_result, ok, msg)
            self.refresh()

    def do_cancel(self):
        iid = self.selected(self.my_tree)
        if iid:
            ok, msg = self.crms.cancel(int(iid), self.user.username)
            self.show_msg(self.my_result, ok, msg)
            self.refresh()

    def do_leave_waitlist(self):
        sel = self.wait_list.curselection()
        if sel:
            ok, msg = self.crms.leave_waitlist(self.wait_ids[sel[0]], self.user.username)
            self.show_msg(self.my_result, ok, msg)
            self.refresh()

    def do_clear_notes(self):
        self.crms.clear_notifications(self.user.username)
        self.refresh()

    # =================================================================
    # TAB 3: Events
    # =================================================================
    def build_events_tab(self, tab):
        top = tk.Frame(tab, bg=LIGHT)
        top.pack(fill="both", expand=True, padx=10, pady=10)
        self.event_tree = self.make_tree(top, [("ID", 40), ("Event", 210), ("When", 200),
                                               ("Where", 190), ("Spots", 80),
                                               ("You", 90)], 8)
        self.event_tree.bind("<<TreeviewSelect>>", self.on_event_select)
        self.event_info = self.label(tab, "Click an event to see details.", fg=GRAY,
                                     justify="left", wraplength=900)
        self.event_info.pack(anchor="w", padx=10)

        row = tk.Frame(tab, bg=LIGHT)
        row.pack(fill="x", padx=10, pady=5)
        ttk.Button(row, text="Sign me up", style="Green.TButton",
                   command=self.do_signup).pack(side="left", padx=2)
        ttk.Button(row, text="Leave event", command=self.do_leave_event).pack(side="left", padx=2)
        self.event_result = self.label(row, "", font=("Arial", 10, "bold"))
        self.event_result.pack(side="left", padx=10)

        if not self.user.is_admin():
            return
        form = ttk.LabelFrame(tab, text="Create an event (admin)", padding=10)
        form.pack(fill="x", padx=10, pady=10)
        self.ev = {}
        fields = [("Title", ttk.Entry(form, width=28)),
                  ("Date", ttk.Combobox(form, values=date_choices(), state="readonly", width=20)),
                  ("Start time", ttk.Combobox(form, values=TIME_CHOICES, state="readonly", width=10)),
                  ("Hours", ttk.Spinbox(form, from_=1, to=12, width=5)),
                  ("Location", ttk.Entry(form, width=28)),
                  ("Capacity", ttk.Spinbox(form, from_=1, to=500, width=5)),
                  ("Description", ttk.Entry(form, width=70))]
        for i, (name, widget) in enumerate(fields):
            r, c = (i // 3), (i % 3) * 2
            self.label(form, name + ":").grid(row=r, column=c, sticky="e", padx=(8, 2), pady=3)
            widget.grid(row=r, column=c + 1, sticky="w", columnspan=5 if name == "Description" else 1)
            self.ev[name] = widget
        self.ev["Hours"].set(2)
        self.ev["Capacity"].set(20)
        row = tk.Frame(form, bg=LIGHT)
        row.grid(row=3, column=0, columnspan=6, sticky="w", pady=5)
        ttk.Button(row, text="Create event", style="Green.TButton",
                   command=self.do_create_event).pack(side="left", padx=2)
        ttk.Button(row, text="Delete selected event",
                   command=self.do_delete_event).pack(side="left", padx=2)
        self.admin_event_result = self.label(row, "", font=("Arial", 10, "bold"))
        self.admin_event_result.pack(side="left", padx=10)

    def refresh_events(self):
        rows = []
        for e in self.crms.upcoming_events():
            count = self.crms.signup_count(e.id)
            mine = self.crms.is_signed_up(self.user.username, e.id)
            full = count >= e.capacity
            rows.append((e.id, (e.id, e.title, nice_time(e.start), e.location,
                                f"{count}/{e.capacity}",
                                "Going" if mine else ("FULL" if full else "")),
                         "green" if mine else ("red" if full else "")))
        self.fill_tree(self.event_tree, rows)

    def on_event_select(self, event=None):
        iid = self.selected(self.event_tree)
        e = self.crms.get_event(iid) if iid else None
        if e is None:
            return
        text = (f"{e.title}: {e.description}\n"
                f"{nice_time(e.start)} to {e.end.strftime('%I:%M %p')} at {e.location}")
        if self.user.is_admin():
            people = self.crms.attendees(e.id)
            text += f"\nWho's coming: {', '.join(people) if people else 'nobody yet'}"
        self.event_info.config(text=text, fg=NAVY)

    def do_signup(self):
        iid = self.selected(self.event_tree)
        if iid:
            ok, msg = self.crms.signup_event(self.user.username, int(iid))
            self.show_msg(self.event_result, ok, msg)
            self.refresh()

    def do_leave_event(self):
        iid = self.selected(self.event_tree)
        if iid:
            ok, msg = self.crms.leave_event(self.user.username, int(iid))
            self.show_msg(self.event_result, ok, msg)
            self.refresh()

    def do_create_event(self):
        f = self.ev
        if not f["Date"].get() or not f["Start time"].get():
            self.show_msg(self.admin_event_result, False, "Pick a date and start time.")
            return
        start = datetime.strptime(f["Date"].get() + " " + f["Start time"].get(),
                                  DATE_FORMAT + " %I:%M %p")
        ok, msg = self.crms.create_event(f["Title"].get(), start, f["Hours"].get(),
                                         f["Location"].get(), f["Description"].get(),
                                         f["Capacity"].get(), self.user.username)
        self.show_msg(self.admin_event_result, ok, msg)
        self.refresh()

    def do_delete_event(self):
        iid = self.selected(self.event_tree)
        if iid and messagebox.askyesno("Delete event", "Delete this event? "
                                       "Everyone signed up will be told."):
            ok, msg = self.crms.delete_event(int(iid))
            self.show_msg(self.admin_event_result, ok, msg)
            self.refresh()

    # =================================================================
    # TAB 4: Calendar
    # =================================================================
    def build_calendar_tab(self, tab):
        now = datetime.now()
        self.cal_year, self.cal_month = now.year, now.month

        top = tk.Frame(tab, bg=LIGHT)
        top.pack(fill="x", padx=10, pady=10)
        ttk.Button(top, text="< Prev", command=lambda: self.move_month(-1)).pack(side="left")
        self.month_label = self.label(top, "", font=("Arial", 15, "bold"), fg=NAVY, width=18)
        self.month_label.pack(side="left", padx=10)
        ttk.Button(top, text="Next >", command=lambda: self.move_month(1)).pack(side="left")
        self.label(top, "Show:").pack(side="left", padx=(30, 5))
        self.cal_filter = ttk.Combobox(top, state="readonly", width=28,
                                       values=["All resources"] + [r.name for r in self.crms.resources])
        self.cal_filter.set("All resources")
        self.cal_filter.bind("<<ComboboxSelected>>", lambda e: self.draw_calendar())
        self.cal_filter.pack(side="left")
        self.label(tab, "Colors:  white = free    green = 1-2 bookings    "
                        "yellow = 3-5    red = 6 or more.   Click a day to see details.",
                   fg=GRAY).pack(anchor="w", padx=10)

        self.cal_grid = tk.Frame(tab, bg=LIGHT)
        self.cal_grid.pack(padx=10)
        self.day_list = tk.Listbox(tab, height=7)
        self.day_list.pack(fill="both", expand=True, padx=10, pady=10)

    def move_month(self, step):
        self.cal_month += step
        if self.cal_month == 0:
            self.cal_month, self.cal_year = 12, self.cal_year - 1
        elif self.cal_month == 13:
            self.cal_month, self.cal_year = 1, self.cal_year + 1
        self.draw_calendar()

    def calendar_resource_id(self):
        name = self.cal_filter.get()
        for r in self.crms.resources:
            if r.name == name:
                return r.id
        return None

    def draw_calendar(self):
        for widget in self.cal_grid.winfo_children():
            widget.destroy()
        self.month_label.config(text=datetime(self.cal_year, self.cal_month, 1).strftime("%B %Y"))
        for col, name in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]):
            tk.Label(self.cal_grid, text=name, bg=NAVY, fg=WHITE, width=15,
                     font=("Arial", 10, "bold")).grid(row=0, column=col, padx=1, pady=1)

        rid = self.calendar_resource_id()
        today = datetime.now().date()
        for row, week in enumerate(calendar.monthcalendar(self.cal_year, self.cal_month), start=1):
            for col, day_num in enumerate(week):
                if day_num == 0:
                    tk.Label(self.cal_grid, text="", bg=LIGHT, width=15, height=3).grid(
                        row=row, column=col)
                    continue
                day = datetime(self.cal_year, self.cal_month, day_num).date()
                n_book = len(self.crms.bookings_on(day, rid))
                n_event = len(self.crms.events_on(day)) if rid is None else 0
                color = WHITE if n_book == 0 else "#c8ecd4" if n_book <= 2 \
                    else "#fff3b0" if n_book <= 5 else "#f5b7b1"
                text = f"{day_num}\n{n_book} booking{'s' if n_book != 1 else ''}"
                text += f"\n{n_event} event{'s' if n_event != 1 else ''}" if n_event else "\n"
                tk.Button(self.cal_grid, text=text, bg=color, width=13, height=3,
                          relief="solid" if day == today else "groove",
                          borderwidth=3 if day == today else 1,
                          command=lambda d=day: self.show_day(d)).grid(
                    row=row, column=col, padx=1, pady=1)

    def show_day(self, day):
        self.day_list.delete(0, tk.END)
        self.day_list.insert(tk.END, f"--- {day.strftime('%A %B %d, %Y')} ---")
        for e in self.crms.events_on(day):
            self.day_list.insert(tk.END, f"EVENT  {e.start.strftime('%I:%M %p')}  "
                                         f"{e.title} at {e.location}")
        for b in self.crms.bookings_on(day, self.calendar_resource_id()):
            self.day_list.insert(tk.END, f"{self.crms.resource_name(b.resource_id)}  -  "
                                         f"{b.username}  -  {nice_time(b.start)} to {nice_time(b.end)}")
        if self.day_list.size() == 1:
            self.day_list.insert(tk.END, "Nothing booked. Everything is free!")

    # =================================================================
    # TAB 5: Reports (text + bar chart)
    # =================================================================
    def build_reports_tab(self, tab):
        left = tk.Frame(tab, bg=LIGHT)
        left.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        right = tk.Frame(tab, bg=LIGHT)
        right.pack(side="right", fill="y", padx=10, pady=10)

        row = tk.Frame(left, bg=LIGHT)
        row.pack(fill="x")
        ttk.Button(row, text="Refresh", command=self.refresh_reports).pack(side="left")
        ttk.Button(row, text="Save report to a file", style="Green.TButton",
                   command=self.do_save_report).pack(side="left", padx=5)
        self.report_result = self.label(row, "", fg=GREEN)
        self.report_result.pack(side="left", padx=5)

        frame = tk.Frame(left)
        frame.pack(fill="both", expand=True, pady=5)
        self.report_text = tk.Text(frame, font=("Courier New", 10), wrap="none")
        bar = ttk.Scrollbar(frame, command=self.report_text.yview)
        self.report_text.configure(yscrollcommand=bar.set)
        self.report_text.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")

        self.chart_choice = ttk.Combobox(right, state="readonly", width=28,
                                         values=["Most borrowed items", "Bookings by type"])
        self.chart_choice.set("Most borrowed items")
        self.chart_choice.bind("<<ComboboxSelected>>", lambda e: self.draw_chart())
        self.chart_choice.pack(anchor="w")
        self.chart = tk.Canvas(right, width=440, height=470, bg=WHITE,
                               highlightbackground=NAVY)
        self.chart.pack(pady=5)

    def refresh_reports(self):
        text = self.crms.build_report(for_admin=self.user.is_admin())
        self.report_text.config(state="normal")
        self.report_text.delete("1.0", tk.END)
        self.report_text.insert("1.0", text)
        self.report_text.config(state="disabled")
        self.draw_chart()

    def draw_chart(self):
        c = self.chart
        c.delete("all")
        if self.chart_choice.get() == "Most borrowed items":
            data = self.crms.most_borrowed(9)
        else:
            data = self.crms.bookings_by_type()[:9]
        c.create_text(220, 22, text=self.chart_choice.get(), fill=NAVY,
                      font=("Arial", 13, "bold"))
        if not data:
            c.create_text(220, 200, text="No bookings yet", fill=GRAY)
            return
        biggest = max(count for _, count in data)
        bar_start, bar_room = 170, 230
        for i, (name, count) in enumerate(data):
            y = 55 + i * 45
            c.create_text(10, y + 12, text=name[:22], anchor="w", font=("Arial", 9))
            length = bar_room * count / biggest
            c.create_rectangle(bar_start, y, bar_start + length, y + 24,
                               fill=GREEN if i else NAVY, outline="")
            c.create_text(bar_start + length + 6, y + 12, text=str(count), anchor="w",
                          font=("Arial", 10, "bold"))

    def do_save_report(self):
        path = self.crms.save_report(self.report_text.get("1.0", tk.END))
        self.report_result.config(text=f"Saved to {os.path.basename(path)} in the data folder")

    # =================================================================
    # TAB 6: My Account (manage your own account)
    # =================================================================
    def build_account_tab(self, tab):
        self.account_info = self.label(tab, "", font=("Arial", 12), fg=NAVY, justify="left")
        self.account_info.pack(anchor="w", padx=20, pady=(15, 5))

        pw = ttk.LabelFrame(tab, text="Change my password", padding=12)
        pw.pack(anchor="w", padx=20, pady=10)
        self.pw = {}
        for i, field in enumerate(["Current password", "New password", "Confirm new password"]):
            self.label(pw, field + ":").grid(row=i, column=0, sticky="e", pady=3)
            self.pw[field] = ttk.Entry(pw, width=28, show="*")
            self.pw[field].grid(row=i, column=1, sticky="w", padx=5)
        ttk.Button(pw, text="Change password", style="Green.TButton",
                   command=self.do_change_password).grid(row=3, column=1, sticky="w", padx=5, pady=5)
        self.pw_result = self.label(pw, "", font=("Arial", 10, "bold"))
        self.pw_result.grid(row=4, column=0, columnspan=2, sticky="w")

        ag = ttk.LabelFrame(tab, text="Update my age", padding=12)
        ag.pack(anchor="w", padx=20, pady=10)
        self.label(ag, "Age:").grid(row=0, column=0, sticky="e")
        self.age_box = ttk.Spinbox(ag, from_=5, to=120, width=6)
        self.age_box.grid(row=0, column=1, sticky="w", padx=5)
        ttk.Button(ag, text="Save age", style="Green.TButton",
                   command=self.do_update_age).grid(row=0, column=2, padx=5)
        self.age_result = self.label(ag, "", font=("Arial", 10, "bold"))
        self.age_result.grid(row=1, column=0, columnspan=3, sticky="w")

    def refresh_account(self):
        u = self.user
        self.account_info.config(
            text=f"Username: {u.username}        Role: {u.role}        Age: {u.age}\n"
                 f"Points: {u.points} ({u.level()} level)        "
                 f"Late fees owed: ${u.fees_owed:.2f}        Late returns: {u.late_count}\n"
                 f"Bookings made: {len(self.crms.bookings_for(u.username))}        "
                 f"Favorites: {sum(1 for name, _ in self.crms.favorites if name == u.username)}")
        self.age_box.set(u.age)

    def do_change_password(self):
        p = self.pw
        if p["New password"].get() != p["Confirm new password"].get():
            self.show_msg(self.pw_result, False, "New passwords don't match.")
            return
        ok, msg = self.crms.change_password(self.user.username, p["Current password"].get(),
                                            p["New password"].get())
        self.show_msg(self.pw_result, ok, msg)
        if ok:
            for entry in p.values():
                entry.delete(0, tk.END)
        self.refresh()

    def do_update_age(self):
        ok, msg = self.crms.update_age(self.user.username, self.age_box.get())
        self.show_msg(self.age_result, ok, msg)
        self.refresh()

    # =================================================================
    # TAB 7: Admin (resources, users, all bookings)
    # =================================================================
    def build_admin_tab(self, tab):
        inner = ttk.Notebook(tab)
        inner.pack(fill="both", expand=True, padx=5, pady=5)
        res_tab, users_tab, book_tab = (tk.Frame(inner, bg=LIGHT) for _ in range(3))
        inner.add(res_tab, text="Resources")
        inner.add(users_tab, text="Users")
        inner.add(book_tab, text="All bookings")

        # --- Resources ---
        self.admin_res_tree = self.make_tree(res_tab, [("ID", 40), ("Name", 190), ("Type", 130),
                                                       ("Location", 170), ("Owned", 55),
                                                       ("Max loan", 80), ("Rules", 140),
                                                       ("Repair", 80)], 11)
        row = tk.Frame(res_tab, bg=LIGHT)
        row.pack(fill="x", padx=5)
        ttk.Button(row, text="Mark in repair / fixed",
                   command=self.do_toggle_repair).pack(side="left", padx=2)
        ttk.Button(row, text="Remove resource",
                   command=self.do_remove_resource).pack(side="left", padx=2)

        self.admin_res_tree.bind("<<TreeviewSelect>>", self.load_resource_into_form)
        form = ttk.LabelFrame(res_tab, text="Add a new resource - or click one above to edit it",
                              padding=8)
        form.pack(fill="x", padx=5, pady=8)
        self.new = {
            "Name": ttk.Entry(form, width=22),
            "Type": ttk.Combobox(form, values=self.crms.types(), width=18),
            "Location": ttk.Combobox(form, width=22,
                                     values=sorted({r.location for r in self.crms.resources})),
            "Quantity": ttk.Spinbox(form, from_=1, to=100, width=5),
            "Loan unit": ttk.Combobox(form, values=["hours", "days"], state="readonly", width=7),
            "Max loan": ttk.Spinbox(form, from_=1, to=365, width=5),
            "Min age": ttk.Spinbox(form, from_=0, to=99, width=5),
        }
        for i, (name, widget) in enumerate(self.new.items()):
            r, c = i // 4, (i % 4) * 2
            self.label(form, name + ":").grid(row=r, column=c, sticky="e", padx=(8, 2), pady=3)
            widget.grid(row=r, column=c + 1, sticky="w")
        self.new["Quantity"].set(1)
        self.new["Loan unit"].set("days")
        self.new["Max loan"].set(3)
        self.new["Min age"].set(0)
        self.new_place = tk.BooleanVar()
        self.new_weekend = tk.BooleanVar()
        ttk.Checkbutton(form, text="It's a place (no return)",
                        variable=self.new_place).grid(row=2, column=0, columnspan=2, sticky="w")
        ttk.Checkbutton(form, text="Weekends only",
                        variable=self.new_weekend).grid(row=2, column=2, columnspan=2, sticky="w")
        form_buttons = tk.Frame(form, bg=LIGHT)
        form_buttons.grid(row=2, column=4, columnspan=4, sticky="w")
        ttk.Button(form_buttons, text="Add as new", style="Green.TButton",
                   command=self.do_add_resource).pack(side="left", padx=2)
        ttk.Button(form_buttons, text="Save changes to selected",
                   command=self.do_update_resource).pack(side="left", padx=2)
        ttk.Button(form_buttons, text="Clear form",
                   command=self.clear_resource_form).pack(side="left", padx=2)
        self.admin_res_result = self.label(res_tab, "", font=("Arial", 10, "bold"))
        self.admin_res_result.pack(anchor="w", padx=8)

        # --- Users ---
        self.users_tree = self.make_tree(users_tab, [("Username", 120), ("Role", 70), ("Age", 50),
                                                     ("Points", 70), ("Level", 80), ("Owes", 80),
                                                     ("Late returns", 100), ("Banned", 70)], 15)
        row = tk.Frame(users_tab, bg=LIGHT)
        row.pack(fill="x", padx=5, pady=5)
        ttk.Button(row, text="Ban / unban", command=self.do_ban).pack(side="left", padx=2)
        ttk.Button(row, text="Mark fees paid", command=self.do_pay).pack(side="left", padx=2)
        ttk.Button(row, text="Make admin / user", command=self.do_role).pack(side="left", padx=2)
        self.admin_user_result = self.label(row, "", font=("Arial", 10, "bold"))
        self.admin_user_result.pack(side="left", padx=10)

        # --- All bookings ---
        self.all_tree = self.make_tree(book_tab, [("ID", 40), ("Item", 190), ("User", 90),
                                                  ("Start", 180), ("Due / ends", 180),
                                                  ("Status", 110), ("Fee", 60)], 18)
        row = tk.Frame(book_tab, bg=LIGHT)
        row.pack(fill="x", padx=5, pady=5)
        ttk.Button(row, text="Mark returned", command=self.admin_return).pack(side="left", padx=2)
        ttk.Button(row, text="Cancel booking", command=self.admin_cancel).pack(side="left", padx=2)
        self.admin_book_result = self.label(row, "", font=("Arial", 10, "bold"))
        self.admin_book_result.pack(side="left", padx=10)

    def refresh_admin(self):
        self.fill_tree(self.admin_res_tree, [
            (r.id, (r.id, r.name, r.type, r.location, r.quantity,
                    f"{r.max_loan} {r.loan_unit}", r.rules_text(),
                    "IN REPAIR" if r.in_repair else ""), "red" if r.in_repair else "")
            for r in self.crms.resources])
        self.fill_tree(self.users_tree, [
            (u.username, (u.username, u.role, u.age, u.points, u.level(),
                          f"${u.fees_owed:.2f}", u.late_count, "YES" if u.banned else ""),
             "red" if u.banned or u.late_count >= 3 else "")
            for u in self.crms.users])
        rows = []
        for b in sorted(self.crms.bookings, key=lambda b: b.start, reverse=True):
            status = self.crms.booking_status(b)
            rows.append((b.id, (b.id, self.crms.resource_name(b.resource_id), b.username,
                                nice_time(b.start), nice_time(b.end), status,
                                f"${b.late_fee:.2f}" if b.late_fee else ""),
                         "red" if status == "OVERDUE" else ""))
        self.fill_tree(self.all_tree, rows)

    def do_toggle_repair(self):
        iid = self.selected(self.admin_res_tree)
        if iid:
            r = self.crms.get_resource(iid)
            ok, msg = self.crms.set_repair(r.id, not r.in_repair)
            self.show_msg(self.admin_res_result, ok, msg)
            self.refresh()

    def do_remove_resource(self):
        iid = self.selected(self.admin_res_tree)
        if iid and messagebox.askyesno("Remove", "Remove this resource for good?"):
            ok, msg = self.crms.remove_resource(int(iid))
            self.show_msg(self.admin_res_result, ok, msg)
            self.refresh()

    def do_add_resource(self):
        n = self.new
        ok, msg = self.crms.add_resource(n["Name"].get(), n["Type"].get(), n["Location"].get(),
                                         n["Quantity"].get(), n["Loan unit"].get(),
                                         n["Max loan"].get(), self.new_place.get(),
                                         self.new_weekend.get(), n["Min age"].get())
        self.show_msg(self.admin_res_result, ok, msg)
        if ok:
            n["Name"].delete(0, tk.END)
            self.type_box["values"] = ["All"] + self.crms.types()
            self.cal_filter["values"] = ["All resources"] + [r.name for r in self.crms.resources]
        self.refresh()

    def load_resource_into_form(self, event=None):
        """Clicking a resource in the admin list copies its details into the form."""
        iid = self.selected(self.admin_res_tree)
        r = self.crms.get_resource(iid) if iid else None
        if r is None:
            return
        n = self.new
        n["Name"].delete(0, tk.END)
        n["Name"].insert(0, r.name)
        n["Type"].set(r.type)
        n["Location"].set(r.location)
        n["Quantity"].set(r.quantity)
        n["Loan unit"].set(r.loan_unit)
        n["Max loan"].set(r.max_loan)
        n["Min age"].set(r.min_age)
        self.new_place.set(r.is_place)
        self.new_weekend.set(r.weekend_only)

    def clear_resource_form(self):
        n = self.new
        n["Name"].delete(0, tk.END)
        n["Type"].set("")
        n["Location"].set("")
        n["Quantity"].set(1)
        n["Loan unit"].set("days")
        n["Max loan"].set(3)
        n["Min age"].set(0)
        self.new_place.set(False)
        self.new_weekend.set(False)
        self.admin_res_tree.selection_remove(self.admin_res_tree.selection())

    def do_update_resource(self):
        iid = self.selected(self.admin_res_tree)
        if not iid:
            self.show_msg(self.admin_res_result, False, "Click a resource in the list first.")
            return
        n = self.new
        ok, msg = self.crms.update_resource(int(iid), n["Name"].get(), n["Type"].get(),
                                            n["Location"].get(), n["Quantity"].get(),
                                            n["Loan unit"].get(), n["Max loan"].get(),
                                            self.new_place.get(), self.new_weekend.get(),
                                            n["Min age"].get())
        self.show_msg(self.admin_res_result, ok, msg)
        if ok:
            self.type_box["values"] = ["All"] + self.crms.types()
            self.cal_filter["values"] = ["All resources"] + [r.name for r in self.crms.resources]
        self.refresh()
        if self.admin_res_tree.exists(iid):
            self.admin_res_tree.selection_set(iid)

    def do_ban(self):
        name = self.selected(self.users_tree)
        if name:
            ok, msg = self.crms.set_banned(name, not self.crms.get_user(name).banned)
            self.show_msg(self.admin_user_result, ok, msg)
            self.refresh()

    def do_pay(self):
        name = self.selected(self.users_tree)
        if name:
            ok, msg = self.crms.pay_fees(name)
            self.show_msg(self.admin_user_result, ok, msg)
            self.refresh()

    def do_role(self):
        name = self.selected(self.users_tree)
        if name:
            new_role = "user" if self.crms.get_user(name).is_admin() else "admin"
            ok, msg = self.crms.set_role(name, new_role)
            self.show_msg(self.admin_user_result, ok, msg)
            self.refresh()

    def admin_return(self):
        iid = self.selected(self.all_tree)
        if iid:
            ok, msg = self.crms.return_item(int(iid), self.user.username)
            self.show_msg(self.admin_book_result, ok, msg)
            self.refresh()

    def admin_cancel(self):
        iid = self.selected(self.all_tree)
        if iid:
            ok, msg = self.crms.cancel(int(iid), self.user.username)
            self.show_msg(self.admin_book_result, ok, msg)
            self.refresh()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
