import os
import hashlib
from decimal import Decimal, InvalidOperation
from io import BytesIO

from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, session, send_file
import mysql.connector

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

load_dotenv()

DB_HOST = os.getenv("DB_HOST")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_NAME = os.getenv("DB_NAME")
DB_PORT = int(os.getenv("DB_PORT", "3308"))

SECRET_KEY = os.getenv("SECRET_KEY")

app = Flask(__name__)
app.secret_key = SECRET_KEY


def get_db_connection():
    try:
        conn = mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
            port=DB_PORT,
            connection_timeout=20
        )
        return conn

    except mysql.connector.Error as error:
        print("Database Connection Error:", error)
        raise
# ==========================================
# COMMON FUNCTIONS
# ==========================================

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def get_amount(value):
    try:
        amount = Decimal(value)

        if not amount.is_finite() or amount <= 0:
            return None

        # Existing customers.balance column is INT.
        if amount != amount.to_integral_value():
            return None

        return int(amount)

    except (InvalidOperation, ValueError, TypeError):
        return None


def customer_logged_in():
    return "username" in session


def admin_logged_in():
    return "admin" in session


# ==========================================
# HOME
# ==========================================

@app.route("/")
def home():
    return render_template("home.html")

# ==========================================
# CUSTOMER REGISTRATION
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        age = request.form.get("age", "").strip()
        city = request.form.get("city", "").strip()

        # Basic validation
        if not name or not username or not password or not age.isdigit() or not city:
            return "Please enter valid details."

        if int(age) < 18:
            return "Age must be 18 or above."

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            # Check username
            cursor.execute(
                "SELECT username FROM customers WHERE username = %s",
                (username,)
            )

            if cursor.fetchone():
                return "Username already exists."

            # Generate account number
            import random
            account_no = random.randint(10000000, 99999999)

            cursor.execute(
                "SELECT account_no FROM customers WHERE account_no = %s",
                (account_no,)
            )

            while cursor.fetchone():
                account_no = random.randint(10000000, 99999999)

                cursor.execute(
                    "SELECT account_no FROM customers WHERE account_no = %s",
                    (account_no,)
                )

            # Save customer
            cursor.execute(
                """
                INSERT INTO customers
                (name, username, password, age, city,
                 account_no, balance, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    name,
                    username,
                    hash_password(password),
                    int(age),
                    city,
                    account_no,
                    0,
                    1
                )
            )

            conn.commit()

            return """
            <h2>Registration Successful!</h2>
            <p>Your Account Number: {}</p>
            <a href="/login">Login Now</a>
            """.format(account_no)

        except mysql.connector.Error as error:
            conn.rollback()
            return "Registration failed: {}".format(error)

        finally:
            cursor.close()
            conn.close()

    return render_template("register.html")
# ==========================================
# CUSTOMER LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT username, password, status
            FROM customers
            WHERE username = %s
            """,
            (username,)
        )

        customer = cursor.fetchone()

        cursor.close()
        conn.close()

        if not customer:
            return "Invalid username or password"

        if customer[2] != 1:
            return "Your account is inactive. Please contact admin."

        if hash_password(password) != customer[1]:
            return "Invalid username or password"

        session.clear()
        session["username"] = customer[0]

        return redirect("/dashboard")

    return render_template("login.html")


# ==========================================
# CUSTOMER DASHBOARD
# ==========================================

