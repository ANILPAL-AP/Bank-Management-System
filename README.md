# BANK MANAGEMENT SYSTEM
## Complete Project Analysis & Deployment Report
## Develop basic misunderstanding purpose make

**Project Name:** Bank Management System  
**Developer:** Anil Kumar Pal  
**Project Type:** Web-Based Banking Application  
**Backend:** Python (Flask)  
**Frontend:** HTML, CSS  
**Database:** MySQL  
**Deployment Platform:** Render  
**Database Hosting:** Filess.io  
**Status:** Successfully Deployed

---

## 1. Project Overview

Bank Management System is a web-based application developed using Python Flask and MySQL. It provides basic banking operations through a web interface.

The main purpose of this project is to manage customer accounts and banking transactions digitally.

Customers can register, log in, check their dashboard, deposit money, withdraw money, transfer funds and view transaction records.

An administrator can manage customer information and monitor banking activities.

## 2. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| HTML | Webpage structure |
| CSS | Frontend styling |
| MySQL | Database management |
| mysql-connector-python | Python-MySQL connectivity |
| ReportLab | PDF statement generation |
| python-dotenv | Environment variable management |
| Gunicorn | Production application server |
| Git & GitHub | Version control |
| Render | Application deployment |
| Filess.io | Cloud MySQL hosting |

## 3. Project Architecture

The project follows a three-layer architecture.

1. **Frontend:** HTML and CSS pages through which customers and administrators interact.
2. **Backend:** Flask handles routes, authentication, validation and banking operations.
3. **Database:** MySQL stores customer information and transaction records.

Application flow:

User → HTML/CSS → Flask Backend → MySQL Database → Response to User

## 4. Main Features

### A. Customer Module

- Customer registration
- Customer login and logout
- Customer dashboard
- Account information
- Deposit money
- Withdraw money
- Transfer money
- Transaction history
- PDF bank statement
- Profile update
- Change password

### B. Admin Module

- Admin login
- Admin dashboard
- View all customers
- Search customers
- View customer transaction history
- Enable or disable customer accounts
- Admin logout

## 5. Backend Analysis

The main application file is `app.py`.

Important backend components:

- Flask application initialization
- Environment variable configuration
- MySQL database connection function
- Customer authentication
- Session management
- Deposit and withdrawal processing
- Fund transfer processing
- Transaction history retrieval
- PDF statement generation
- Admin management routes

The application uses MySQL Connector to communicate with the database.

ReportLab is used to generate PDF statements.

## 6. Database Connectivity

The application uses Filess.io as its hosted MySQL database.

Database configuration:

| Variable | Configuration |
|---|---|
| DB_HOST | sbtxuk.h.filess.io |
| DB_USER | my_app_f63fc09227 |
| DB_NAME | my_app_f63fc09227 |
| DB_PORT | 3308 |
| DB_PASSWORD | Stored securely in environment variables |
| SECRET_KEY | Stored securely in Render environment variables |

Sensitive credentials are not included in this report.

## 7. Deployment Analysis

The project is deployed on Render using Gunicorn.

**Live Project URL:**

https://bank-management-system-2-vf11.onrender.com

**GitHub Repository:**

https://github.com/ANILPAL-AP/Bank-Management-System

**Start Command:**

`gunicorn app:app`

Deployment configuration:
- Python 3.14 runtime
- Gunicorn production server
- Environment variables configured in Render
- External MySQL database hosted on Filess.io
- Source code maintained on GitHub

## 8. Problems Encountered and Solutions

During development and deployment, several issues were encountered.

| Problem | Solution |
|---|---|
| `ModuleNotFoundError: dotenv` | Installed python-dotenv |
| Database host was None | Corrected Render environment variables |
| MySQL error 1045 Access Denied | Updated database password and connection configuration |
| Incorrect database port | Configured Filess.io port 3308 |
| Login returned HTTP 500 | Investigated Render application logs |
| Flask session error at `session.clear()` | Added SECRET_KEY to Render environment variables |
| Git push rejected | Used `git pull --rebase origin main`, then pushed successfully |

### Important Login Error

The application initially failed at:

`session.clear()`

The traceback indicated a Flask session configuration problem. The missing SECRET_KEY was configured in Render, and login subsequently worked.

## 9. Testing and Verification

The following operations have been tested successfully on the live deployment.

| Test Case | Result |
|---|---|
| Website deployment | Successful |
| Homepage loading | Successful |
| Customer registration | Successful |
| Customer login | Successful |
| Customer dashboard access | Successful |
| Deposit operation | Successful |
| Withdrawal operation | Successful |

### Deposit Test

Test amount: ₹500

The deposit operation was completed successfully.

### Withdrawal Test

Test amount: ₹100

The withdrawal operation was completed successfully.

Expected balance after these two operations, assuming an initial balance of ₹0:

₹500 − ₹100 = ₹400

**Note:** The actual displayed balance should be checked in the application.

## 10. Features Requiring Final Verification

The following implemented features have not yet been individually confirmed in the latest testing.

- Fund transfer
- Transaction history
- PDF bank statement download
- Profile update
- Password change
- Admin login
- Admin dashboard
- Customer search
- Customer status management

These should be tested before declaring the entire project fully verified.

## 11. Security Considerations

The following security practices should be maintained:

1. Store database credentials in environment variables.
2. Never upload `.env` or passwords to GitHub.
3. Use a strong Flask SECRET_KEY.
4. Store passwords as secure hashes.
5. Validate transaction amounts.
6. Prevent withdrawals exceeding available balances.
7. Validate sender and receiver accounts during transfers.
8. Protect admin routes from unauthorized access.
9. Use database transactions for critical banking operations.
10. Ensure customer sessions are properly managed.

## 12. Current Project Status

**Deployment:** Successful

**Website:** Live on Render

**Database:** Hosted on Filess.io

**Customer Registration:** Tested successfully

**Customer Login:** Tested successfully

**Deposit:** Tested successfully

**Withdrawal:** Tested successfully

**Remaining Work:** Complete testing of transfer, statements, profile and administrator features.

## 13. Conclusion

The Bank Management System has been successfully developed and deployed as a web-based application using Python Flask, HTML, CSS and MySQL.

During the development process, database connectivity, environment configuration, Flask session management and Git deployment issues were resolved.

The live application successfully supports customer registration, login, deposit and withdrawal operations.

The project demonstrates practical knowledge of Python web development, database integration, backend routing, session handling, version control and cloud deployment.

The remaining implemented features require final verification to complete the project testing.

---

**Project Status: Successfully Deployed – Final Feature Testing Pending**
