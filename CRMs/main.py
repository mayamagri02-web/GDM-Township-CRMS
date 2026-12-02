"""
GDM Township CRMS - Text version (Week 8: Integrated CRMS v1.0, text-based)

Run this file to use the program by typing numbers in the terminal.
It uses the SAME back end (backend.py) and the SAME saved data as the window
version (gui.py), so anything you do here shows up there too.
"""
import getpass
import os
import sys
from datetime import datetime

from backend import CRMS
from models import nice_time

DATA_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
LINE = "-" * 60


# ---------- Helpers for typing things in ----------
def ask(prompt):
    return input(prompt).strip()


def ask_password(prompt="Password: "):
    """Hides the password while typing (when run in a real terminal)."""
    if sys.stdin.isatty():
        return getpass.getpass(prompt)
    return input(prompt)


def ask_number(prompt):
    """Keeps asking until a whole number is typed. Blank = cancel (returns None)."""
    while True:
        text = ask(prompt)
        if text == "":
            return None
        try:
            return int(text)
        except ValueError:
            print("  Please type a number (or press Enter to cancel).")


def ask_date_time():
    """Asks for a date and a time. Returns a datetime, or None if cancelled."""
    while True:
        day = ask("  Date (YYYY-MM-DD, e.g. 2026-12-05) or Enter to cancel: ")
        if day == "":
            return None
        clock = ask("  Start time (24-hour HH:MM, e.g. 14:00 for 2 PM): ")
        try:
            return datetime.strptime(day + " " + clock, "%Y-%m-%d %H:%M")
        except ValueError:
            print("  That date or time isn't right. Try again.")


def show_result(result):
    ok, message = result
    print(("  OK: " if ok else "  ") + message.replace("\n", "\n  "))


def show_resources(crms, items):
    print(f"\n  {'ID':>3}  {'Name':<27} {'Type':<18} {'Right now':<13} Max loan")
    for r in items:
        print(f"  {r.id:>3}  {r.name:<27} {r.type:<18} {crms.status_now(r):<13} "
              f"{r.max_loan} {r.loan_unit}")
    if not items:
        print("  Nothing found.")


def show_bookings(crms, bookings):
    for b in bookings:
        print(f"  #{b.id:<4} {crms.resource_name(b.resource_id):<25} {nice_time(b.start)} "
              f"-> {nice_time(b.end)}  [{crms.booking_status(b)}]"
              + (f" fee ${b.late_fee:.2f}" if b.late_fee else ""))
    if not bookings:
        print("  No bookings.")


def pick_resource(crms):
    rid = ask_number("  Resource ID (see list): ")
    if rid is None:
        return None
    r = crms.get_resource(rid)
    if r is None:
        print("  No resource has that ID.")
    return r


# ---------- Logging in ----------
def start_menu(crms):
    while True:
        print(f"\n{LINE}\n  GDM TOWNSHIP COMMUNITY RESOURCES (text version)\n{LINE}")
        print("  1. Log in\n  2. Create an account\n  0. Quit")
        choice = ask("Choose: ")
        if choice == "1":
            user, message = crms.login(ask("Username: "), ask_password())
            print("  " + message)
            if user:
                main_menu(crms, user.username)
        elif choice == "2":
            username = ask("Pick a username: ")
            password = ask_password("Pick a password: ")
            if password != ask_password("Type it again: "):
                print("  Passwords don't match.")
                continue
            show_result(crms.register(username, password, ask("Your age: ")))
        elif choice == "0":
            print("  Goodbye!")
            return
        else:
            print("  Please choose 1, 2 or 0.")


