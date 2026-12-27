
from old_files_backup.database import db_query
from old_files_backup.bank import Bank

username = input("Enter Username: ")

result = db_query(
    "SELECT account_no FROM customers WHERE username=%s",
    (username,),
    fetch=True
)

if result:

    account_no = result[0][0]

    bobj = Bank(username, account_no)

    print("\n1. Balance Enquiry")
    print("2. Cash Deposit")
    print("3. Cash Withdraw")

    choice = int(input("Enter Choice: "))

    if choice == 1:

        bobj.balance_enquiry()

    elif choice == 2:

        amount = input("Enter Deposit Amount: ")

        bobj.deposit(amount)
    elif choice == 3:

        amount = input("Enter Withdraw Amount: ")

        bobj.withdraw(amount)    

    else:
        print("Invalid Choice")

else:
    print("Customer not found")
