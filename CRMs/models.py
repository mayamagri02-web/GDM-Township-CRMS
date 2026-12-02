"""
GDM Township CRMS - Classes (Week 11: Object-Oriented Programming)

Each class is one "thing" in our system:
    Resource      - something people can borrow or book (lawnmower, pool...)
    User          - a person with an account
    Booking       - one person borrowing one resource for a time
    Event         - a community event people can sign up for
    WaitlistEntry - someone waiting for a resource that was booked
    Review        - star rating + comment for a resource
    Notification  - a message for a user

Every class has:
    to_row()   -> turns the object into a dictionary so we can save it to CSV
    from_row() -> builds the object back from a CSV row when we load
"""
import hashlib
from datetime import datetime, timedelta

TIME_FORMAT = "%Y-%m-%d %H:%M"


# ---------- small helper functions ----------
def time_to_text(t):
    """datetime -> '2026-11-13 14:00' (for saving)."""
    return t.strftime(TIME_FORMAT) if t else ""


def text_to_time(text):
    """'2026-11-13 14:00' -> datetime (for loading)."""
    return datetime.strptime(text, TIME_FORMAT) if text else None


def text_to_bool(text):
    return str(text) == "True"


def hash_password(password):
    """Scramble a password so we never save the real one in the file."""
    return hashlib.sha256(password.encode()).hexdigest()


def nice_time(t):
    """datetime -> 'Fri Nov 13, 02:00 PM' (for showing people)."""
    return t.strftime("%a %b %d, %I:%M %p") if t else ""


# ---------- Resource ----------
class Resource:
    FIELDS = ["id", "name", "type", "location", "quantity", "loan_unit",
              "max_loan", "is_place", "in_repair", "weekend_only", "min_age"]

    def __init__(self, id, name, type, location, quantity, loan_unit, max_loan,
                 is_place=False, in_repair=False, weekend_only=False, min_age=0):
        self.id = int(id)
        self.name = name
        self.type = type
        self.location = location
        self.quantity = int(quantity)      # how many GDM owns
        self.loan_unit = loan_unit         # "hours" or "days"
        self.max_loan = int(max_loan)      # longest you can borrow it
        self.is_place = is_place           # rooms/pool/courts don't get "returned"
        self.in_repair = in_repair         # admin can mark broken items
        self.weekend_only = weekend_only   # rule: only Sat/Sun
        self.min_age = int(min_age)        # rule: must be this old

    def end_time(self, start, length):
        """When a booking ends, if it starts at 'start' and lasts 'length'."""
        if self.loan_unit == "hours":
            return start + timedelta(hours=length)
        return start + timedelta(days=length)

    def rules_text(self):
        rules = []
        if self.weekend_only:
            rules.append("weekends only")
        if self.min_age > 0:
            rules.append(f"must be {self.min_age}+")
        return ", ".join(rules) if rules else "none"

    def to_row(self):
        return {"id": self.id, "name": self.name, "type": self.type,
                "location": self.location, "quantity": self.quantity,
                "loan_unit": self.loan_unit, "max_loan": self.max_loan,
                "is_place": self.is_place, "in_repair": self.in_repair,
                "weekend_only": self.weekend_only, "min_age": self.min_age}

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["name"], row["type"], row["location"],
                   row["quantity"], row["loan_unit"], row["max_loan"],
                   text_to_bool(row["is_place"]), text_to_bool(row["in_repair"]),
                   text_to_bool(row["weekend_only"]), row["min_age"])


# ---------- User ----------
class User:
    FIELDS = ["username", "password_hash", "role", "age", "points",
              "fees_owed", "late_count", "banned"]

    def __init__(self, username, password_hash, role="user", age=18, points=0,
                 fees_owed=0.0, late_count=0, banned=False):
        self.username = username
        self._password_hash = password_hash   # "_" means: don't touch directly
        self.role = role                      # "admin" or "user"
        self.age = int(age)
        self.points = int(points)
        self.fees_owed = float(fees_owed)
        self.late_count = int(late_count)
        self.banned = banned

    def check_password(self, password):
        return hash_password(password) == self._password_hash

    def set_password(self, new_password):
        """The only way to change the password - it gets scrambled first."""
        self._password_hash = hash_password(new_password)

    def is_admin(self):
        return self.role == "admin"

    def level(self):
        """Reward level based on points."""
        if self.points >= 150:
            return "Gold"
        if self.points >= 50:
            return "Silver"
        return "Bronze"

    def to_row(self):
        return {"username": self.username, "password_hash": self._password_hash,
                "role": self.role, "age": self.age, "points": self.points,
                "fees_owed": f"{self.fees_owed:.2f}", "late_count": self.late_count,
                "banned": self.banned}

    @classmethod
    def from_row(cls, row):
        return cls(row["username"], row["password_hash"], row["role"], row["age"],
                   row["points"], row["fees_owed"], row["late_count"],
                   text_to_bool(row["banned"]))