# ---------- Main menu (everyone) ----------
def main_menu(crms, username):
    crms.update()
    overdue = [b for b in crms.overdue_bookings() if b.username == username]
    if overdue:
        print("\n  !! You have OVERDUE items. Please return them:")
        show_bookings(crms, overdue)

    while True:
        user = crms.get_user(username)
        print(f"\n{LINE}\n  Logged in as {user.username} ({user.role})  |  "
              f"{user.points} points ({user.level()})  |  owes ${user.fees_owed:.2f}\n{LINE}")
        print("  1. See all resources          8. Join a waitlist\n"
              "  2. Search resources           9. See upcoming events\n"
              "  3. Book something            10. Sign up / leave an event\n"
              "  4. Show free times on a day  11. My notifications\n"
              "  5. My bookings               12. Report\n"
              "  6. Return an item            13. My account\n"
              "  7. Cancel a booking          14. Favorites and reviews")
        if user.is_admin():
            print("  15. ADMIN MENU")
        print("   0. Log out")
        choice = ask("Choose: ")

        if choice == "1":
            show_resources(crms, crms.resources)
        elif choice == "2":
            print("  Types: " + ", ".join(crms.types()))
            text = ask("  Name contains (or Enter for any): ")
            rtype = ask("  Type (or Enter for all): ") or "All"
            show_resources(crms, crms.search(text, rtype))
        elif choice == "3":
            r = pick_resource(crms)
            start = ask_date_time() if r else None
            length = ask_number(f"  How many {r.loan_unit}? (max {r.max_loan}): ") if start else None
            if length:
                show_result(crms.book(username, r.id, start, length))
        elif choice == "4":
            r = pick_resource(crms)
            day = ask("  Date (YYYY-MM-DD): ") if r else ""
            try:
                day = datetime.strptime(day, "%Y-%m-%d").date()
                slots = crms.free_slots(r, day, 1)
                print("  Free start times: " + (", ".join(t.strftime("%I:%M %p") for t in slots)
                                                 or "none that day"))
            except ValueError:
                print("  That date isn't right.")
        elif choice == "5":
            show_bookings(crms, crms.bookings_for(username))
            waiting = crms.waitlist_for(username)
            if waiting:
                print("  Waitlist:")
                for w in waiting:
                    print(f"    {crms.resource_name(w.resource_id)} - {nice_time(w.start)}")
        elif choice == "6":
            show_bookings(crms, [b for b in crms.bookings_for(username)
                                 if crms.booking_status(b) in ("In use", "OVERDUE")])
            bid = ask_number("  Booking # to return: ")
            if bid:
                show_result(crms.return_item(bid, username))
        elif choice == "7":
            show_bookings(crms, [b for b in crms.bookings_for(username)
                                 if crms.booking_status(b) == "Upcoming"])
            bid = ask_number("  Booking # to cancel: ")
            if bid:
                show_result(crms.cancel(bid, username))
        elif choice == "8":
            r = pick_resource(crms)
            start = ask_date_time() if r else None
            length = ask_number(f"  How many {r.loan_unit}?: ") if start else None
            if length:
                show_result(crms.join_waitlist(username, r.id, start, length))
        elif choice == "9":
            show_events(crms, username)
        elif choice == "10":
            show_events(crms, username)
            eid = ask_number("  Event ID: ")
            if eid:
                if crms.is_signed_up(username, eid):
                    show_result(crms.leave_event(username, eid))
                else:
                    show_result(crms.signup_event(username, eid))
        elif choice == "11":
            notes = crms.notifications_for(username)
            for n in notes:
                print(f"  {n.created.strftime('%b %d')}: {n.message}")
            if not notes:
                print("  No notifications.")
            elif ask("  Clear them? (y/n): ").lower() == "y":
                crms.clear_notifications(username)
        elif choice == "12":
            print(crms.build_report(for_admin=user.is_admin()))
        elif choice == "13":
            account_menu(crms, username)
        elif choice == "14":
            extras_menu(crms, username)
        elif choice == "15" and user.is_admin():
            admin_menu(crms, username)
        elif choice == "0":
            print("  Logged out.")
            return
        else:
            print("  Please choose a number from the menu.")


def show_events(crms, username):
    for e in crms.upcoming_events():
        going = "  <- you're going" if crms.is_signed_up(username, e.id) else ""
        print(f"  {e.id:>3}. {e.title:<22} {nice_time(e.start)}  {e.location}  "
              f"({crms.signup_count(e.id)}/{e.capacity}){going}")


def account_menu(crms, username):
    user = crms.get_user(username)
    print(f"\n  Username: {user.username}   Age: {user.age}   Points: {user.points}   "
          f"Late returns: {user.late_count}")
    print("  1. Change password\n  2. Update age\n  0. Back")
    choice = ask("Choose: ")
    if choice == "1":
        old = ask_password("  Current password: ")
        new = ask_password("  New password: ")
        if new != ask_password("  Type new password again: "):
            print("  New passwords don't match.")
        else:
            show_result(crms.change_password(username, old, new))
    elif choice == "2":
        show_result(crms.update_age(username, ask("  New age: ")))