@app.route("/dashboard")
def dashboard():

    if not customer_logged_in():
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT name, account_no, balance, status
        FROM customers
        WHERE username = %s
        """,
        (session["username"],)
    )

    customer = cursor.fetchone()

    cursor.close()
    conn.close()

    if not customer:
        session.clear()
        return redirect("/login")

    if customer[3] != 1:
        session.clear()
        return "Your account is inactive. Please contact admin."

    return render_template(
        "dashboard.html",
        customer=(
            customer[0],
            customer[1],
            customer[2],
            "Active" if customer[3] == 1 else "Inactive"
        )
    )


# ==========================================
# DEPOSIT
# ==========================================

@app.route("/deposit", methods=["GET", "POST"])
def deposit():

    if not customer_logged_in():
        return redirect("/login")

    if request.method == "POST":

        amount = get_amount(request.form.get("amount", ""))

        if amount is None:
            return "Enter a valid positive whole-number amount."

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            conn.start_transaction()

            cursor.execute(
                """
                SELECT account_no, balance, status
                FROM customers
                WHERE username = %s
                FOR UPDATE
                """,
                (session["username"],)
            )

            customer = cursor.fetchone()

            if not customer:
                conn.rollback()
                return "Customer not found"

            if customer[2] != 1:
                conn.rollback()
                return "Your account is inactive."

            account_no = customer[0]

            cursor.execute(
                """
                UPDATE customers
                SET balance = balance + %s
                WHERE account_no = %s
                """,
                (amount, account_no)
            )

            cursor.execute(
                """
                INSERT INTO transactions
                (account_no, transaction_type, amount, remarks)
                VALUES (%s, %s, %s, %s)
                """,
                (account_no, "DEPOSIT", amount, "Cash Deposit")
            )

            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            cursor.close()
            conn.close()

        return redirect("/dashboard")

    return render_template("deposit.html")


# ==========================================
# WITHDRAW
# ==========================================

@app.route("/withdraw", methods=["GET", "POST"])
def withdraw():

    if not customer_logged_in():
        return redirect("/login")

    if request.method == "POST":

        amount = get_amount(request.form.get("amount", ""))

        if amount is None:
            return "Enter a valid positive whole-number amount."

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            conn.start_transaction()

            cursor.execute(
                """
                SELECT account_no, balance, status
                FROM customers
                WHERE username = %s
                FOR UPDATE
                """,
                (session["username"],)
            )

            customer = cursor.fetchone()

            if not customer:
                conn.rollback()
                return "Customer not found"

            if customer[2] != 1:
                conn.rollback()
                return "Your account is inactive."

            account_no = customer[0]
            balance = customer[1]

            if amount > balance:
                conn.rollback()
                return "Insufficient balance"

            cursor.execute(
                """
                UPDATE customers
                SET balance = balance - %s
                WHERE account_no = %s
                """,
                (amount, account_no)
            )

            cursor.execute(
                """
                INSERT INTO transactions
                (account_no, transaction_type, amount, remarks)
                VALUES (%s, %s, %s, %s)
                """,
                (account_no, "WITHDRAW", amount, "Cash Withdrawal")
            )

            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            cursor.close()
            conn.close()

        return redirect("/dashboard")

    return render_template("withdraw.html")


# ==========================================
# FUND TRANSFER
# ==========================================

@app.route("/transfer", methods=["GET", "POST"])
def transfer():

    if not customer_logged_in():
        return redirect("/login")

    if request.method == "POST":

        receiver_account = request.form.get("account_no", "").strip()
        amount = get_amount(request.form.get("amount", ""))

        if not receiver_account.isdigit():
            return "Enter a valid receiver account number."

        if amount is None:
            return "Enter a valid positive whole-number amount."

        receiver_account = int(receiver_account)

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            conn.start_transaction()

            cursor.execute(
                """
                SELECT account_no, balance, status
                FROM customers
                WHERE username = %s
                FOR UPDATE
                """,
                (session["username"],)
            )

            sender = cursor.fetchone()

            if not sender:
                conn.rollback()
                return "Sender account not found"

            if sender[2] != 1:
                conn.rollback()
                return "Your account is inactive."

            sender_account = sender[0]
            sender_balance = sender[1]

            if sender_account == receiver_account:
                conn.rollback()
                return "You cannot transfer money to your own account."

            if amount > sender_balance:
                conn.rollback()
                return "Insufficient balance"

            # Lock receiver account
            cursor.execute(
                """
                SELECT account_no, status
                FROM customers
                WHERE account_no = %s
                FOR UPDATE
                """,
                (receiver_account,)
            )

            receiver = cursor.fetchone()

            if not receiver:
                conn.rollback()
                return "Receiver account not found"

            if receiver[1] != 1:
                conn.rollback()
                return "Receiver account is inactive."

            # Deduct sender balance
            cursor.execute(
                """
                UPDATE customers
                SET balance = balance - %s
                WHERE account_no = %s
                """,
                (amount, sender_account)
            )

            # Add receiver balance
            cursor.execute(
                """
                UPDATE customers
                SET balance = balance + %s
                WHERE account_no = %s
                """,
                (amount, receiver_account)
            )

            # Sender transaction
            cursor.execute(
                """
                INSERT INTO transactions
                (account_no, transaction_type, amount,
                 related_account, remarks)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    sender_account,
                    "TRANSFER_OUT",
                    amount,
                    receiver_account,
                    "Money transferred"
                )
            )

            # Receiver transaction
            cursor.execute(
                """
                INSERT INTO transactions
                (account_no, transaction_type, amount,
                 related_account, remarks)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    receiver_account,
                    "TRANSFER_IN",
                    amount,
                    sender_account,
                    "Money received"
                )
            )

            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            cursor.close()
            conn.close()

        return redirect("/dashboard")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
    """
    SELECT name, account_no, balance
    FROM customers
    WHERE username = %s AND status = 1
    """,
    (session["username"],)
)

    sender_info = cursor.fetchone()

    cursor.close()
    conn.close()

    if not sender_info:
      return "Sender account not found or inactive."

    return render_template(
    "transfer.html",
    sender=sender_info
)


# ==========================================
# TRANSACTION HISTORY
# ==========================================

@app.route("/history")
def history():

    if not customer_logged_in():
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT account_no
        FROM customers
        WHERE username = %s AND status = 1
        """,
        (session["username"],)
    )

    customer = cursor.fetchone()

    if not customer:
        cursor.close()
        conn.close()
        return "Account inactive or customer not found."

    cursor.execute(
        """
        SELECT transaction_id, transaction_type, amount,
               related_account, remarks, created_at
        FROM transactions
        WHERE account_no = %s
        ORDER BY created_at DESC
        """,
        (customer[0],)
    )

    transactions = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "history.html",
        transactions=transactions
    )


