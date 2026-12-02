"""
GDM Township CRMS - Back end (all the logic, no windows)

The CRMS class holds all the data and has a method for every action:
log in, book, return, cancel, waitlist, reviews, events, reports, admin tools.
gui.py calls these methods. test_crms.py tests them.

Most methods return (True/False, message) so the GUI can show the message.
"""
import math
import os
from datetime import datetime, timedelta

from models import (Resource, User, Booking, Event, WaitlistEntry, Review,
                    Notification, hash_password, nice_time)
from storage import Storage
import resources as starting_resources

# ---------- Settings (change these if your group wants) ----------
LATE_FEE = 1.00          # $1 for every hour (or day) late
FEE_LIMIT = 10.00        # you can't book if you owe this much
POINTS_ON_TIME = 10      # points for returning on time
POINTS_REVIEW = 2        # points for writing a review
POINTS_EVENT = 3         # points for signing up for an event
LATE_WARNING = 3         # admins get warned after this many late returns
OPEN_HOUR = 8            # first booking time  (8 AM)
CLOSE_HOUR = 20          # last booking time   (8 PM)

# Resources that are places (booked, not carried home and returned)
PLACES = {"Public Pool", "Basketball Court", "Tennis Court"}

# Special rules for some resources
RULES = {
    "Bounce House": {"weekend_only": True},
    "Pressure Washer": {"min_age": 18},
    "Party-Size Grill": {"min_age": 18},
    "Lawnmower": {"min_age": 16},
    "Kayak": {"min_age": 12},
}


