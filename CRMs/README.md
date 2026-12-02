# GDM Township – Community Resource Management System (CRMS)

BE1600 semester project by Graham, Dya and Maya.

## How to run it (VS Code)
1. Put all the files in one folder called `crms` and open that folder in VS Code (File → Open Folder).
2. Open `gui.py` and click the ▶ Run button.
3. Log in with a demo account:

| Username | Password  | Role  |
|----------|-----------|-------|
| admin    | admin123  | admin |
| graham   | graham123 | user  |
| dya      | dya123    | user  |
| maya     | maya123   | user  |

Or click **Create an account** to make a new user.

**Text version:** open `main.py` and click ▶. You use it by typing menu numbers in the terminal. It shares the same saved data as the window version.

To run the tests: open `test_crms.py` and click ▶, or type `python -m unittest test_crms.py -v` in the terminal.

To start over with fresh demo data: close the program and delete the `data` folder. It gets rebuilt the next time you run.

## Files

| File | What it does | Plan week |
|------|--------------|-----------|
| `resources.py` | The starting list of 50 GDM resources | Week 3 |
| `models.py` | Classes: Resource, User, Booking, Event, WaitlistEntry, Review, Notification | Week 11 |
| `storage.py` | Saves and loads CSV files in the `data` folder | Week 5 |
| `backend.py` | All the logic: login, booking, returns, fees, waitlist, events, reports, admin | Weeks 4, 6, 7, 9, 10 |
| `main.py` | Text-based version with typed menus (CRMS v1.0) | Weeks 6, 8 |
| `gui.py` | The Tkinter window with tabs | Weeks 12, 14 |
| `test_crms.py` | 37 automatic tests | Week 13 |
| `data/` | Made automatically. Holds all saved data as CSV files (open them in Excel) | Week 5 |

## Features
**Required**
- Register and log in, with passwords stored scrambled (hashed)
- Manage your account: change your password and update your age (My Account tab)
- Admins can add, **update** (edit name, type, location, quantity, loan time, rules) and remove resources
- A text-based version (`main.py`) and a window version (`gui.py`)
- Admin and regular user roles
- 50 resources in 10 types, each with a quantity and a loan time in hours or days
- Book by picking a date, time and length from dropdowns
- Shows the next available time when something is booked
- Return and cancel
- Community events with sign-ups and capacity limits
- Text reports, which can be saved to a file
- Everything is saved after you close the program

**Extra features**
- **Waitlist:** if something is booked, join the waitlist. When it frees up, it's booked for you automatically and you get a notification.
- **Late fees:** $1 per hour or day late. You can't book if you owe $10 or more.
- **Points and levels:** +10 for on-time returns, +2 for reviews, +3 for event sign-ups. Levels are Bronze, Silver and Gold.
- **Item rules:** Bounce House is weekends only. Pressure Washer and Grill are 18+, Lawnmower is 16+, Kayak is 12+.
- **Places vs items:** rooms, the pool and courts are booked for a time and don't need to be returned.
- **Search and filter** by name and type, plus a favorites list
- **"Show free times"** lists every open time slot on a day
- **Star ratings and reviews.** You can only review things you've borrowed.
- **Notifications** for waitlist bookings, cancelled events, items going in for repair and fee payments
- **Overdue warning** pops up when you log in
- **Calendar tab:** month view colored by how busy each day is. Click a day for details.
- **Bar chart** of the most borrowed items or bookings by type
- **Admin tools:** add or remove resources, mark items in repair, ban or unban users, mark fees paid, make someone an admin, create or delete events, see all bookings
- Admins are warned when someone has been late 3 times
- GDM Township logo and colors

## Settings you can change
The top of `backend.py` has the late fee amount, the fee limit, the points values, the opening hours and the item rules.