# ==========================================
# DOWNLOAD CUSTOMER TRANSACTION PDF
# ==========================================

@app.route("/download-statement")
def download_statement():

    if "username" not in session:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT name, account_no, balance, status
        FROM customers
        WHERE username = %s
        """,
        (session["username"],)
    )

    customer = cursor.fetchone()

    if not customer:
        cursor.close()
        conn.close()
        return "Customer not found"

    if customer[3] != 1:
        cursor.close()
        conn.close()
        session.clear()
        return "Your account is inactive."

    cursor.execute(
        """
        SELECT transaction_id, transaction_type,
               amount, related_account, remarks, created_at
        FROM transactions
        WHERE account_no = %s
        ORDER BY created_at DESC, transaction_id DESC
        """,
        (customer[1],)
    )

    transactions = cursor.fetchall()

    cursor.close()
    conn.close()

    # Create PDF in memory
    buffer = BytesIO()

    pdf = canvas.Canvas(buffer, pagesize=A4)

    width, height = A4
    y = height - 50

    pdf.setTitle("Bank Transaction Statement")

    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(50, y, "BANK MANAGEMENT SYSTEM")

    y -= 40

    pdf.setFont("Helvetica-Bold", 15)
    pdf.drawString(50, y, "Customer Transaction Statement")

    y -= 35

    pdf.setFont("Helvetica", 11)
    pdf.drawString(50, y, f"Customer Name: {customer[0]}")

    y -= 20
    pdf.drawString(50, y, f"Account Number: {customer[1]}")

    y -= 20
    pdf.drawString(50, y, f"Current Balance: Rs. {customer[2]}")

    y -= 20
    pdf.drawString(50, y, "Account Status: Active")

    y -= 35

    pdf.line(50, y, width - 50, y)

    y -= 25

    pdf.setFont("Helvetica-Bold", 9)

    headers = [
        "ID", "Type", "Amount",
        "Related Account", "Date"
    ]

    positions = [50, 90, 190, 275, 420]

    for i, header in enumerate(headers):
        pdf.drawString(positions[i], y, header)

    y -= 15
    pdf.line(50, y, width - 50, y)

    pdf.setFont("Helvetica", 8)

    for transaction in transactions:

        if y < 70:
            pdf.showPage()
            y = height - 50
            pdf.setFont("Helvetica", 8)

        transaction_id = str(transaction[0])
        transaction_type = str(transaction[1])
        amount = str(transaction[2])
        related_account = str(transaction[3] or "-")

        date = (
            transaction[5].strftime("%d-%m-%Y %H:%M")
            if transaction[5] else "-"
        )

        values = [
            transaction_id,
            transaction_type,
            amount,
            related_account,
            date
        ]

        for i, value in enumerate(values):
            pdf.drawString(positions[i], y, value[:22])

        y -= 20

    if not transactions:
        pdf.drawString(50, y, "No transactions found.")

    pdf.save()

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="bank_statement.pdf",
        mimetype="application/pdf"
    )

@app.route('/download-account-summary')
def download_account_summary():

    if 'username' not in session:
        return redirect('/login')

    username = session['username']

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT name, username, account_no, age, city, balance, status
        FROM customers
        WHERE username = %s
    """, (username,))

    customer = cursor.fetchone()

    cursor.close()
    conn.close()

    if not customer:
        return "Customer not found"

    pdf_buffer = BytesIO()
    pdf = canvas.Canvas(pdf_buffer, pagesize=A4)

    pdf.setTitle("Account Summary")

    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(180, 800, "BANK ACCOUNT SUMMARY")

    pdf.setFont("Helvetica", 12)

    details = [
        ("Customer Name", customer[0]),
        ("Username", customer[1]),
        ("Account Number", customer[2]),
        ("Age", customer[3]),
        ("City", customer[4]),
        ("Account Balance", "Rs. " + str(customer[5])),
        ("Account Status", "Active" if customer[6] == 1 else "Inactive")
    ]

    y = 740

    for label, value in details:
        pdf.drawString(100, y, str(label) + " :")
        pdf.drawString(280, y, str(value))
        y -= 40

    pdf.setFont("Helvetica-Oblique", 10)
    pdf.drawString(100, 100, "Generated by Bank Management System")

    pdf.save()

    pdf_buffer.seek(0)

    return send_file(
        pdf_buffer,
        as_attachment=True,
        download_name="account_summary.pdf",
        mimetype="application/pdf"
    )