def extras_menu(crms, username):
    print("  1. See my favorites\n  2. Add/remove a favorite\n"
          "  3. Read reviews for something\n  4. Write a review\n  0. Back")
    choice = ask("Choose: ")
    if choice == "1":
        show_resources(crms, crms.search(favorites_of=username))
    elif choice == "2":
        r = pick_resource(crms)
        if r:
            now_fav = crms.toggle_favorite(username, r.id)
            print(f"  {r.name} {'added to' if now_fav else 'removed from'} favorites.")
    elif choice == "3":
        r = pick_resource(crms)
        if r:
            for rv in crms.reviews_for(r.id):
                print(f"  {rv.stars}/5  {rv.username}: {rv.comment}")
            if not crms.reviews_for(r.id):
                print("  No reviews yet.")
    elif choice == "4":
        r = pick_resource(crms)
        if r:
            show_result(crms.add_review(username, r.id, ask("  Stars (1-5): "),
                                        ask("  Comment: ")))


# ---------- Admin menu ----------
def admin_menu(crms, username):
    while True:
        print(f"\n{LINE}\n  ADMIN MENU\n{LINE}")
        print("  1. Add a resource             7. Mark fees paid\n"
              "  2. Update a resource          8. Make admin / user\n"
              "  3. Remove a resource          9. Create an event\n"
              "  4. Mark in repair / fixed    10. Delete an event\n"
              "  5. See all users             11. See all bookings\n"
              "  6. Ban / unban a user        12. Save full report to a file\n"
              "  0. Back")
        choice = ask("Choose: ")

        if choice in ("1", "2"):
            r = None
            if choice == "2":
                r = pick_resource(crms)
                if r is None:
                    continue
                print("  (Press Enter to keep the current value.)")

            def field(label, current):
                text = ask(f"  {label}" + (f" [{current}]" if r else "") + ": ")
                return text if text else str(current if r else "")

            name = field("Name", r.name if r else "")
            rtype = field("Type", r.type if r else "")
            location = field("Location", r.location if r else "")
            quantity = field("Quantity", r.quantity if r else 1)
            unit = field("Loan unit (hours/days)", r.loan_unit if r else "days")
            max_loan = field("Max loan", r.max_loan if r else 3)
            min_age = field("Min age (0 = none)", r.min_age if r else 0)
            is_place = field("Is it a place? (y/n)", ("y" if r.is_place else "n") if r else "n") == "y"
            weekend = field("Weekends only? (y/n)", ("y" if r.weekend_only else "n") if r else "n") == "y"
            if r:
                show_result(crms.update_resource(r.id, name, rtype, location, quantity, unit,
                                                 max_loan, is_place, weekend, min_age))
            else:
                show_result(crms.add_resource(name, rtype, location, quantity, unit,
                                              max_loan, is_place, weekend, min_age))
        elif choice == "3":
            r = pick_resource(crms)
            if r and ask(f"  Really remove {r.name}? (y/n): ").lower() == "y":
                show_result(crms.remove_resource(r.id))
        elif choice == "4":
            r = pick_resource(crms)
            if r:
                show_result(crms.set_repair(r.id, not r.in_repair))
        elif choice == "5":
            for u in crms.users:
                print(f"  {u.username:<12} {u.role:<6} age {u.age:<4} {u.points:>4} pts  "
                      f"owes ${u.fees_owed:.2f}  late {u.late_count}"
                      + ("  BANNED" if u.banned else ""))
        elif choice == "6":
            name = ask("  Username: ")
            u = crms.get_user(name)
            if u:
                show_result(crms.set_banned(name, not u.banned))
            else:
                print("  No such user.")
        elif choice == "7":
            show_result(crms.pay_fees(ask("  Username: ")))
        elif choice == "8":
            name = ask("  Username: ")
            u = crms.get_user(name)
            if u:
                show_result(crms.set_role(name, "user" if u.is_admin() else "admin"))
            else:
                print("  No such user.")
        elif choice == "9":
            title = ask("  Title: ")
            start = ask_date_time()
            if start:
                show_result(crms.create_event(title, start, ask("  How many hours: "),
                                              ask("  Location: "), ask("  Description: "),
                                              ask("  How many people can come: "), username))
        elif choice == "10":
            show_events(crms, username)
            eid = ask_number("  Event ID to delete: ")
            if eid:
                show_result(crms.delete_event(eid))
        elif choice == "11":
            show_bookings(crms, sorted(crms.bookings, key=lambda b: b.start, reverse=True))
        elif choice == "12":
            path = crms.save_report(crms.build_report(for_admin=True))
            print(f"  Saved to {path}")
        elif choice == "0":
            return
        else:
            print("  Please choose a number from the menu.")


if __name__ == "__main__":
    try:
        start_menu(CRMS(DATA_FOLDER))
    except (KeyboardInterrupt, EOFError):
        print("\n  Goodbye!")