class CRMS:
    def __init__(self, data_folder="data", demo_data=True):
        self.store = Storage(data_folder)
        self.load()
        if not self.resources:          # first time running: fill in data
            self.seed(demo_data)
            self.save()

    # =====================================================================
    # Loading and saving
    # =====================================================================
    def load(self):
        s = self.store
        self.resources = [Resource.from_row(r) for r in s.load("resources.csv")]
        self.users = [User.from_row(r) for r in s.load("users.csv")]
        self.bookings = [Booking.from_row(r) for r in s.load("bookings.csv")]
        self.events = [Event.from_row(r) for r in s.load("events.csv")]
        self.waitlist = [WaitlistEntry.from_row(r) for r in s.load("waitlist.csv")]
        self.reviews = [Review.from_row(r) for r in s.load("reviews.csv")]
        self.notifications = [Notification.from_row(r) for r in s.load("notifications.csv")]
        self.signups = [(int(r["event_id"]), r["username"]) for r in s.load("signups.csv")]
        self.favorites = [(r["username"], int(r["resource_id"])) for r in s.load("favorites.csv")]

    def save(self):
        s = self.store
        s.save("resources.csv", Resource.FIELDS, [r.to_row() for r in self.resources])
        s.save("users.csv", User.FIELDS, [u.to_row() for u in self.users])
        s.save("bookings.csv", Booking.FIELDS, [b.to_row() for b in self.bookings])
        s.save("events.csv", Event.FIELDS, [e.to_row() for e in self.events])
        s.save("waitlist.csv", WaitlistEntry.FIELDS, [w.to_row() for w in self.waitlist])
        s.save("reviews.csv", Review.FIELDS, [r.to_row() for r in self.reviews])
        s.save("notifications.csv", Notification.FIELDS, [n.to_row() for n in self.notifications])
        s.save("signups.csv", ["event_id", "username"],
               [{"event_id": e, "username": u} for e, u in self.signups])
        s.save("favorites.csv", ["username", "resource_id"],
               [{"username": u, "resource_id": r} for u, r in self.favorites])

    @staticmethod
    def next_id(items):
        return max([item.id for item in items], default=0) + 1

    # =====================================================================
    # Starting data (only runs the very first time)
    # =====================================================================
    def seed(self, demo_data=True):
        for d in starting_resources.resources:
            rule = RULES.get(d["name"], {})
            self.resources.append(Resource(
                d["id"], d["name"], d["type"], d["location"], d["quantity"],
                d["loan_unit"], d["max_loan"],
                is_place=(d["type"] == "Spaces" or d["name"] in PLACES),
                weekend_only=rule.get("weekend_only", False),
                min_age=rule.get("min_age", 0)))

        self.users.append(User("admin", hash_password("admin123"), "admin", 30))
        if demo_data:
            self.seed_demo()

    def seed_demo(self):
        """Sample users, bookings, events and reviews so the demo isn't empty."""
        now = datetime.now().replace(minute=0, second=0, microsecond=0)
        today9 = now.replace(hour=9)

        for name, age, points in [("graham", 20, 30), ("dya", 19, 10), ("maya", 19, 20)]:
            self.users.append(User(name, hash_password(name + "123"), "user", age, points))

        def add(rid, user, start, length, status="active", returned=None, fee=0.0):
            r = self.get_resource(rid)
            self.bookings.append(Booking(self.next_id(self.bookings), rid, user,
                                         start, r.end_time(start, length),
                                         status, returned, fee))

        d = timedelta(days=1)
        add(1, "graham", today9 - 10 * d, 3, "returned", today9 - 8 * d)          # Lawnmower
        add(13, "graham", today9 - 30 * d, 14, "returned", today9 - 18 * d)       # Wimpy Kid
        add(1, "maya", today9 - 6 * d, 2, "returned", today9 - 5 * d)             # Lawnmower
        add(26, "dya", today9 - 9 * d, 7, "returned", today9 - 1 * d, 1.00)       # Laptop (late)
        add(24, "maya", today9 - 3 * d + timedelta(hours=1), 4, "returned",
            today9 - 3 * d + timedelta(hours=4))                                  # Bike
        add(12, "maya", today9 - 20 * d, 14)                                      # Hunger Games OVERDUE
        add(16, "maya", today9 - 2 * d, 7)                                        # Toy Story (in use)
        add(4, "graham", today9 - 1 * d, 3)                                       # Power Drill (in use)
        add(21, "graham", today9 + d + timedelta(hours=5), 2)                     # Pool tomorrow 2 PM
        add(6, "dya", today9 + 2 * d + timedelta(hours=4), 4)                     # Party room
        add(30, "dya", today9 + 3 * d, 2)                                         # Projector
        add(41, "graham", today9 + 4 * d, 3)                                      # Tent

        self.get_user("dya").fees_owed = 1.00
        self.get_user("dya").late_count = 1

        self.reviews.append(Review(1, "graham", 5, "Easy to start, did my whole yard!", today9 - 8 * d))
        self.reviews.append(Review(24, "maya", 4, "Fun ride, seat was a little high.", today9 - 3 * d))
        self.reviews.append(Review(26, "dya", 3, "Worked fine but battery was low.", today9 - d))

        events = [
            ("GDM Movie Night", 2, 19, 3, "GDM Community Center", "Free popcorn and a family movie on the big screen.", 40),
            ("Pool Party", 5, 13, 3, "GDM Aquatic Center", "Music, games and snacks at the pool.", 30),
            ("Community Garden Day", 7, 9, 4, "GDM Park", "Help plant the new garden plots. Tools provided!", 25),
            ("Book Club", 10, 18, 2, "GDM Public Library", "This month: Charlotte's Web.", 12),
            ("Tech Help Day", 12, 10, 3, "GDM Tech Hub", "Get help with phones, laptops and email.", 15),
            ("Holiday Craft Night", 20, 17, 2, "GDM Community Center", "Make decorations to take home.", 20),
        ]
        for title, days, hour, hours, place, desc, cap in events:
            start = (now + days * d).replace(hour=hour)
            self.events.append(Event(self.next_id(self.events), title, start,
                                     start + timedelta(hours=hours), place, desc, cap))
        self.signups += [(1, "maya"), (1, "dya"), (2, "graham")]

        for name in ["graham", "dya", "maya"]:
            self.notify(name, "Welcome to GDM Township Community Resources!", now)

    # =====================================================================
    # Users and logging in  (Week 6)
    # =====================================================================
    def get_user(self, username):
        for u in self.users:
            if u.username == username.lower():
                return u
        return None

    def register(self, username, password, age):
        username = username.strip().lower()
        if not username.isalnum():
            return False, "Username can only use letters and numbers."
        if self.get_user(username):
            return False, "That username is taken."
        if len(password) < 4:
            return False, "Password must be at least 4 characters."
        try:
            age = int(age)
        except ValueError:
            return False, "Age must be a number."
        if age < 5 or age > 120:
            return False, "Please enter a real age."
        self.users.append(User(username, hash_password(password), "user", age))
        self.notify(username, "Welcome to GDM Township Community Resources!")
        self.save()
        return True, f"Account made for {username}. You can log in now."

    def login(self, username, password):
        user = self.get_user(username.strip())
        if user is None or not user.check_password(password):
            return None, "Wrong username or password."
        return user, f"Welcome, {user.username}!"

    def change_password(self, username, old_password, new_password):
        user = self.get_user(username)
        if user is None or not user.check_password(old_password):
            return False, "Your current password is wrong."
        if len(new_password) < 4:
            return False, "New password must be at least 4 characters."
        if new_password == old_password:
            return False, "New password must be different."
        user.set_password(new_password)
        self.notify(user.username, "Your password was changed.")
        self.save()
        return True, "Password changed."

    def update_age(self, username, age):
        user = self.get_user(username)
        if user is None:
            return False, "No such user."
        try:
            age = int(age)
        except ValueError:
            return False, "Age must be a number."
        if age < 5 or age > 120:
            return False, "Please enter a real age."
        user.age = age
        self.save()
        return True, f"Age updated to {age}."

    def set_banned(self, username, banned):
        user = self.get_user(username)
        if user is None or user.is_admin():
            return False, "You can't ban that account."
        user.banned = banned
        self.notify(username, "Your account was banned from booking. Talk to a GDM admin."
                    if banned else "Your account can book again.")
        self.save()
        return True, f"{username} is now {'banned' if banned else 'unbanned'}."

    def set_role(self, username, role):
        user = self.get_user(username)
        if user is None:
            return False, "No such user."
        if user.username == "admin":
            return False, "The main admin account must stay admin."
        user.role = role
        self.save()
        return True, f"{username} is now {role}."

    def pay_fees(self, username):
        user = self.get_user(username)
        if user is None:
            return False, "No such user."
        paid = user.fees_owed
        user.fees_owed = 0.0
        self.notify(username, f"Your late fees of ${paid:.2f} were paid. Thank you!")
        self.save()
        return True, f"{username} paid ${paid:.2f}."

    # =====================================================================
    # Notifications
    # =====================================================================
    def notify(self, username, message, now=None):
        self.notifications.append(Notification(self.next_id(self.notifications),
                                               username, message, now or datetime.now()))

    def notifications_for(self, username):
        mine = [n for n in self.notifications if n.username == username]
        return sorted(mine, key=lambda n: n.created, reverse=True)

    def clear_notifications(self, username):
        self.notifications = [n for n in self.notifications if n.username != username]
        self.save()

    # =====================================================================
    # Resources: finding, searching, favorites, reviews
    # =====================================================================
    def get_resource(self, resource_id):
        for r in self.resources:
            if r.id == int(resource_id):
                return r
        return None

    def resource_name(self, resource_id):
        r = self.get_resource(resource_id)
        return r.name if r else "(removed item)"

    def types(self):
        return sorted({r.type for r in self.resources})

    def search(self, text="", rtype="All", favorites_of=None):
        found = []
        for r in self.resources:
            if text and text.lower() not in r.name.lower():
                continue
            if rtype != "All" and r.type != rtype:
                continue
            if favorites_of and not self.is_favorite(favorites_of, r.id):
                continue
            found.append(r)
        return found

    def is_favorite(self, username, resource_id):
        return (username, resource_id) in self.favorites

    def toggle_favorite(self, username, resource_id):
        if self.is_favorite(username, resource_id):
            self.favorites.remove((username, resource_id))
            self.save()
            return False
        self.favorites.append((username, resource_id))
        self.save()
        return True

    def reviews_for(self, resource_id):
        return [rv for rv in self.reviews if rv.resource_id == resource_id]

    def average_rating(self, resource_id):
        stars = [rv.stars for rv in self.reviews_for(resource_id)]
        if not stars:
            return None
        return sum(stars) / len(stars)

    def add_review(self, username, resource_id, stars, comment, now=None):
        now = now or datetime.now()
        used_it = any(b.username == username and b.resource_id == resource_id
                      and b.status != "cancelled" and b.start <= now
                      for b in self.bookings)
        if not used_it:
            return False, "You can only review things you have borrowed."
        try:
            stars = int(stars)
        except ValueError:
            return False, "Pick 1 to 5 stars."
        if stars < 1 or stars > 5:
            return False, "Pick 1 to 5 stars."

        for rv in self.reviews:
            if rv.username == username and rv.resource_id == resource_id:
                rv.stars, rv.comment, rv.date = stars, comment, now
                self.save()
                return True, "Your review was updated."

        self.reviews.append(Review(resource_id, username, stars, comment, now))
        self.get_user(username).points += POINTS_REVIEW
        self.save()
        return True, f"Thanks for the review! +{POINTS_REVIEW} points"

    # =====================================================================
    # Availability
    # =====================================================================
    def count_booked(self, resource, start, end):
        return sum(1 for b in self.bookings
                   if b.resource_id == resource.id and b.overlaps(start, end))

    def is_available(self, resource, start, end):
        return self.count_booked(resource, start, end) < resource.quantity

    def next_available(self, resource, start, length):
        """Soonest time at or after 'start' when it's free for 'length'."""
        times = [start] + [b.end for b in self.bookings
                           if b.resource_id == resource.id and b.status == "active"
                           and b.end > start]
        for t in sorted(times):
            if self.is_available(resource, t, resource.end_time(t, length)):
                return t
        return None

    def free_slots(self, resource, day, length, now=None):
        """Every start time on 'day' (8 AM - 8 PM) when it's free."""
        now = now or datetime.now()
        slots = []
        for hour in range(OPEN_HOUR, CLOSE_HOUR + 1):
            start = datetime(day.year, day.month, day.day, hour)
            if start >= now and self.is_available(resource, start,
                                                  resource.end_time(start, length)):
                slots.append(start)
        return slots

    def status_now(self, resource, now=None):
        now = now or datetime.now()
        if resource.in_repair:
            return "in repair"
        free = resource.quantity - self.count_booked(resource, now, now + timedelta(minutes=1))
        if free <= 0:
            return "booked"
        return f"{free} available"

    # =====================================================================
    # Booking, cancelling, returning  (Week 7)
    # =====================================================================
    def check_rules(self, user, resource, start, length, now):
        """Returns a reason it can't be booked, or None if it's OK."""
        if user is None:
            return "Please log in."
        if user.banned:
            return "Your account is banned from booking. Please talk to a GDM admin."
        if user.fees_owed >= FEE_LIMIT:
            return f"You owe ${user.fees_owed:.2f} in late fees. Please pay before booking."
        if resource is None:
            return "That resource doesn't exist."
        if resource.in_repair:
            return f"{resource.name} is in repair right now."
        if length < 1 or length > resource.max_loan:
            return (f"{resource.name} can be borrowed for 1 to "
                    f"{resource.max_loan} {resource.loan_unit}.")
        if start < now - timedelta(minutes=1):
            return "That time already passed."
        if resource.weekend_only and start.weekday() < 5:
            return f"{resource.name} can only be booked on Saturday or Sunday."
        if user.age < resource.min_age:
            return f"You must be {resource.min_age} or older to borrow the {resource.name}."
        return None

    def book(self, username, resource_id, start, length, now=None):
        now = now or datetime.now()
        user = self.get_user(username)
        r = self.get_resource(resource_id)
        problem = self.check_rules(user, r, start, length, now)
        if problem:
            return False, "No - " + problem

        end = r.end_time(start, length)
        if not self.is_available(r, start, end):
            soonest = self.next_available(r, start, length)
            return False, (f"No - {r.name} is fully booked at that time.\n"
                           f"Next available: {nice_time(soonest)}\n"
                           f"Or click 'Join waitlist' to get it if it frees up.")

        self.bookings.append(Booking(self.next_id(self.bookings), r.id, user.username, start, end))
        self.save()
        return True, (f"Yes! {r.name} is booked for {user.username}.\n"
                      f"From: {nice_time(start)}\nTo:   {nice_time(end)}")

    def get_booking(self, booking_id):
        for b in self.bookings:
            if b.id == int(booking_id):
                return b
        return None

    def _can_change(self, booking, username):
        user = self.get_user(username)
        return booking is not None and user is not None and \
            (booking.username == user.username or user.is_admin())

    def cancel(self, booking_id, username, now=None):
        now = now or datetime.now()
        b = self.get_booking(booking_id)
        if not self._can_change(b, username):
            return False, "You can't cancel that booking."
        if b.status != "active":
            return False, "That booking is already finished."
        if now >= b.start:
            return False, "It already started. Use Return instead."
        b.status = "cancelled"
        self.process_waitlist(b.resource_id, now)
        self.save()
        return True, f"Cancelled the {self.resource_name(b.resource_id)} booking."

    def return_item(self, booking_id, username, now=None):
        now = now or datetime.now()
        b = self.get_booking(booking_id)
        if not self._can_change(b, username):
            return False, "You can't return that booking."
        if b.status != "active":
            return False, "That booking is already finished."
        r = self.get_resource(b.resource_id)
        if r and r.is_place:
            return False, f"{r.name} is a place - nothing to return."
        if now < b.start:
            return False, "It hasn't started yet. Use Cancel instead."

        b.status = "returned"
        b.returned_at = now
        user = self.get_user(b.username)
        name = self.resource_name(b.resource_id)

        if now > b.end:
            seconds_late = (now - b.end).total_seconds()
            unit_seconds = 3600 if r.loan_unit == "hours" else 86400
            units = math.ceil(seconds_late / unit_seconds)
            b.late_fee = units * LATE_FEE
            user.fees_owed += b.late_fee
            user.late_count += 1
            message = (f"{name} returned LATE ({units} {r.loan_unit} late).\n"
                       f"Late fee: ${b.late_fee:.2f}")
            if user.late_count >= LATE_WARNING:
                for admin in self.users:
                    if admin.is_admin():
                        self.notify(admin.username, f"{user.username} has been late "
                                    f"{user.late_count} times. Maybe ban them?", now)
        else:
            user.points += POINTS_ON_TIME
            message = f"{name} returned on time. Thanks! +{POINTS_ON_TIME} points"

        self.process_waitlist(b.resource_id, now)
        self.save()
        return True, message

    def booking_status(self, b, now=None):
        """Words to show for a booking."""
        now = now or datetime.now()
        if b.status == "cancelled":
            return "Cancelled"
        if b.status == "returned":
            return "Returned late" if b.late_fee > 0 else "Returned"
        if now < b.start:
            return "Upcoming"
        if now <= b.end:
            return "In use"
        r = self.get_resource(b.resource_id)
        if r is None or r.is_place:
            return "Done"
        return "OVERDUE"

    def bookings_for(self, username):
        return sorted([b for b in self.bookings if b.username == username],
                      key=lambda b: b.start, reverse=True)

    def overdue_bookings(self, now=None):
        now = now or datetime.now()
        return [b for b in self.bookings if self.booking_status(b, now) == "OVERDUE"]

    # =====================================================================
    # Waitlist
    # =====================================================================
    def join_waitlist(self, username, resource_id, start, length, now=None):
        now = now or datetime.now()
        user = self.get_user(username)
        r = self.get_resource(resource_id)
        problem = self.check_rules(user, r, start, length, now)
        if problem:
            return False, "No - " + problem
        if self.is_available(r, start, r.end_time(start, length)):
            return False, "Good news - it's free at that time! Just click Check & Book."
        for w in self.waitlist:
            if w.username == user.username and w.resource_id == r.id and w.start == start:
                return False, "You're already on the waitlist for that time."

        self.waitlist.append(WaitlistEntry(self.next_id(self.waitlist), r.id,
                                           user.username, start, length))
        place = sum(1 for w in self.waitlist if w.resource_id == r.id)
        self.save()
        return True, (f"You're #{place} on the waitlist for {r.name}.\n"
                      f"If it frees up, we'll book it for you automatically.")

    def leave_waitlist(self, entry_id, username):
        for w in self.waitlist:
            if w.id == int(entry_id) and w.username == username:
                self.waitlist.remove(w)
                self.save()
                return True, "Removed from the waitlist."
        return False, "Couldn't find that waitlist spot."

    def waitlist_for(self, username):
        return [w for w in self.waitlist if w.username == username]

    def process_waitlist(self, resource_id, now=None):
        """Give freed-up spots to people on the waitlist (first come, first served)."""
        now = now or datetime.now()
        changed = False
        r = self.get_resource(resource_id)
        waiting = sorted([w for w in self.waitlist if w.resource_id == resource_id],
                         key=lambda w: w.id)
        for w in waiting:
            if r is None or w.start < now:
                self.waitlist.remove(w)
                self.notify(w.username, f"Your waitlist spot for {self.resource_name(resource_id)} "
                            f"on {nice_time(w.start)} expired.", now)
                changed = True
                continue
            end = r.end_time(w.start, w.length)
            user = self.get_user(w.username)
            if self.is_available(r, w.start, end) and \
                    self.check_rules(user, r, w.start, w.length, now) is None:
                self.bookings.append(Booking(self.next_id(self.bookings), r.id,
                                             w.username, w.start, end))
                self.waitlist.remove(w)
                self.notify(w.username, f"Good news! {r.name} freed up and was booked for you: "
                            f"{nice_time(w.start)} to {nice_time(end)}.", now)
                changed = True
        return changed

    def update(self, now=None):
        """Run every so often: hands out waitlist spots and removes old ones."""
        now = now or datetime.now()
        changed = False
        for rid in {w.resource_id for w in self.waitlist}:
            if self.process_waitlist(rid, now):
                changed = True
        if changed:
            self.save()

    # =====================================================================
    # Admin: resources
    # =====================================================================
    def add_resource(self, name, rtype, location, quantity, loan_unit, max_loan,
                     is_place=False, weekend_only=False, min_age=0):
        name, rtype, location = name.strip(), rtype.strip(), location.strip()
        if not name or not rtype or not location:
            return False, "Name, type and location are all needed."
        if any(r.name.lower() == name.lower() for r in self.resources):
            return False, "A resource with that name already exists."
        try:
            quantity, max_loan, min_age = int(quantity), int(max_loan), int(min_age)
        except ValueError:
            return False, "Quantity, max loan and min age must be numbers."
        if quantity < 1 or max_loan < 1 or min_age < 0:
            return False, "Quantity and max loan must be at least 1."
        if loan_unit not in ("hours", "days"):
            return False, "Loan unit must be hours or days."
        r = Resource(self.next_id(self.resources), name, rtype, location, quantity,
                     loan_unit, max_loan, is_place, False, weekend_only, min_age)
        self.resources.append(r)
        self.save()
        return True, f"Added {name} (id {r.id})."

    def update_resource(self, resource_id, name, rtype, location, quantity, loan_unit,
                        max_loan, is_place=False, weekend_only=False, min_age=0, now=None):
        """Admin: change an existing resource's details."""
        now = now or datetime.now()
        r = self.get_resource(resource_id)
        if r is None:
            return False, "No such resource."
        name, rtype, location = name.strip(), rtype.strip(), location.strip()
        if not name or not rtype or not location:
            return False, "Name, type and location are all needed."
        if any(other.name.lower() == name.lower() and other.id != r.id
               for other in self.resources):
            return False, "Another resource already has that name."
        try:
            quantity, max_loan, min_age = int(quantity), int(max_loan), int(min_age)
        except ValueError:
            return False, "Quantity, max loan and min age must be numbers."
        if quantity < 1 or max_loan < 1 or min_age < 0:
            return False, "Quantity and max loan must be at least 1."
        if loan_unit not in ("hours", "days"):
            return False, "Loan unit must be hours or days."

        # Don't let the quantity drop below what's already booked
        for b in self.bookings:
            if b.resource_id == r.id and b.status == "active" and b.end > now:
                moment = b.start + timedelta(seconds=1)
                if self.count_booked(r, b.start, moment) > quantity:
                    return False, (f"Can't lower quantity to {quantity} - more than that "
                                   f"are already booked at the same time.")

        r.name, r.type, r.location = name, rtype, location
        r.quantity, r.loan_unit, r.max_loan = quantity, loan_unit, max_loan
        r.is_place, r.weekend_only, r.min_age = is_place, weekend_only, min_age
        self.save()
        return True, f"Saved changes to {r.name}."

    def remove_resource(self, resource_id, now=None):
        now = now or datetime.now()
        r = self.get_resource(resource_id)
        if r is None:
            return False, "No such resource."
        if any(b.resource_id == r.id and b.status == "active" and b.end > now
               and self.booking_status(b, now) != "Done" for b in self.bookings):
            return False, f"{r.name} still has bookings. Wait until they finish."
        self.resources.remove(r)
        self.waitlist = [w for w in self.waitlist if w.resource_id != r.id]
        self.favorites = [f for f in self.favorites if f[1] != r.id]
        self.save()
        return True, f"Removed {r.name}."

    def set_repair(self, resource_id, in_repair, now=None):
        now = now or datetime.now()
        r = self.get_resource(resource_id)
        if r is None:
            return False, "No such resource."
        r.in_repair = in_repair
        if in_repair:
            for b in self.bookings:
                if b.resource_id == r.id and b.status == "active" and b.start > now:
                    self.notify(b.username, f"Heads up: {r.name} went in for repair. "
                                f"Your booking on {nice_time(b.start)} might be affected.", now)
        self.save()
        return True, f"{r.name} is now {'in repair' if in_repair else 'fixed and bookable'}."

    # =====================================================================
    # Events  (Week 9)
    # =====================================================================
    def get_event(self, event_id):
        for e in self.events:
            if e.id == int(event_id):
                return e
        return None

    def upcoming_events(self, now=None):
        now = now or datetime.now()
        return sorted([e for e in self.events if e.end >= now], key=lambda e: e.start)

    def signup_count(self, event_id):
        return sum(1 for e, u in self.signups if e == event_id)

    def is_signed_up(self, username, event_id):
        return (event_id, username) in self.signups

    def attendees(self, event_id):
        return [u for e, u in self.signups if e == event_id]

    def create_event(self, title, start, hours, location, description, capacity,
                     created_by="admin", now=None):
        now = now or datetime.now()
        if not title.strip() or not location.strip():
            return False, "Title and location are needed."
        try:
            hours, capacity = int(hours), int(capacity)
        except ValueError:
            return False, "Hours and capacity must be numbers."
        if hours < 1 or capacity < 1:
            return False, "Hours and capacity must be at least 1."
        if start < now:
            return False, "Events must be in the future."
        e = Event(self.next_id(self.events), title.strip(), start,
                  start + timedelta(hours=hours), location.strip(),
                  description.strip(), capacity, created_by)
        self.events.append(e)
        self.save()
        return True, f"Created event: {e.title}"

    def delete_event(self, event_id):
        e = self.get_event(event_id)
        if e is None:
            return False, "No such event."
        for username in self.attendees(e.id):
            self.notify(username, f"Sorry, {e.title} on {nice_time(e.start)} was cancelled.")
        self.signups = [(ev, u) for ev, u in self.signups if ev != e.id]
        self.events.remove(e)
        self.save()
        return True, f"Deleted {e.title}."

    def signup_event(self, username, event_id, now=None):
        now = now or datetime.now()
        e = self.get_event(event_id)
        if e is None:
            return False, "No such event."
        if e.start < now:
            return False, "That event already started."
        if self.is_signed_up(username, e.id):
            return False, "You're already signed up."
        if self.signup_count(e.id) >= e.capacity:
            return False, f"Sorry, {e.title} is full."
        self.signups.append((e.id, username))
        self.get_user(username).points += POINTS_EVENT
        self.save()
        return True, f"You're signed up for {e.title}! +{POINTS_EVENT} points"

    def leave_event(self, username, event_id):
        if not self.is_signed_up(username, int(event_id)):
            return False, "You're not signed up for that."
        self.signups.remove((int(event_id), username))
        user = self.get_user(username)
        user.points = max(0, user.points - POINTS_EVENT)
        self.save()
        return True, "You left the event."

    # =====================================================================
    # Reports and calendar  (Week 10)
    # =====================================================================
    def most_borrowed(self, top=10):
        counts = {}
        for b in self.bookings:
            if b.status != "cancelled":
                name = self.resource_name(b.resource_id)
                counts[name] = counts.get(name, 0) + 1
        return sorted(counts.items(), key=lambda pair: pair[1], reverse=True)[:top]

    def bookings_by_type(self):
        counts = {}
        for b in self.bookings:
            r = self.get_resource(b.resource_id)
            if b.status != "cancelled" and r:
                counts[r.type] = counts.get(r.type, 0) + 1
        return sorted(counts.items(), key=lambda pair: pair[1], reverse=True)

    def bookings_on(self, day, resource_id=None):
        start = datetime(day.year, day.month, day.day)
        end = start + timedelta(days=1)
        return [b for b in self.bookings
                if b.status != "cancelled" and b.start < end and start < b.end
                and (resource_id is None or b.resource_id == resource_id)]

    def events_on(self, day):
        return [e for e in self.events if e.start.date() == day]

    def build_report(self, now=None, for_admin=False):
        now = now or datetime.now()
        line = "=" * 52
        lines = [line, "  GDM TOWNSHIP - COMMUNITY RESOURCE REPORT",
                 f"  Made: {nice_time(now)}", line, ""]

        in_use = [b for b in self.bookings if self.booking_status(b, now) == "In use"]
        upcoming = [b for b in self.bookings if self.booking_status(b, now) == "Upcoming"]
        overdue = self.overdue_bookings(now)
        lines += ["SUMMARY",
                  f"  Resources:          {len(self.resources)} kinds "
                  f"({sum(r.quantity for r in self.resources)} items total)",
                  f"  In repair:          {sum(1 for r in self.resources if r.in_repair)}",
                  f"  In use right now:   {len(in_use)}",
                  f"  Upcoming bookings:  {len(upcoming)}",
                  f"  Overdue items:      {len(overdue)}",
                  f"  Upcoming events:    {len(self.upcoming_events(now))}",
                  f"  Registered users:   {len(self.users)}", ""]

        lines.append("MOST BORROWED")
        for i, (name, count) in enumerate(self.most_borrowed(10), start=1):
            lines.append(f"  {i:>2}. {name:<28} {count}")
        lines.append("")

        lines.append("BOOKINGS BY TYPE")
        for rtype, count in self.bookings_by_type():
            lines.append(f"  {rtype:<28} {count}")
        lines.append("")

        lines.append("TODAY'S BOOKINGS")
        todays = self.bookings_on(now.date())
        for b in todays:
            lines.append(f"  {self.resource_name(b.resource_id):<26} {b.username:<10} "
                         f"{b.start.strftime('%I:%M %p')} - {b.end.strftime('%b %d %I:%M %p')}")
        if not todays:
            lines.append("  (none)")
        lines.append("")

        lines.append("OVERDUE ITEMS")
        for b in overdue:
            days_late = (now - b.end).days
            lines.append(f"  {self.resource_name(b.resource_id):<26} {b.username:<10} "
                         f"due {b.end.strftime('%b %d')} ({days_late} days late)")
        if not overdue:
            lines.append("  (none)")
        lines.append("")

        lines.append("UPCOMING EVENTS")
        for e in self.upcoming_events(now):
            lines.append(f"  {nice_time(e.start)}  {e.title:<22} "
                         f"{self.signup_count(e.id)}/{e.capacity} signed up")
        lines.append("")

        lines.append("TOP RATED")
        rated = [(self.average_rating(r.id), r.name) for r in self.resources
                 if self.average_rating(r.id) is not None]
        for avg, name in sorted(rated, reverse=True)[:5]:
            lines.append(f"  {name:<28} {avg:.1f} stars")
        if not rated:
            lines.append("  (no reviews yet)")
        lines.append("")

        if for_admin:
            lines.append("USERS (admin only)")
            lines.append(f"  {'User':<10} {'Role':<6} {'Points':>6} {'Level':<7} "
                         f"{'Owes':>7} {'Late':>4}  Banned")
            for u in self.users:
                lines.append(f"  {u.username:<10} {u.role:<6} {u.points:>6} {u.level():<7} "
                             f"${u.fees_owed:>6.2f} {u.late_count:>4}  "
                             f"{'YES' if u.banned else ''}")
            total = sum(u.fees_owed for u in self.users)
            lines += ["", f"  Total late fees owed: ${total:.2f}", ""]

        return "\n".join(lines)

    def save_report(self, text, now=None):
        now = now or datetime.now()
        path = self.store.path(f"report_{now.strftime('%Y-%m-%d_%H%M')}.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return os.path.abspath(path)