# ==========================================
# MY PROFILE
# ==========================================

@app.route("/profile")
def profile():

    if not customer_logged_in():
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT name, username, age, city,
               account_no, status
        FROM customers
        WHERE username = %s
        """,
        (session["username"],)
    )

    customer = cursor.fetchone()

    cursor.close()
    conn.close()

    if not customer:
        return "Customer not found"

    customer = (
        customer[0],
        customer[1],
        customer[2],
        customer[3],
        customer[4],
        "Active" if customer[5] == 1 else "Inactive"
    )

    return render_template("profile.html", customer=customer)

# ==========================================
# UPDATE PROFILE
# ==========================================

@app.route("/update-profile", methods=["GET", "POST"])
def update_profile():

    if not customer_logged_in():
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        age = request.form.get("age", "").strip()
        city = request.form.get("city", "").strip()

        if not name or not age.isdigit() or not city:
            cursor.close()
            conn.close()
            return "Please enter valid profile details."

        cursor.execute(
            """
            UPDATE customers
            SET name = %s, age = %s, city = %s
            WHERE username = %s AND status = 1
            """,
            (name, int(age), city, session["username"])
        )

        conn.commit()

        cursor.close()
        conn.close()

        return redirect("/profile")

    cursor.execute(
        """
        SELECT name, age, city
        FROM customers
        WHERE username = %s AND status = 1
        """,
        (session["username"],)
    )

    customer = cursor.fetchone()

    cursor.close()
    conn.close()

    if not customer:
        return "Customer not found or account inactive."

    return render_template(
        "update_profile.html",
        customer=customer
    )
# ==========================================
# CHANGE PASSWORD
# ==========================================

@app.route("/change-password", methods=["GET", "POST"])
def change_password():

    if not customer_logged_in():
        return redirect("/login")

    if request.method == "POST":

        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not new_password:
            return "New password cannot be empty."

        if new_password != confirm_password:
            return "New password and confirm password do not match."

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT password
            FROM customers
            WHERE username = %s AND status = 1
            """,
            (session["username"],)
        )

        customer = cursor.fetchone()

        if not customer:
            cursor.close()
            conn.close()
            return "Customer not found or account inactive."

        if hash_password(current_password) != customer[0]:
            cursor.close()
            conn.close()
            return "Current password is incorrect."

        cursor.execute(
            """
            UPDATE customers
            SET password = %s
            WHERE username = %s
            """,
            (hash_password(new_password), session["username"])
        )

        conn.commit()

        cursor.close()
        conn.close()

        return redirect("/profile")

    return render_template("change_password.html")


# ==========================================
# ADMIN LOGIN
# ==========================================

