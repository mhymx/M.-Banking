# Class Fund Manager

Class Fund Manager is a desktop banking and accounting system for school sections, class organizations, and small group funds. It records contributions and expenses, protects the balance from overspending, and presents the information in a clean dashboard.

This project is built with Python and Tkinter, so it does not need a database server or an internet connection to run.

## Features

- Section-based account registration and login
- SHA-256 password hashing for stored account passwords
- Current balance, total payments, total expenses, and transaction count
- Payment recording with student/contact, amount, category, and payment method
- Expense recording with purpose, amount, category, and payment method
- Clear insufficient-funds feedback showing the available balance and shortfall
- Spending budget with progress indicator and over-budget warning
- Contact manager for reusable student names
- Searchable and filterable accounting ledger
- Transaction details view
- Safe transaction voiding with balance recalculation
- CSV ledger export for reports and presentations
- Light mode, dark mode, and fullscreen mode
- Automatic timestamps for every transaction
- Automatic compatibility support for older class_fund_data.json files

## Screens and workflow

1. Create an account using a section name and password.
2. Log in to open the dashboard.
3. Set a budget if the class has a spending limit.
4. Add student contributions under **Add Payment**.
5. Add purchases and other spending under **Add Expense**.
6. Review the balance and accounting ledger.
7. Use search, filters, transaction details, or CSV export when preparing a report.

An expense greater than the current balance is rejected before it is saved. The app explains how much money is available and how much more would be needed.

## Run from source

### Requirements

- Windows 10 or Windows 11
- Python 3.10 or newer
- Tkinter, included with the standard Windows Python installer

From the project folder:

~~~powershell
python .\SYSTEM-POST.py
~~~

You can also open SYSTEM-POST.py in Visual Studio Code and select **Run Python File**.

## Build the Windows executable

The recommended final presentation format is the standalone Windows executable. It opens like a normal desktop application and does not require the teacher to open the Python source.

Install the build dependency:

~~~powershell
python -m pip install -r requirements-build.txt
~~~

Build the executable:

~~~powershell
.\build_exe.ps1
~~~

The result will be created at:

~~~text
dist\ClassFundManager.exe
~~~

If PowerShell blocks the build script, run this only for the current terminal session:

~~~powershell
Set-ExecutionPolicy -Scope Process Bypass
.\build_exe.ps1
~~~

The executable is built in windowed mode, so no console window appears behind the app.

## Data storage

The app saves its local data in a file named:

~~~text
class_fund_data.json
~~~

When running from source, it is saved beside SYSTEM-POST.py. When running the packaged executable, it is saved beside ClassFundManager.exe.

The JSON file contains usernames, hashed passwords, contacts, budgets, balances, and transaction records. Passwords are not stored as readable text, but this is still a local school project rather than production banking software. Do not upload a real class fund file or real personal information to a public repository.

The JSON file is ignored by Git through .gitignore, which helps prevent accidentally publishing account data.

## Project structure

~~~text
.
├── SYSTEM-POST.py          # Main application
├── build_exe.ps1           # Repeatable Windows build script
├── requirements-build.txt  # PyInstaller build dependency
├── dist/
│   └── ClassFundManager.exe # Compiled Windows application
├── README.md               # Project documentation
└── .gitignore              # Excludes private/generated files
~~~

## Recommended GitHub upload

Upload the source files and documentation to the repository. For the compiled application, use a GitHub Release and attach:

~~~text
dist\ClassFundManager.exe
~~~

The repository also includes the compiled file at dist/ClassFundManager.exe so your teacher can download and run the final output directly. A GitHub Release can be created later if you want a versioned download page.

## Presentation highlights

This system demonstrates:

- Authentication and account management
- CRUD-style transaction operations
- Input validation and error handling
- Balance calculations and budget monitoring
- Local JSON persistence
- Search, filtering, reporting, and CSV export
- A user-focused desktop interface

## License

This project is intended for educational and school-project use.