# ---------- Booking ----------
class Booking:
    FIELDS = ["id", "resource_id", "username", "start", "end", "status",
              "returned_at", "late_fee"]

    def __init__(self, id, resource_id, username, start, end, status="active",
                 returned_at=None, late_fee=0.0):
        self.id = int(id)
        self.resource_id = int(resource_id)
        self.username = username
        self.start = start
        self.end = end
        self.status = status            # "active", "returned" or "cancelled"
        self.returned_at = returned_at
        self.late_fee = float(late_fee)

    def overlaps(self, start, end):
        """Does this booking take up any of the time from start to end?"""
        return self.status == "active" and self.start < end and start < self.end

    def to_row(self):
        return {"id": self.id, "resource_id": self.resource_id,
                "username": self.username, "start": time_to_text(self.start),
                "end": time_to_text(self.end), "status": self.status,
                "returned_at": time_to_text(self.returned_at),
                "late_fee": f"{self.late_fee:.2f}"}

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["resource_id"], row["username"],
                   text_to_time(row["start"]), text_to_time(row["end"]),
                   row["status"], text_to_time(row["returned_at"]), row["late_fee"])


# ---------- Event ----------
class Event:
    FIELDS = ["id", "title", "start", "end", "location", "description",
              "capacity", "created_by"]

    def __init__(self, id, title, start, end, location, description, capacity,
                 created_by="admin"):
        self.id = int(id)
        self.title = title
        self.start = start
        self.end = end
        self.location = location
        self.description = description
        self.capacity = int(capacity)
        self.created_by = created_by

    def to_row(self):
        return {"id": self.id, "title": self.title,
                "start": time_to_text(self.start), "end": time_to_text(self.end),
                "location": self.location, "description": self.description,
                "capacity": self.capacity, "created_by": self.created_by}

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["title"], text_to_time(row["start"]),
                   text_to_time(row["end"]), row["location"], row["description"],
                   row["capacity"], row["created_by"])


# ---------- WaitlistEntry ----------
class WaitlistEntry:
    FIELDS = ["id", "resource_id", "username", "start", "length"]

    def __init__(self, id, resource_id, username, start, length):
        self.id = int(id)
        self.resource_id = int(resource_id)
        self.username = username
        self.start = start
        self.length = int(length)

    def to_row(self):
        return {"id": self.id, "resource_id": self.resource_id,
                "username": self.username, "start": time_to_text(self.start),
                "length": self.length}

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["resource_id"], row["username"],
                   text_to_time(row["start"]), row["length"])


# ---------- Review ----------
class Review:
    FIELDS = ["resource_id", "username", "stars", "comment", "date"]

    def __init__(self, resource_id, username, stars, comment, date):
        self.resource_id = int(resource_id)
        self.username = username
        self.stars = int(stars)
        self.comment = comment
        self.date = date

    def to_row(self):
        return {"resource_id": self.resource_id, "username": self.username,
                "stars": self.stars, "comment": self.comment,
                "date": time_to_text(self.date)}

    @classmethod
    def from_row(cls, row):
        return cls(row["resource_id"], row["username"], row["stars"],
                   row["comment"], text_to_time(row["date"]))


# ---------- Notification ----------
class Notification:
    FIELDS = ["id", "username", "message", "created"]

    def __init__(self, id, username, message, created):
        self.id = int(id)
        self.username = username
        self.message = message
        self.created = created

    def to_row(self):
        return {"id": self.id, "username": self.username,
                "message": self.message, "created": time_to_text(self.created)}

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["username"], row["message"],
                   text_to_time(row["created"]))
