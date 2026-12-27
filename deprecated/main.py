
from old_files_backup.register import *
from old_files_backup.bank import Bank
from old_files_backup.database import db_query
status = False

print("Welcome to Anil Banking Project")

while True:
    try:
        register = int(input(
            "1. SignUp\n"
            "2. SignIn\n"
            ">>> "
        ))

        if register == 1:
            SignUp()

        if register == 2:

            username = SignIn()

            if username:
                status = True
                break

        else:
            print("Please enter valid input from options")

    except ValueError:
        print("Invalid Input! Try Again with Numbers")



while status:

    try:
        facility = int(input(
    "\n1. Balance Enquiry\n"
    "2. Cash Deposit\n"
    "3. Cash Withdraw\n"
    "4. Fund Transfer\n"
    "5. Transaction History\n"
    "6. My Account\n"
    "7. Change password\n"
    "8. Exit\n"
    ">>> "
))

        if facility < 1 or facility > 8:
            print("Please enter valid option")

        else:
            result = db_query(
                "SELECT account_no FROM customers WHERE username=%s",
                (username,),
                fetch=True
            )

            if not result:
                print("Account not found")
                status = False
                continue

            account_no = result[0][0]
            bobj = Bank(username, account_no)

            if facility == 1:
                bobj.balance_enquiry()

            elif facility == 2:
                amount = input("Enter Deposit Amount: ")
                bobj.deposit(amount)

            elif facility == 3:
                amount = input("Enter Withdraw Amount: ")
                bobj.withdraw(amount)

            elif facility == 4:
                receiver_account = input("Enter Receiver Account Number: ")
                amount = input("Enter Transfer Amount: ")
                bobj.fund_transfer(receiver_account, amount)

            elif facility == 5:
                bobj.transaction_history()
            
            elif facility==6:
                bobj.customer_profile()
            
            elif facility == 7:
                current_password = input("Enter Current Password: ")
                new_password = input("Enter New Password: ")
                confirm_password = input("Confirm New Password: ")

                bobj.change_password(
                current_password,
                new_password,
                confirm_password
    )
            elif facility == 8:
                print("Thank you for using Anil Banking Project")
                status = False

    except ValueError:
        print("Invalid Input! Enter Numbers Only")
