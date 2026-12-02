from datetime import datetime, timedelta
from resources import resources

# Every borrow gets saved here: who has it and when it's due back
loans = []


def list_resources():
    for r in resources:
        print(f"{r['id']}: {r['name']} ({r['type']}) - {r['status']} - "
              f"{r['available']} of {r['quantity']} left, "
              f"max {r['max_loan']} {r['loan_unit']}")


def find_resource(resource_id):
    for r in resources:
        if r["id"] == resource_id:
            return r
    return None


def borrow(resource_id, username):
    r = find_resource(resource_id)
    if r is None:
        print("No - that resource doesn't exist.")
        return False

    if r["available"] > 0:
        r["available"] -= 1
        if r["available"] == 0:
            r["status"] = "booked"

        # Work out the due time
        now = datetime.now()
        if r["loan_unit"] == "hours":
            due = now + timedelta(hours=r["max_loan"])
        else:
            due = now + timedelta(days=r["max_loan"])

        loans.append({"resource_id": resource_id, "username": username,
                      "borrowed_on": now, "due": due})
        print(f"Yes - {username} borrowed {r['name']}. "
              f"Due back {due.strftime('%b %d at %I:%M %p')}.")
        return True
    else:
        print(f"No - {r['name']} is booked. None left right now.")
        return False


def return_item(resource_id, username):
    for loan in loans:
        if loan["resource_id"] == resource_id and loan["username"] == username:
            loans.remove(loan)
            r = find_resource(resource_id)
            r["available"] += 1
            r["status"] = "available"
            if datetime.now() > loan["due"]:
                print(f"{r['name']} returned LATE.")
            else:
                print(f"{r['name']} returned on time. Thanks!")
            return True
    print("No - that person doesn't have that item.")
    return False


if __name__ == "__main__":
    # Try it out: the Public Pool (id 21) only has 1, so the 2nd person gets "No"
    borrow(21, "maya")
    borrow(21, "dya")
    print(find_resource(21)["status"])
    return_item(21, "maya")
    print(find_resource(21)["status"])
    borrow(1, "graham")