
# CUSTOMER DETAILS

from old_files_backup.database import db_query
import hashlib


class Customer:

    def __init__(self, username, password, name, age, city, account_no):

        self.__username = username

        # Password hashing
        self.__password = hashlib.sha256(
            password.encode()
        ).hexdigest()

        self.__name = name
        self.__age = age
        self.__city = city
        self.__account_no = account_no

    def createuser(self):

        query = """
        INSERT INTO customers
        (username, password, name, age, city, balance, account_no, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """

        values = (
            self.__username,
            self.__password,
            self.__name,
            self.__age,
            self.__city,
            0,
            self.__account_no,
            True
        )

        db_query(query, values)

        print("Customer Account Created Successfully!")
