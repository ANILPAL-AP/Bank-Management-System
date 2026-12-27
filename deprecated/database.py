
# DATABASE CONNECTION

import mysql.connector as sql

mydb = sql.connect(
    host="localhost",
    user="root",
    password="password",
    database="bank"
)


def db_query(query, params=None, fetch=False):
    cursor = mydb.cursor(buffered=True)

    try:
        cursor.execute(query, params or ())

        if fetch:
            result = cursor.fetchall()
            return result

        mydb.commit()
        return cursor.rowcount

    except Exception:
        mydb.rollback()
        raise

    finally:
        cursor.close()


# CREATE CUSTOMER TABLE

def createcustomerTable():

    query = """
    CREATE TABLE IF NOT EXISTS customers (
        username VARCHAR(50) PRIMARY KEY,
        password VARCHAR(255) NOT NULL,
        name VARCHAR(100) NOT NULL,
        age INT,
        city VARCHAR(100),
        balance DECIMAL(12,2) NOT NULL DEFAULT 0,
        account_no BIGINT UNIQUE NOT NULL,
        status BOOLEAN DEFAULT TRUE
    )
    """

    db_query(query)


# CREATE TRANSACTION TABLE

def createTransactionTable():

    query = """
    CREATE TABLE IF NOT EXISTS transactions (
        transaction_id INT AUTO_INCREMENT PRIMARY KEY,
        account_no INT NOT NULL,
        transaction_type VARCHAR(30) NOT NULL,
        amount DECIMAL(12,2) NOT NULL,
        related_account INT,
        remarks VARCHAR(100),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """

    db_query(query)



# INITIALIZE DATABASE

if __name__ == "__main__":

    createcustomerTable()
    createTransactionTable()

    print("Bank Database Tables Created Successfully!")
