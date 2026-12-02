"""
GDM Township CRMS - Tests (Week 13: Testing & Debugging)

Run in VS Code:  open this file and click the Run button,
or in the terminal type:   python -m unittest test_crms.py -v

Every test uses its own empty temporary folder, so your real data is never touched.
Every test uses a fixed "now" time so the results are always the same.
"""
import shutil
import tempfile
import unittest
from datetime import datetime, timedelta

from backend import CRMS

NOW = datetime(2030, 6, 3, 9, 0)          # a Monday morning
TOMORROW_2PM = datetime(2030, 6, 4, 14, 0)
SATURDAY = datetime(2030, 6, 8, 10, 0)

# Resource ids from resources.py
LAWNMOWER, PRESSURE_WASHER, PARTY_ROOM, HUNGER_GAMES = 1, 5, 6, 12
POOL, BIKE, BOUNCE_HOUSE = 21, 24, 34


class CRMSTestCase(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.crms = CRMS(self.folder, demo_data=False)
        self.crms.register("maya", "pass123", 19)
        self.crms.register("dya", "pass123", 19)
        self.crms.register("kid", "pass123", 10)

    def tearDown(self):
        shutil.rmtree(self.folder)

    def book(self, user, rid, start, length=1):
        return self.crms.book(user, rid, start, length, now=NOW)


class TestUsers(CRMSTestCase):
    def test_login_works_with_right_password(self):
        user, _ = self.crms.login("maya", "pass123")
        self.assertIsNotNone(user)

    def test_login_fails_with_wrong_password(self):
        user, _ = self.crms.login("maya", "wrong")
        self.assertIsNone(user)

    def test_cannot_register_same_name_twice(self):
        ok, _ = self.crms.register("maya", "other", 20)
        self.assertFalse(ok)

    def test_register_checks_age_is_a_number(self):
        ok, _ = self.crms.register("newperson", "pass123", "ten")
        self.assertFalse(ok)

    def test_password_is_not_saved_as_plain_text(self):
        with open(self.crms.store.path("users.csv")) as f:
            self.assertNotIn("pass123", f.read())

    def test_change_password(self):
        ok, _ = self.crms.change_password("maya", "wrong", "newpass")
        self.assertFalse(ok)
        ok, _ = self.crms.change_password("maya", "pass123", "newpass")
        self.assertTrue(ok)
        self.assertIsNone(self.crms.login("maya", "pass123")[0])
        self.assertIsNotNone(self.crms.login("maya", "newpass")[0])

    def test_update_age(self):
        ok, _ = self.crms.update_age("maya", "abc")
        self.assertFalse(ok)
        self.crms.update_age("maya", 21)
        self.assertEqual(self.crms.get_user("maya").age, 21)

    def test_admin_account_exists(self):
        user, _ = self.crms.login("admin", "admin123")
        self.assertTrue(user.is_admin())


class TestBooking(CRMSTestCase):
    def test_book_free_resource(self):
        ok, _ = self.book("maya", POOL, TOMORROW_2PM, 2)
        self.assertTrue(ok)

    def test_cannot_double_book_when_only_one(self):
        self.book("maya", POOL, TOMORROW_2PM, 2)
        ok, msg = self.book("dya", POOL, TOMORROW_2PM + timedelta(hours=1), 2)
        self.assertFalse(ok)
        self.assertIn("Next available", msg)

    def test_next_available_is_when_first_booking_ends(self):
        self.book("maya", POOL, TOMORROW_2PM, 2)
        pool = self.crms.get_resource(POOL)
        soonest = self.crms.next_available(pool, TOMORROW_2PM, 2)
        self.assertEqual(soonest, TOMORROW_2PM + timedelta(hours=2))

    def test_many_people_can_book_when_there_are_many(self):
        for i in range(6):          # GDM owns 6 bikes
            self.crms.register(f"rider{i}", "pass123", 20)
            ok, _ = self.book(f"rider{i}", BIKE, TOMORROW_2PM, 2)
            self.assertTrue(ok)
        ok, _ = self.book("maya", BIKE, TOMORROW_2PM, 2)   # 7th bike: none left
        self.assertFalse(ok)

    def test_cannot_book_longer_than_max(self):
        ok, _ = self.book("maya", POOL, TOMORROW_2PM, 5)     # pool max is 2 hours
        self.assertFalse(ok)

    def test_cannot_book_in_the_past(self):
        ok, _ = self.book("maya", POOL, NOW - timedelta(days=1), 1)
        self.assertFalse(ok)

    def test_weekend_only_rule(self):
        ok, _ = self.book("maya", BOUNCE_HOUSE, TOMORROW_2PM, 1)   # Tuesday
        self.assertFalse(ok)
        ok, _ = self.book("maya", BOUNCE_HOUSE, SATURDAY, 1)
        self.assertTrue(ok)

    def test_age_rule(self):
        ok, _ = self.book("kid", PRESSURE_WASHER, TOMORROW_2PM, 1)
        self.assertFalse(ok)

    def test_in_repair_cannot_be_booked(self):
        self.crms.set_repair(LAWNMOWER, True, now=NOW)
        ok, _ = self.book("maya", LAWNMOWER, TOMORROW_2PM, 1)
        self.assertFalse(ok)

    def test_banned_user_cannot_book(self):
        self.crms.set_banned("maya", True)
        ok, _ = self.book("maya", POOL, TOMORROW_2PM, 1)
        self.assertFalse(ok)

    def test_free_slots_skip_booked_hours(self):
        self.book("maya", POOL, TOMORROW_2PM, 2)
        pool = self.crms.get_resource(POOL)
        slots = self.crms.free_slots(pool, TOMORROW_2PM.date(), 1, now=NOW)
        self.assertNotIn(TOMORROW_2PM, slots)
        self.assertIn(TOMORROW_2PM + timedelta(hours=2), slots)


class TestReturnsAndFees(CRMSTestCase):
    def borrow_book_now(self):
        """Maya borrows The Hunger Games right now for 14 days."""
        self.book("maya", HUNGER_GAMES, NOW, 14)
        return self.crms.bookings[-1]

    def test_on_time_return_gives_points(self):
        b = self.borrow_book_now()
        ok, _ = self.crms.return_item(b.id, "maya", now=NOW + timedelta(days=3))
        self.assertTrue(ok)
        self.assertEqual(self.crms.get_user("maya").points, 10)

    def test_late_return_charges_fee(self):
        b = self.borrow_book_now()
        self.crms.return_item(b.id, "maya", now=NOW + timedelta(days=16))  # 2 days late
        maya = self.crms.get_user("maya")
        self.assertEqual(maya.fees_owed, 2.00)
        self.assertEqual(maya.late_count, 1)

    def test_overdue_shows_up(self):
        self.borrow_book_now()
        overdue = self.crms.overdue_bookings(now=NOW + timedelta(days=20))
        self.assertEqual(len(overdue), 1)

    def test_too_many_fees_blocks_booking(self):
        self.crms.get_user("maya").fees_owed = 10.00
        ok, _ = self.book("maya", POOL, TOMORROW_2PM, 1)
        self.assertFalse(ok)

    def test_cancel_frees_the_spot(self):
        self.book("maya", POOL, TOMORROW_2PM, 2)
        b = self.crms.bookings[-1]
        ok, _ = self.crms.cancel(b.id, "maya", now=NOW)
        self.assertTrue(ok)
        ok, _ = self.book("dya", POOL, TOMORROW_2PM, 2)
        self.assertTrue(ok)

    def test_cannot_cancel_someone_elses_booking(self):
        self.book("maya", POOL, TOMORROW_2PM, 2)
        ok, _ = self.crms.cancel(self.crms.bookings[-1].id, "dya", now=NOW)
        self.assertFalse(ok)


class TestWaitlist(CRMSTestCase):
    def test_waitlist_gets_booking_when_cancelled(self):
        self.book("maya", POOL, TOMORROW_2PM, 2)
        ok, _ = self.crms.join_waitlist("dya", POOL, TOMORROW_2PM, 2, now=NOW)
        self.assertTrue(ok)
        self.crms.cancel(self.crms.bookings[0].id, "maya", now=NOW)
        dya_bookings = self.crms.bookings_for("dya")
        self.assertEqual(len(dya_bookings), 1)
        self.assertEqual(self.crms.waitlist, [])
        self.assertTrue(any("Good news" in n.message for n in self.crms.notifications_for("dya")))

    def test_cannot_waitlist_if_free(self):
        ok, _ = self.crms.join_waitlist("dya", POOL, TOMORROW_2PM, 2, now=NOW)
        self.assertFalse(ok)


class TestEventsAndExtras(CRMSTestCase):
    def make_event(self, capacity=1):
        self.crms.create_event("Movie Night", TOMORROW_2PM, 2, "GDM Community Center",
                               "Fun", capacity, now=NOW)
        return self.crms.events[-1].id

    def test_signup_and_capacity(self):
        eid = self.make_event(capacity=1)
        ok, _ = self.crms.signup_event("maya", eid, now=NOW)
        self.assertTrue(ok)
        ok, _ = self.crms.signup_event("dya", eid, now=NOW)   # full
        self.assertFalse(ok)

    def test_cannot_sign_up_twice(self):
        eid = self.make_event(capacity=5)
        self.crms.signup_event("maya", eid, now=NOW)
        ok, _ = self.crms.signup_event("maya", eid, now=NOW)
        self.assertFalse(ok)

    def test_review_only_after_borrowing(self):
        ok, _ = self.crms.add_review("maya", LAWNMOWER, 5, "Great", now=NOW)
        self.assertFalse(ok)
        self.book("maya", LAWNMOWER, NOW, 1)
        ok, _ = self.crms.add_review("maya", LAWNMOWER, 5, "Great", now=NOW + timedelta(hours=1))
        self.assertTrue(ok)
        self.assertEqual(self.crms.average_rating(LAWNMOWER), 5)

    def test_favorites(self):
        self.crms.toggle_favorite("maya", POOL)
        self.assertEqual([r.id for r in self.crms.search(favorites_of="maya")], [POOL])

    def test_search_by_name_and_type(self):
        self.assertEqual(self.crms.search("lawn")[0].name, "Lawnmower")
        self.assertTrue(all(r.type == "Books" for r in self.crms.search(rtype="Books")))

    def test_admin_add_and_remove_resource(self):
        ok, _ = self.crms.add_resource("Snow Blower", "Tools & Yard", "GDM Tool Shed",
                                       2, "days", 2)
        self.assertTrue(ok)
        new = self.crms.search("Snow Blower")[0]
        ok, _ = self.crms.remove_resource(new.id, now=NOW)
        self.assertTrue(ok)
        self.assertEqual(self.crms.search("Snow Blower"), [])

    def test_admin_update_resource(self):
        ok, _ = self.crms.update_resource(POOL, "Big Public Pool", "Recreation",
                                          "GDM Aquatic Center", 2, "hours", 3, True)
        self.assertTrue(ok)
        pool = self.crms.get_resource(POOL)
        self.assertEqual((pool.name, pool.quantity, pool.max_loan), ("Big Public Pool", 2, 3))

    def test_cannot_lower_quantity_below_bookings(self):
        self.book("maya", BIKE, TOMORROW_2PM, 2)
        self.book("dya", BIKE, TOMORROW_2PM, 2)
        ok, _ = self.crms.update_resource(BIKE, "Bike", "Recreation", "GDM Rec Center",
                                          1, "hours", 8, now=NOW)
        self.assertFalse(ok)

    def test_report_counts_bookings(self):
        self.book("maya", POOL, TOMORROW_2PM, 1)
        self.book("dya", POOL, TOMORROW_2PM + timedelta(hours=3), 1)
        self.assertEqual(self.crms.most_borrowed(1), [("Public Pool", 2)])
        self.assertIn("Public Pool", self.crms.build_report(now=NOW))


class TestSaving(CRMSTestCase):
    def test_data_is_still_there_after_restart(self):
        self.book("maya", POOL, TOMORROW_2PM, 2)
        self.crms.toggle_favorite("maya", BIKE)
        restarted = CRMS(self.folder)          # like closing and opening the program
        self.assertEqual(len(restarted.bookings), 1)
        self.assertEqual(restarted.bookings[0].start, TOMORROW_2PM)
        self.assertTrue(restarted.is_favorite("maya", BIKE))
        self.assertIsNotNone(restarted.login("maya", "pass123")[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
