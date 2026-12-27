
# USER REGISTRATION AND SIGNIN

from old_files_backup.database import db_query
from old_files_backup.customer import Customer
import random
import hashlib


# SIGN UP

def SignUp():

    while True:

        username = input("Create Username: ").strip()

        if not username:
            print("Username cannot be empty")
            continue

        temp = db_query(
            "SELECT username FROM customers WHERE username=%s",
            (username,),
            fetch=True
        )

        if temp:
            print("Username Already Exists")
        else:
            break

    print("Username is available. Please Proceed")

    while True:
        password = input("Enter Password: ")

        if len(password) < 6:
            print("Password must contain at least 6 characters")
        else:
            break

    name = input("Enter Name: ").strip()

    while True:
        try:
            age = int(input("Enter Age: "))

            if age <= 0:
                print("Enter valid age")
            else:
                break

        except ValueError:
            print("Age must be a number")

    city = input("Enter City: ").strip()

    # Generate unique account number

    while True:

        account_no = random.randint(10000000, 99999999)

        temp = db_query(
            "SELECT account_no FROM customers WHERE account_no=%s",
            (account_no,),
            fetch=True
        )

        if not temp:
            break

    print("\nYour Account Number:", account_no)

    # Create Customer Object

    cobj = Customer(
        username,
        password,
        name,
        age,
        city,
        account_no
    )

    cobj.createuser()


# SIGN IN

def SignIn():

    username = input("Enter Username: ").strip()

    temp = db_query(
        "SELECT password, status FROM customers WHERE username=%s",
        (username,),
        fetch=True
    )

    if not temp:
        print("Username not found")
        return None

    stored_password = temp[0][0]
    status = temp[0][1]

    if not status:
        print("Your account is inactive")
        return None

    while True:

        password = input(
            f"Welcome {username.capitalize()}, Enter Password: "
        )

        hashed_password = hashlib.sha256(
            password.encode()
        ).hexdigest()

        if hashed_password == stored_password:

            print("SignIn Successfully!")
            return username

        else:
            print("Wrong Password")

            choice = input("Try Again? (y/n): ").lower()

            if choice != "y":
                return None