@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT username, password
            FROM admins
            WHERE username = %s
            """,
            (username,)
        )

        admin = cursor.fetchone()

        cursor.close()
        conn.close()

        if not admin:
            return "Invalid admin username or password"

        if hash_password(password) != admin[1]:
            return "Invalid admin username or password"

        session.clear()
        session["admin"] = admin[0]

        return redirect("/admin-dashboard")

    return render_template("admin_login.html")


# ==========================================
# ADMIN DASHBOARD
# ==========================================

@app.route("/admin-dashboard")
def admin_dashboard():

    if not admin_logged_in():
        return redirect("/admin-login")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM customers")
    total_customers = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(*) FROM customers WHERE status = 1"
    )
    active_customers = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(*) FROM customers WHERE status = 0"
    )
    inactive_customers = cursor.fetchone()[0]

    cursor.close()
    conn.close()

    return render_template(
        "admin_dashboard.html",
        total_customers=total_customers,
        active_customers=active_customers,
        inactive_customers=inactive_customers
    )


# ==========================================
# ADMIN CUSTOMER LIST
# ==========================================

@app.route("/admin-customers")
def admin_customers():

    if not admin_logged_in():
        return redirect("/admin-login")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT account_no, name, username, age,
               city, balance, status
        FROM customers
        ORDER BY account_no
        """
    )

    rows = cursor.fetchall()

    cursor.close()
    conn.close()

    # Convert integer status to readable text for HTML template.
    customers = []

    for customer in rows:

        status_text = "Active" if customer[6] == 1 else "Inactive"

        customers.append(
            (
                customer[0],
                customer[1],
                customer[2],
                customer[3],
                customer[4],
                customer[5],
                status_text
            )
        )

    return render_template(
        "admin_customers.html",
        customers=customers
    )

@app.route("/admin-search", methods=["GET", "POST"])
def admin_search():

    if "admin" not in session:
        return redirect("/admin-login")

    customers = []

    if request.method == "POST":

        search = request.form.get("search", "").strip()

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT account_no, name, username, age,
                   city, balance, status
            FROM customers
            WHERE CAST(account_no AS CHAR) = %s
               OR name LIKE %s
            """,
            (search, "%" + search + "%")
        )

        rows = cursor.fetchall()

        cursor.close()
        conn.close()

        for customer in rows:
            status_text = "Active" if customer[6] == 1 else "Inactive"

            customers.append(
                (
                    customer[0],
                    customer[1],
                    customer[2],
                    customer[3],
                    customer[4],
                    customer[5],
                    status_text
                )
            )

    return render_template(
        "admin_search.html",
        customers=customers
    )
 

@app.route("/admin-customer-history/<int:account_no>")
def admin_customer_history(account_no):

    if "admin" not in session:
        return redirect("/admin-login")

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT account_no, name, username, balance, status
        FROM customers
        WHERE account_no = %s
        """,
        (account_no,)
    )

    customer = cursor.fetchone()

    if not customer:
        cursor.close()
        conn.close()
        return "Customer not found"

    status_text = "Active" if customer[4] == 1 else "Inactive"

    cursor.execute(
        """
        SELECT transaction_id, transaction_type, amount,
               related_account, remarks, created_at
        FROM transactions
        WHERE account_no = %s
        ORDER BY created_at DESC, transaction_id DESC
        """,
        (account_no,)
    )

    transactions = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "admin_customer_history.html",
        customer=customer,
        status_text=status_text,
        transactions=transactions
    )

# ==========================================
# ADMIN ACTIVATE / DEACTIVATE CUSTOMER
# ==========================================

@app.route(
    "/admin-toggle-status/<int:account_no>",
    methods=["POST"]
)
def admin_toggle_status(account_no):

    if not admin_logged_in():
        return redirect("/admin-login")

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        conn.start_transaction()

        cursor.execute(
            """
            SELECT status
            FROM customers
            WHERE account_no = %s
            FOR UPDATE
            """,
            (account_no,)
        )

        customer = cursor.fetchone()

        if customer:

            # 1 = Active, 0 = Inactive
            new_status = 0 if customer[0] == 1 else 1

            cursor.execute(
                """
                UPDATE customers
                SET status = %s
                WHERE account_no = %s
                """,
                (new_status, account_no)
            )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()

    return redirect("/admin-customers")


# ==========================================
# LOGOUT
# ==========================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")


# ==========================================
# RUN APPLICATION
# ==========================================


if __name__ == "__main__":

    try:
        conn = get_db_connection()
        print("Online MySQL Connected Successfully!")
        conn.close()

    except Exception as e:
        print("Database Connection Failed:", e)

    app.run(debug=False)