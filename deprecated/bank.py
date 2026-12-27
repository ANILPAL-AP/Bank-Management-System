
# BANK SERVICES
import hashlib
from old_files_backup.database import db_query, mydb
from decimal import Decimal, InvalidOperation


class Bank:

    def __init__(self, username, account_no):

        self.__username = username
        self.__account_no = account_no

    # BALANCE ENQUIRY

    def balance_enquiry(self):

        query = """
        SELECT balance
        FROM customers
        WHERE username=%s AND account_no=%s AND status=1
        """

        result = db_query(
            query,
            (self.__username, self.__account_no),
            fetch=True
        )

        if result:
            print("\nAccount Number:", self.__account_no)
            print("Available Balance: Rs.", result[0][0])
            return True

        print("Account not found or inactive")
        return False

    # CASH DEPOSIT

    def deposit(self, amount):

        try:
            amount = Decimal(str(amount))

            if not amount.is_finite() or amount <= 0:
                print("Please enter a valid deposit amount")
                return False

            amount = amount.quantize(Decimal("0.01"))

        except InvalidOperation:
            print("Invalid Amount")
            return False

        cursor = mydb.cursor()

        try:

            if mydb.in_transaction:
                mydb.rollback()

            mydb.start_transaction()

            # Lock customer row during transaction

            cursor.execute(
                """
                SELECT balance
                FROM customers
                WHERE username=%s AND account_no=%s AND status=1
                FOR UPDATE
                """,
                (self.__username, self.__account_no)
            )

            result = cursor.fetchone()

            if result is None:
                mydb.rollback()
                print("Account not found or inactive")
                return False

            # Update customer balance

            cursor.execute(
                """
                UPDATE customers
                SET balance = balance + %s
                WHERE username=%s AND account_no=%s
                """,
                (amount, self.__username, self.__account_no)
            )

            # Save transaction record

            cursor.execute(
                """
                INSERT INTO transactions
                (account_no, transaction_type, amount, remarks)
                VALUES (%s, %s, %s, %s)
                """,
                (
                    self.__account_no,
                    "DEPOSIT",
                    amount,
                    "Cash Deposit"
                )
            )

            mydb.commit()

            print("\nCash Deposited Successfully!")
            print("Deposited Amount: Rs.", amount)

            self.balance_enquiry()

            return True

        except Exception as e:

            mydb.rollback()
            print("Deposit Failed:", e)
            return False

        finally:
            cursor.close()

    # CASH WITHDRAW

    def withdraw(self, amount):

        try:
            amount = Decimal(str(amount))

            if not amount.is_finite() or amount <= 0:
                print("Please enter a valid amount")
                return False

            amount = amount.quantize(Decimal("0.01"))

        except InvalidOperation:
            print("Invalid Amount")
            return False

        cursor = mydb.cursor()

        try:

            if mydb.in_transaction:
                mydb.rollback()

            mydb.start_transaction()
            # Check current balance and lock row

            cursor.execute(
                """
                SELECT balance
                FROM customers
                WHERE username=%s AND account_no=%s AND status=1
                FOR UPDATE
                """,
                (self.__username, self.__account_no)
            )

            result = cursor.fetchone()

            if result is None:
                mydb.rollback()
                print("Account not found or inactive")
                return False

            balance = Decimal(str(result[0]))

            # Check sufficient balance

            if balance < amount:
                mydb.rollback()
                print("Insufficient Balance!")
                print("Available Balance:", balance)
                return False

            # Update balance

            cursor.execute(
                """
                UPDATE customers
                SET balance = balance - %s
                WHERE username=%s AND account_no=%s
                """,
                (amount, self.__username, self.__account_no)
            )

            # Save transaction

            cursor.execute(
                """
                INSERT INTO transactions
                (account_no, transaction_type, amount, remarks)
                VALUES (%s, %s, %s, %s)
                """,
                (
                    self.__account_no,
                    "WITHDRAW",
                    amount,
                    "Cash Withdrawal"
                )
            )

            mydb.commit()

            print("\nCash Withdraw Successfully!")
            print("Withdraw Amount:", amount)

            self.balance_enquiry()

            return True

        except Exception as e:

            mydb.rollback()
            print("Withdrawal Failed:", e)
            return False

        finally:
            cursor.close()
            

    # FUND TRANSFER

    def fund_transfer(self, receiver_account, amount):
        try:
            amount = Decimal(str(amount))
            receiver_account = int(receiver_account)

            if not amount.is_finite() or amount <= 0:
                print("Invalid transfer amount")
                return False

            amount = amount.quantize(Decimal("0.01"))

            if receiver_account == self.__account_no:
                print("Cannot transfer to your own account")
                return False

        except (ValueError, InvalidOperation):
            print("Invalid input")
            return False

        cursor = mydb.cursor()

        try:
            if mydb.in_transaction:
                mydb.rollback()

            mydb.start_transaction()

            accounts = sorted([self.__account_no, receiver_account])

            cursor.execute("""
                SELECT account_no, balance
                FROM customers
                WHERE account_no IN (%s, %s)
                AND status = 1
                ORDER BY account_no
                FOR UPDATE
            """, (accounts[0], accounts[1]))

            rows = cursor.fetchall()

            if len(rows) != 2:
                mydb.rollback()
                print("Receiver account not found or inactive")
                return False

            balances = {
                row[0]: Decimal(str(row[1]))
                for row in rows
            }

            sender_balance = balances[self.__account_no]

            if sender_balance < amount:
                mydb.rollback()
                print("Insufficient Balance")
                return False

            cursor.execute("""
                UPDATE customers
                SET balance = balance - %s
                WHERE account_no = %s
            """, (amount, self.__account_no))

            cursor.execute("""
                UPDATE customers
                SET balance = balance + %s
                WHERE account_no = %s
            """, (amount, receiver_account))

            cursor.execute("""
                INSERT INTO transactions
                (account_no, transaction_type, amount,
                related_account, remarks)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                self.__account_no, "TRANSFER_OUT",
                amount, receiver_account, "Fund Transfer Sent"
            ))

            cursor.execute("""
                INSERT INTO transactions
                (account_no, transaction_type, amount,
                related_account, remarks)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                receiver_account, "TRANSFER_IN",
                amount, self.__account_no, "Fund Transfer Received"
            ))

            mydb.commit()

            print("Fund Transfer Successfully!")
            print("Transferred Amount:", amount)
            print("Receiver Account:", receiver_account)

            self.balance_enquiry()
            return True

        except Exception as e:
            mydb.rollback()
            print("Transfer Failed:", e)
            return False

        finally:
            cursor.close()
            
    def transaction_history(self):
        query = """
        SELECT transaction_id, transaction_type, amount,
            related_account, remarks, created_at
        FROM transactions
        WHERE account_no = %s
        ORDER BY created_at DESC
        """

        result = db_query(
            query,
            (self.__account_no,),
            fetch=True
        )

        if not result:
            print("No Transaction History Found")
            return

        print("\n========== TRANSACTION HISTORY ==========")

        for row in result:
            print("----------------------------------")
            print("Transaction ID:", row[0])
            print("Type:", row[1])
            print("Amount: Rs.", row[2])
            print("Related Account:", row[3])
            print("Remarks:", row[4])
            print("Date:", row[5])

        print("----------------------------------")  
            # CUSTOMER PROFILE

    def customer_profile(self):

        query = """
        SELECT username, name, age, city,
               account_no, balance, status
        FROM customers
        WHERE username = %s AND account_no = %s
        """

        result = db_query(
            query,
            (self.__username, self.__account_no),
            fetch=True
        )

        if not result:
            print("Customer Profile Not Found")
            return

        customer = result[0]

        print("\n========== MY ACCOUNT ==========")
        print("Username      :", customer[0])
        print("Customer Name :", customer[1])
        print("Age           :", customer[2])
        print("City          :", customer[3])
        print("Account Number:", customer[4])
        print("Balance       : Rs.", customer[5])
        print("Account Status:", "Active" if customer[6] else "Inactive")
        print("================================")      
    # CHANGE PASSWORD

    def change_password(self, current_password, new_password, confirm_password):

        # Check new password length
        if len(new_password) < 6:
            print("New password must contain at least 6 characters")
            return False

        # Check confirmation
        if new_password != confirm_password:
            print("New Password and Confirm Password do not match")
            return False

        # Get current password from database
        result = db_query(
            "SELECT password FROM customers WHERE username=%s",
            (self.__username,),
            fetch=True
        )

        if not result:
            print("Customer not found")
            return False

        stored_password = result[0][0]

        # Verify current password
        current_hash = hashlib.sha256(
            current_password.encode()
        ).hexdigest()

        if current_hash != stored_password:
            print("Current Password is Incorrect")
            return False

        # Hash new password
        new_hash = hashlib.sha256(
            new_password.encode()
        ).hexdigest()

        # Update password
        db_query(
            "UPDATE customers SET password=%s WHERE username=%s",
            (new_hash, self.__username)
        )

        print("Password Changed Successfully!")
        return True            