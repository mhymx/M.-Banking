import csv
import hashlib
import json
import os
import sys
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk


# ============================================================
# CLASS FUND MANAGER
# ============================================================

APP_NAME = "Class Fund Manager"

if getattr(sys, "frozen", False):
    SCRIPT_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

DATA_FILE = os.path.join(SCRIPT_DIR, "class_fund_data.json")
LEGACY_DATA_FILE = os.path.join(os.getcwd(), "class_fund_data.json")

accounts = {}
current_user = None
fullscreen = False
theme_mode = "light"


# ============================================================
# THEME
# ============================================================

LIGHT_THEME = {
    "bg": "#F4F6F8",
    "card": "#FFFFFF",
    "input": "#FFFFFF",
    "soft": "#EAF1F8",
    "primary": "#1F4E79",
    "primary_dark": "#173A5C",
    "secondary": "#2E75B6",
    "success": "#2E7D32",
    "success_dark": "#1B5E20",
    "danger": "#C62828",
    "danger_dark": "#8E0000",
    "warning": "#A15C00",
    "text": "#263238",
    "muted": "#607D8B",
    "border": "#D9E0E6",
    "selected": "#DCEAF7",
    "header": "#1F4E79",
    "header_active": "#173A5C",
    "header_text": "#FFFFFF",
    "header_muted": "#D6E4F0",
    "button_text": "#FFFFFF",
}

DARK_THEME = {
    "bg": "#101820",
    "card": "#182630",
    "input": "#223542",
    "soft": "#223542",
    "primary": "#6CB6EF",
    "primary_dark": "#2C75A8",
    "secondary": "#72B7F0",
    "success": "#66BB6A",
    "success_dark": "#388E3C",
    "danger": "#EF6C6C",
    "danger_dark": "#B83A3A",
    "warning": "#FFCA67",
    "text": "#E8EEF2",
    "muted": "#A8BAC6",
    "border": "#2F4653",
    "selected": "#2A536C",
    "header": "#0D2738",
    "header_active": "#173A4D",
    "header_text": "#F5FAFD",
    "header_muted": "#B9D4E6",
    "button_text": "#10212C",
}

theme = LIGHT_THEME.copy()


def toggle_theme():
    """Switch between light and dark mode and redraw the current screen."""

    global theme_mode, theme

    theme_mode = "dark" if theme_mode == "light" else "light"
    theme = DARK_THEME.copy() if theme_mode == "dark" else LIGHT_THEME.copy()

    if current_user:
        show_manager()
    else:
        show_login()


def theme_button_text():
    if theme_mode == "dark":
        return "LIGHT MODE"
    return "DARK MODE"


# ============================================================
# DATA HELPERS
# ============================================================

def parse_amount(value):
    """Return a number from a money field, or None when it is invalid."""

    if value is None:
        return None

    text = str(value).strip().replace("₱", "").replace(",", "")

    if text == "":
        return None

    try:
        return round(float(text), 2)
    except (TypeError, ValueError):
        return None


def currency(value):
    amount = parse_amount(value)
    if amount is None:
        amount = 0
    return f"₱{amount:,.2f}"


def transaction_amount(transaction):
    return parse_amount(transaction.get("Amount", 0)) or 0


def account_totals(user_data):
    payments = 0
    expenses = 0

    for transaction in user_data.get("transactions", []):
        amount = transaction_amount(transaction)

        if transaction.get("Type") == "Payment":
            payments += amount
        elif transaction.get("Type") == "Expense":
            expenses += amount

    return round(payments, 2), round(expenses, 2)


def make_transaction(transaction_type, name, amount, category, method):
    now = datetime.now()

    return {
        "ID": now.strftime("%Y%m%d%H%M%S%f"),
        "Type": transaction_type,
        "Name/Purpose": name,
        "Category": category,
        "Method": method,
        "Amount": currency(amount),
        "Date": now.strftime("%Y-%m-%d"),
        "Time": now.strftime("%I:%M:%S %p"),
        "Timestamp": now.isoformat(timespec="seconds"),
    }


def normalize_data(raw_data):
    """Keep older JSON files compatible with the newer features."""

    if not isinstance(raw_data, dict):
        return {}

    normalized = {}

    for username, raw_account in raw_data.items():
        if not isinstance(raw_account, dict):
            continue

        account = dict(raw_account)
        account["password"] = str(account.get("password", ""))
        account["balance"] = round(parse_amount(account.get("balance", 0)) or 0, 2)
        account["budget"] = round(parse_amount(account.get("budget", 0)) or 0, 2)

        contacts = []
        raw_contacts = account.get("contacts", [])

        if isinstance(raw_contacts, list):
            for contact in raw_contacts:
                if isinstance(contact, str) and contact.strip():
                    contacts.append({
                        "name": contact.strip(),
                        "details": "",
                    })
                elif isinstance(contact, dict):
                    name = str(contact.get("name", "")).strip()
                    if name:
                        contacts.append({
                            "name": name,
                            "details": str(contact.get("details", "")).strip(),
                        })

        account["contacts"] = contacts

        transactions = []
        raw_transactions = account.get("transactions", [])

        if isinstance(raw_transactions, list):
            for index, raw_transaction in enumerate(raw_transactions):
                if not isinstance(raw_transaction, dict):
                    continue

                transaction = dict(raw_transaction)
                transaction_type = str(transaction.get("Type", "Expense")).title()

                if transaction_type not in {"Payment", "Expense"}:
                    transaction_type = "Expense"

                transaction["Type"] = transaction_type
                transaction["Name/Purpose"] = str(
                    transaction.get("Name/Purpose", "Unspecified")
                ).strip() or "Unspecified"
                transaction["Category"] = str(
                    transaction.get(
                        "Category",
                        "Contribution" if transaction_type == "Payment" else "General",
                    )
                ).strip() or "General"
                transaction["Method"] = str(
                    transaction.get("Method", "Cash")
                ).strip() or "Cash"
                transaction["Amount"] = currency(transaction.get("Amount", 0))
                transaction["Date"] = str(
                    transaction.get("Date", datetime.now().strftime("%Y-%m-%d"))
                )
                transaction["Time"] = str(transaction.get("Time", "—"))
                transaction["Timestamp"] = str(
                    transaction.get(
                        "Timestamp",
                        f"{transaction['Date']} {transaction['Time']}",
                    )
                )
                transaction["ID"] = str(
                    transaction.get("ID", f"{username}-{index}")
                )

                transactions.append(transaction)

        account["transactions"] = transactions
        normalized[str(username)] = account

    return normalized


def load_data():
    paths = [DATA_FILE]

    if LEGACY_DATA_FILE != DATA_FILE:
        paths.append(LEGACY_DATA_FILE)

    for path in paths:
        if not os.path.exists(path):
            continue

        try:
            with open(path, "r", encoding="utf-8") as file:
                return normalize_data(json.load(file))
        except (OSError, json.JSONDecodeError):
            continue

    return {}


def save_data():
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as file:
            json.dump(accounts, file, indent=4, ensure_ascii=False)
        return True
    except OSError as error:
        messagebox.showerror(
            "Save Error",
            f"Your changes could not be saved.\n\n{error}",
        )
        return False


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


accounts = load_data()


# ============================================================
# MAIN WINDOW AND COMMON UI HELPERS
# ============================================================

window = tk.Tk()
window.title(APP_NAME)
window.geometry("1180x760")
window.minsize(900, 640)
window.configure(bg=theme["bg"])


def clear_window():
    window.unbind("<Return>")

    for widget in window.winfo_children():
        widget.destroy()


def toggle_fullscreen():
    global fullscreen

    fullscreen = not fullscreen
    window.attributes("-fullscreen", fullscreen)


def configure_ttk():
    style = ttk.Style()

    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(
        "Treeview",
        background=theme["card"],
        fieldbackground=theme["card"],
        foreground=theme["text"],
        rowheight=32,
        font=("Segoe UI", 10),
        borderwidth=0,
    )
    style.configure(
        "Treeview.Heading",
        background=theme["soft"],
        foreground=theme["text"],
        font=("Segoe UI", 9, "bold"),
        padding=8,
    )
    style.map(
        "Treeview",
        background=[("selected", theme["selected"])],
        foreground=[("selected", theme["text"])],
    )
    style.map(
        "Treeview.Heading",
        background=[("active", theme["selected"])],
    )
    style.configure(
        "Input.TCombobox",
        fieldbackground=theme["input"],
        background=theme["input"],
        foreground=theme["text"],
        bordercolor=theme["border"],
        lightcolor=theme["border"],
        darkcolor=theme["border"],
        padding=5,
    )
    style.map(
        "Input.TCombobox",
        fieldbackground=[
            ("readonly", theme["input"]),
            ("focus", theme["input"]),
        ],
        foreground=[("readonly", theme["text"])],
    )
    style.configure(
        "Budget.Horizontal.TProgressbar",
        troughcolor=theme["soft"],
        background=theme["success"],
        bordercolor=theme["border"],
        lightcolor=theme["success"],
        darkcolor=theme["success"],
    )


def make_entry(parent, width=24, show=None):
    return tk.Entry(
        parent,
        width=width,
        font=("Segoe UI", 10),
        show=show,
        bg=theme["input"],
        fg=theme["text"],
        insertbackground=theme["text"],
        selectbackground=theme["selected"],
        selectforeground=theme["text"],
        relief="solid",
        bd=1,
        highlightthickness=1,
        highlightbackground=theme["border"],
        highlightcolor=theme["primary"],
    )


def make_button(
    parent,
    text,
    command,
    color=None,
    width=14,
    fg=None,
    active_color=None,
    **kwargs,
):
    color = color or theme["primary"]
    fg = fg or theme["button_text"]
    active_color = active_color or theme["primary_dark"]

    return tk.Button(
        parent,
        text=text,
        command=command,
        bg=color,
        fg=fg,
        activebackground=active_color,
        activeforeground=fg,
        font=("Segoe UI", 9, "bold"),
        relief="flat",
        cursor="hand2",
        width=width,
        padx=8,
        pady=6,
        **kwargs,
    )


def show_feedback(label, message, kind="error"):
    colors = {
        "success": theme["success"],
        "warning": theme["warning"],
        "error": theme["danger"],
        "info": theme["primary"],
    }

    label.config(
        text=message,
        fg=colors.get(kind, theme["muted"]),
    )

    def clear_feedback():
        if label.winfo_exists() and label.cget("text") == message:
            label.config(text="")

    window.after(6000, clear_feedback)


def get_contact_names(user_data):
    return sorted(
        [contact["name"] for contact in user_data.get("contacts", [])],
        key=str.casefold,
    )


# ============================================================
# LOGIN SCREEN
# ============================================================

def show_login():
    clear_window()
    window.title(f"{APP_NAME} - Login")
    window.configure(bg=theme["bg"])

    configure_ttk()

    outer = tk.Frame(window, bg=theme["bg"])
    outer.pack(fill="both", expand=True)

    make_button(
        outer,
        theme_button_text(),
        toggle_theme,
        color=theme["soft"],
        fg=theme["primary"],
        active_color=theme["selected"],
        width=12,
    ).place(relx=1.0, rely=0.0, anchor="ne", x=-22, y=18)

    main = tk.Frame(outer, bg=theme["bg"])
    main.place(relx=0.5, rely=0.5, anchor="center")

    tk.Label(
        main,
        text="CLASS FUND",
        font=("Segoe UI", 28, "bold"),
        bg=theme["bg"],
        fg=theme["primary"],
    ).pack()
    tk.Label(
        main,
        text="MANAGER",
        font=("Segoe UI", 28, "bold"),
        bg=theme["bg"],
        fg=theme["text"],
    ).pack()
    tk.Label(
        main,
        text="A cleaner way to track class money",
        font=("Segoe UI", 10),
        bg=theme["bg"],
        fg=theme["muted"],
    ).pack(pady=(5, 22))

    card = tk.Frame(
        main,
        bg=theme["card"],
        highlightbackground=theme["border"],
        highlightthickness=1,
    )
    card.pack(ipadx=38, ipady=26)

    tk.Label(
        card,
        text="Welcome back",
        font=("Segoe UI", 17, "bold"),
        bg=theme["card"],
        fg=theme["text"],
    ).pack(pady=(0, 4))
    tk.Label(
        card,
        text="Log in to access your section's fund",
        font=("Segoe UI", 9),
        bg=theme["card"],
        fg=theme["muted"],
    ).pack(pady=(0, 20))

    tk.Label(
        card,
        text="Username / Section",
        font=("Segoe UI", 10, "bold"),
        bg=theme["card"],
        fg=theme["text"],
    ).pack(anchor="w")

    username_entry = make_entry(card, width=34)
    username_entry.pack(pady=(6, 15), ipady=6)

    tk.Label(
        card,
        text="Password",
        font=("Segoe UI", 10, "bold"),
        bg=theme["card"],
        fg=theme["text"],
    ).pack(anchor="w")

    password_entry = make_entry(card, width=34, show="●")
    password_entry.pack(pady=(6, 8), ipady=6)

    show_password_var = tk.BooleanVar(value=False)

    def toggle_password_visibility():
        password_entry.config(show="" if show_password_var.get() else "●")

    tk.Checkbutton(
        card,
        text="Show password",
        variable=show_password_var,
        command=toggle_password_visibility,
        font=("Segoe UI", 9),
        bg=theme["card"],
        fg=theme["muted"],
        activebackground=theme["card"],
        activeforeground=theme["text"],
        selectcolor=theme["soft"],
    ).pack(anchor="w", pady=(0, 16))

    def login():
        username = username_entry.get().strip()
        password = password_entry.get()

        if not username or not password:
            messagebox.showerror(
                "Login Error",
                "Please enter your username and password.",
            )
            return

        if username not in accounts:
            messagebox.showerror(
                "Login Error",
                "Account not found. Check the section name or create an account.",
            )
            return

        if accounts[username]["password"] != hash_password(password):
            messagebox.showerror(
                "Login Error",
                "Incorrect password.",
            )
            return

        global current_user
        current_user = username
        show_manager()

    make_button(
        card,
        "LOGIN",
        login,
        color=theme["primary"],
        active_color=theme["primary_dark"],
        width=30,
        height=2,
    ).pack(pady=4)

    tk.Button(
        card,
        text="CREATE NEW ACCOUNT",
        command=show_register,
        bg=theme["soft"],
        fg=theme["primary"],
        activebackground=theme["selected"],
        activeforeground=theme["primary"],
        font=("Segoe UI", 9, "bold"),
        relief="flat",
        cursor="hand2",
        width=30,
        height=2,
    ).pack(pady=4)

    tk.Label(
        main,
        text="Budgets  •  Contacts  •  Searchable accounting ledger",
        font=("Segoe UI", 9),
        bg=theme["bg"],
        fg=theme["muted"],
    ).pack(pady=14)

    username_entry.focus()
    window.bind("<Return>", lambda event: login())


# ============================================================
# REGISTER SCREEN
# ============================================================

def show_register():
    clear_window()
    window.title(f"{APP_NAME} - Register")
    window.configure(bg=theme["bg"])

    configure_ttk()

    outer = tk.Frame(window, bg=theme["bg"])
    outer.pack(fill="both", expand=True)

    make_button(
        outer,
        theme_button_text(),
        toggle_theme,
        color=theme["soft"],
        fg=theme["primary"],
        active_color=theme["selected"],
        width=12,
    ).place(relx=1.0, rely=0.0, anchor="ne", x=-22, y=18)

    main = tk.Frame(outer, bg=theme["bg"])
    main.place(relx=0.5, rely=0.5, anchor="center")

    tk.Label(
        main,
        text="CREATE ACCOUNT",
        font=("Segoe UI", 26, "bold"),
        bg=theme["bg"],
        fg=theme["primary"],
    ).pack()
    tk.Label(
        main,
        text="Set up a separate fund manager for your section",
        font=("Segoe UI", 10),
        bg=theme["bg"],
        fg=theme["muted"],
    ).pack(pady=(5, 20))

    card = tk.Frame(
        main,
        bg=theme["card"],
        highlightbackground=theme["border"],
        highlightthickness=1,
    )
    card.pack(ipadx=38, ipady=25)

    def add_form_label(text):
        tk.Label(
            card,
            text=text,
            font=("Segoe UI", 10, "bold"),
            bg=theme["card"],
            fg=theme["text"],
        ).pack(anchor="w")

    add_form_label("Username / Section Name")
    username_entry = make_entry(card, width=34)
    username_entry.pack(pady=(6, 14), ipady=6)

    add_form_label("Password")
    password_entry = make_entry(card, width=34, show="●")
    password_entry.pack(pady=(6, 14), ipady=6)

    add_form_label("Confirm Password")
    confirm_entry = make_entry(card, width=34, show="●")
    confirm_entry.pack(pady=(6, 18), ipady=6)

    def register():
        username = username_entry.get().strip()
        password = password_entry.get()
        confirm = confirm_entry.get()

        if not username or not password or not confirm:
            messagebox.showerror("Registration Error", "Please fill in all fields.")
            return

        if len(username) < 3:
            messagebox.showerror(
                "Registration Error",
                "The section name must contain at least 3 characters.",
            )
            return

        if len(password) < 4:
            messagebox.showerror(
                "Registration Error",
                "The password must contain at least 4 characters.",
            )
            return

        if password != confirm:
            messagebox.showerror(
                "Registration Error",
                "Passwords do not match.",
            )
            return

        if username in accounts:
            messagebox.showerror(
                "Registration Error",
                "That username already exists.",
            )
            return

        accounts[username] = {
            "password": hash_password(password),
            "balance": 0.0,
            "budget": 0.0,
            "contacts": [],
            "transactions": [],
        }

        if save_data():
            messagebox.showinfo(
                "Account Created",
                "Your account is ready. You can now log in.",
            )
            show_login()

    make_button(
        card,
        "CREATE ACCOUNT",
        register,
        color=theme["primary"],
        active_color=theme["primary_dark"],
        width=30,
        height=2,
    ).pack(pady=4)

    tk.Button(
        card,
        text="BACK TO LOGIN",
        command=show_login,
        bg=theme["soft"],
        fg=theme["primary"],
        activebackground=theme["selected"],
        activeforeground=theme["primary"],
        font=("Segoe UI", 9, "bold"),
        relief="flat",
        cursor="hand2",
        width=30,
        height=2,
    ).pack(pady=4)

    username_entry.focus()
    window.bind("<Return>", lambda event: register())


# ============================================================
# MANAGER / DASHBOARD
# ============================================================

def show_manager():
    clear_window()
    configure_ttk()

    user_data = accounts[current_user]
    window.title(f"{APP_NAME} - {current_user}")
    window.configure(bg=theme["bg"])

    # --------------------------------------------------------
    # HEADER
    # --------------------------------------------------------

    header = tk.Frame(window, bg=theme["header"])
    header.pack(fill="x")

    header_left = tk.Frame(header, bg=theme["header"])
    header_left.pack(side="left", padx=24, pady=13)

    tk.Label(
        header_left,
        text="CLASS FUND MANAGER",
        font=("Segoe UI", 18, "bold"),
        bg=theme["header"],
        fg=theme["header_text"],
    ).pack(anchor="w")
    tk.Label(
        header_left,
        text="Simple, transparent, presentation-ready fund tracking",
        font=("Segoe UI", 9),
        bg=theme["header"],
        fg=theme["header_muted"],
    ).pack(anchor="w")

    header_right = tk.Frame(header, bg=theme["header"])
    header_right.pack(side="right", padx=20, pady=12)

    tk.Label(
        header_right,
        text=f"SECTION: {current_user}",
        font=("Segoe UI", 10, "bold"),
        bg=theme["header"],
        fg=theme["header_text"],
    ).pack(anchor="e")
    tk.Label(
        header_right,
        text="● ACCOUNT ACTIVE",
        font=("Segoe UI", 8),
        bg=theme["header"],
        fg="#B7E4C7",
    ).pack(anchor="e", pady=(0, 7))

    header_buttons = tk.Frame(header_right, bg=theme["header"])
    header_buttons.pack(anchor="e")

    make_button(
        header_buttons,
        theme_button_text(),
        toggle_theme,
        color=theme["header"],
        fg=theme["header_text"],
        active_color=theme["header_active"],
        width=11,
    ).pack(side="left", padx=3)
    make_button(
        header_buttons,
        "F11 FULLSCREEN",
        toggle_fullscreen,
        color=theme["header"],
        fg=theme["header_text"],
        active_color=theme["header_active"],
        width=13,
    ).pack(side="left", padx=3)

    def logout():
        global current_user

        if messagebox.askyesno("Logout", "Are you sure you want to log out?"):
            current_user = None
            show_login()

    make_button(
        header_buttons,
        "LOGOUT",
        logout,
        color=theme["header"],
        fg=theme["header_text"],
        active_color=theme["header_active"],
        width=8,
    ).pack(side="left", padx=3)

    # --------------------------------------------------------
    # MAIN CONTENT
    # --------------------------------------------------------

    content = tk.Frame(window, bg=theme["bg"])
    content.pack(fill="both", expand=True, padx=24, pady=17)

    intro = tk.Frame(content, bg=theme["bg"])
    intro.pack(fill="x", pady=(0, 10))

    tk.Label(
        intro,
        text="Overview",
        font=("Segoe UI", 18, "bold"),
        bg=theme["bg"],
        fg=theme["text"],
    ).pack(side="left")

    last_updated_label = tk.Label(
        intro,
        text="",
        font=("Segoe UI", 9),
        bg=theme["bg"],
        fg=theme["muted"],
    )
    last_updated_label.pack(side="right", pady=5)

    # --------------------------------------------------------
    # SUMMARY CARDS
    # --------------------------------------------------------

    stats = tk.Frame(content, bg=theme["bg"])
    stats.pack(fill="x", pady=(0, 12))

    for column in range(4):
        stats.columnconfigure(column, weight=1)

    def create_stat_card(column, title, color):
        card = tk.Frame(
            stats,
            bg=theme["card"],
            highlightbackground=theme["border"],
            highlightthickness=1,
        )
        card.grid(
            row=0,
            column=column,
            sticky="nsew",
            padx=(0 if column == 0 else 5, 0 if column == 3 else 5),
        )

        value_label = tk.Label(
            card,
            text="₱0.00",
            font=("Segoe UI", 17, "bold"),
            bg=theme["card"],
            fg=color,
        )
        value_label.pack(pady=(13, 2))

        tk.Label(
            card,
            text=title,
            font=("Segoe UI", 8, "bold"),
            bg=theme["card"],
            fg=theme["muted"],
        ).pack(pady=(0, 13))

        return value_label

    balance_label = create_stat_card(0, "CURRENT BALANCE", theme["primary"])
    total_payment_label = create_stat_card(1, "TOTAL PAYMENTS", theme["success"])
    total_expense_label = create_stat_card(2, "TOTAL EXPENSES", theme["danger"])
    transaction_count_label = create_stat_card(3, "TRANSACTIONS", theme["primary"])

    # --------------------------------------------------------
    # BUDGET TRACKER
    # --------------------------------------------------------

    budget_card = tk.Frame(
        content,
        bg=theme["card"],
        highlightbackground=theme["border"],
        highlightthickness=1,
    )
    budget_card.pack(fill="x", pady=(0, 12))

    budget_top = tk.Frame(budget_card, bg=theme["card"])
    budget_top.pack(fill="x", padx=15, pady=(10, 2))

    budget_title = tk.Label(
        budget_top,
        text="BUDGET TRACKER",
        font=("Segoe UI", 9, "bold"),
        bg=theme["card"],
        fg=theme["text"],
    )
    budget_title.pack(side="left")

    budget_label = tk.Label(
        budget_top,
        text="No budget set",
        font=("Segoe UI", 9, "bold"),
        bg=theme["card"],
        fg=theme["primary"],
    )
    budget_label.pack(side="left", padx=12)

    budget_progress = ttk.Progressbar(
        budget_card,
        style="Budget.Horizontal.TProgressbar",
        orient="horizontal",
        mode="determinate",
        maximum=100,
    )
    budget_progress.pack(fill="x", padx=15, pady=(4, 3))

    budget_detail_label = tk.Label(
        budget_card,
        text="Set a spending limit to monitor your class fund.",
        font=("Segoe UI", 8),
        bg=theme["card"],
        fg=theme["muted"],
    )
    budget_detail_label.pack(side="left", padx=15, pady=(0, 10))

    # --------------------------------------------------------
    # INPUT FORMS
    # --------------------------------------------------------

    input_area = tk.Frame(content, bg=theme["bg"])
    input_area.pack(fill="x", pady=(0, 12))
    input_area.columnconfigure(0, weight=1)
    input_area.columnconfigure(1, weight=1)

    payment_frame = tk.LabelFrame(
        input_area,
        text="  ADD PAYMENT  ",
        font=("Segoe UI", 9, "bold"),
        bg=theme["card"],
        fg=theme["success"],
        bd=1,
        relief="solid",
        padx=13,
        pady=8,
    )
    payment_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

    expense_frame = tk.LabelFrame(
        input_area,
        text="  ADD EXPENSE  ",
        font=("Segoe UI", 9, "bold"),
        bg=theme["card"],
        fg=theme["danger"],
        bd=1,
        relief="solid",
        padx=13,
        pady=8,
    )
    expense_frame.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

    payment_frame.columnconfigure(1, weight=1)
    payment_frame.columnconfigure(2, weight=0)
    expense_frame.columnconfigure(1, weight=1)

    def form_label(parent, text, row):
        tk.Label(
            parent,
            text=text,
            font=("Segoe UI", 9),
            bg=theme["card"],
            fg=theme["text"],
        ).grid(row=row, column=0, sticky="w", padx=4, pady=4)

    form_label(payment_frame, "Student / Contact", 0)
    payment_name = ttk.Combobox(
        payment_frame,
        values=get_contact_names(user_data),
        style="Input.TCombobox",
        font=("Segoe UI", 10),
    )
    payment_name.grid(
        row=0,
        column=1,
        columnspan=1,
        sticky="ew",
        padx=4,
        pady=4,
        ipady=3,
    )

    form_label(payment_frame, "Amount", 1)
    payment_amount = make_entry(payment_frame, width=18)
    payment_amount.grid(
        row=1,
        column=1,
        columnspan=2,
        sticky="ew",
        padx=4,
        pady=4,
        ipady=4,
    )

    form_label(payment_frame, "Method", 2)
    payment_method = ttk.Combobox(
        payment_frame,
        values=("Cash", "GCash", "Bank Transfer", "Other"),
        state="readonly",
        style="Input.TCombobox",
        font=("Segoe UI", 10),
    )
    payment_method.set("Cash")
    payment_method.grid(
        row=2,
        column=1,
        columnspan=2,
        sticky="ew",
        padx=4,
        pady=4,
        ipady=3,
    )

    form_label(payment_frame, "Category", 3)
    payment_category = ttk.Combobox(
        payment_frame,
        values=("Contribution", "Donation", "Fundraising", "Other Income"),
        state="readonly",
        style="Input.TCombobox",
        font=("Segoe UI", 10),
    )
    payment_category.set("Contribution")
    payment_category.grid(
        row=3,
        column=1,
        columnspan=2,
        sticky="ew",
        padx=4,
        pady=4,
        ipady=3,
    )

    form_label(expense_frame, "Purpose", 0)
    expense_name = make_entry(expense_frame, width=24)
    expense_name.grid(
        row=0,
        column=1,
        sticky="ew",
        padx=4,
        pady=4,
        ipady=4,
    )

    form_label(expense_frame, "Amount", 1)
    expense_amount = make_entry(expense_frame, width=18)
    expense_amount.grid(
        row=1,
        column=1,
        sticky="ew",
        padx=4,
        pady=4,
        ipady=4,
    )

    form_label(expense_frame, "Category", 2)
    expense_category = ttk.Combobox(
        expense_frame,
        values=("Supplies", "Food", "Events", "Transportation", "Other"),
        state="readonly",
        style="Input.TCombobox",
        font=("Segoe UI", 10),
    )
    expense_category.set("Supplies")
    expense_category.grid(
        row=2,
        column=1,
        sticky="ew",
        padx=4,
        pady=4,
        ipady=3,
    )

    form_label(expense_frame, "Method", 3)
    expense_method = ttk.Combobox(
        expense_frame,
        values=("Cash", "GCash", "Bank Transfer", "Other"),
        state="readonly",
        style="Input.TCombobox",
        font=("Segoe UI", 10),
    )
    expense_method.set("Cash")
    expense_method.grid(
        row=3,
        column=1,
        sticky="ew",
        padx=4,
        pady=4,
        ipady=3,
    )

    payment_feedback = tk.Label(
        payment_frame,
        text="",
        font=("Segoe UI", 8),
        bg=theme["card"],
        fg=theme["muted"],
        anchor="w",
        justify="left",
    )
    payment_feedback.grid(
        row=5,
        column=0,
        columnspan=3,
        sticky="w",
        padx=4,
        pady=(2, 0),
    )

    expense_feedback = tk.Label(
        expense_frame,
        text="",
        font=("Segoe UI", 8),
        bg=theme["card"],
        fg=theme["muted"],
        anchor="w",
        justify="left",
    )
    expense_feedback.grid(
        row=5,
        column=0,
        columnspan=2,
        sticky="w",
        padx=4,
        pady=(2, 0),
    )

    # --------------------------------------------------------
    # ACCOUNTING LEDGER
    # --------------------------------------------------------

    table_frame = tk.Frame(
        content,
        bg=theme["card"],
        highlightbackground=theme["border"],
        highlightthickness=1,
    )
    table_frame.pack(fill="both", expand=True)

    toolbar_top = tk.Frame(table_frame, bg=theme["card"])
    toolbar_top.pack(fill="x", padx=14, pady=(10, 4))

    tk.Label(
        toolbar_top,
        text="ACCOUNTING LEDGER",
        font=("Segoe UI", 11, "bold"),
        bg=theme["card"],
        fg=theme["text"],
    ).pack(side="left")

    ledger_status_label = tk.Label(
        toolbar_top,
        text="",
        font=("Segoe UI", 8),
        bg=theme["card"],
        fg=theme["muted"],
    )
    ledger_status_label.pack(side="left", padx=14)

    toolbar = tk.Frame(table_frame, bg=theme["card"])
    toolbar.pack(fill="x", padx=14, pady=(0, 7))

    tk.Label(
        toolbar,
        text="Search",
        font=("Segoe UI", 9),
        bg=theme["card"],
        fg=theme["muted"],
    ).pack(side="left", padx=(0, 5))

    search_var = tk.StringVar()
    search_entry = make_entry(toolbar, width=24)
    search_entry.config(textvariable=search_var)
    search_entry.pack(side="left", padx=(0, 12), ipady=3)

    tk.Label(
        toolbar,
        text="Show",
        font=("Segoe UI", 9),
        bg=theme["card"],
        fg=theme["muted"],
    ).pack(side="left", padx=(0, 5))

    filter_var = tk.StringVar(value="All")
    filter_box = ttk.Combobox(
        toolbar,
        textvariable=filter_var,
        values=("All", "Payments", "Expenses"),
        state="readonly",
        width=11,
        style="Input.TCombobox",
        font=("Segoe UI", 9),
    )
    filter_box.pack(side="left", padx=(0, 8))

    table_container = tk.Frame(table_frame, bg=theme["card"])
    table_container.pack(fill="both", expand=True, padx=10, pady=(0, 10))
    table_container.rowconfigure(0, weight=1)
    table_container.columnconfigure(0, weight=1)

    columns = (
        "Type",
        "Name / Purpose",
        "Category",
        "Method",
        "Amount",
        "Date",
        "Time Added",
    )

    tree = ttk.Treeview(
        table_container,
        columns=columns,
        show="headings",
        selectmode="browse",
    )

    headings = {
        "Type": ("TYPE", 95, "center"),
        "Name / Purpose": ("NAME / PURPOSE", 230, "w"),
        "Category": ("CATEGORY", 135, "w"),
        "Method": ("METHOD", 120, "center"),
        "Amount": ("AMOUNT", 125, "e"),
        "Date": ("DATE", 110, "center"),
        "Time Added": ("TIME ADDED", 125, "center"),
    }

    for column, (heading, width, anchor) in headings.items():
        tree.heading(column, text=heading, anchor=anchor)
        tree.column(column, width=width, anchor=anchor, stretch=True)

    tree.tag_configure("payment", foreground=theme["success"])
    tree.tag_configure("expense", foreground=theme["danger"])

    vertical_scrollbar = ttk.Scrollbar(
        table_container,
        orient="vertical",
        command=tree.yview,
    )
    horizontal_scrollbar = ttk.Scrollbar(
        table_container,
        orient="horizontal",
        command=tree.xview,
    )
    tree.configure(
        yscrollcommand=vertical_scrollbar.set,
        xscrollcommand=horizontal_scrollbar.set,
    )

    tree.grid(row=0, column=0, sticky="nsew")
    vertical_scrollbar.grid(row=0, column=1, sticky="ns")
    horizontal_scrollbar.grid(row=1, column=0, sticky="ew")

    empty_label = tk.Label(
        table_container,
        text="No transactions yet.\nAdd a payment or expense to start the ledger.",
        font=("Segoe UI", 10),
        bg=theme["card"],
        fg=theme["muted"],
        justify="center",
    )
    empty_label.place(relx=0.5, rely=0.5, anchor="center")

    # --------------------------------------------------------
    # DASHBOARD FUNCTIONS
    # --------------------------------------------------------

    def update_contact_values():
        payment_name.configure(values=get_contact_names(user_data))

    def update_budget():
        spent = account_totals(user_data)[1]
        budget = parse_amount(user_data.get("budget", 0)) or 0

        if budget <= 0:
            budget_label.config(text="No budget set", fg=theme["primary"])
            budget_progress.config(value=0)
            budget_detail_label.config(
                text=f"{currency(spent)} spent so far • Set a budget to monitor progress.",
                fg=theme["muted"],
            )
            configure_ttk()
            return

        percentage = (spent / budget) * 100
        budget_progress.config(value=min(percentage, 100))
        budget_label.config(
            text=f"{currency(spent)} of {currency(budget)}",
        )

        if percentage >= 100:
            progress_color = theme["danger"]
            status = f"Over budget by {currency(spent - budget)}"
        elif percentage >= 80:
            progress_color = theme["warning"]
            status = f"{percentage:.0f}% used • nearing the spending limit"
        else:
            progress_color = theme["success"]
            status = f"{percentage:.0f}% used • {currency(budget - spent)} remaining"

        budget_detail_label.config(text=status, fg=progress_color)
        style = ttk.Style()
        style.configure(
            "Budget.Horizontal.TProgressbar",
            troughcolor=theme["soft"],
            background=progress_color,
            bordercolor=theme["border"],
            lightcolor=progress_color,
            darkcolor=progress_color,
        )

    def update_information():
        total_payment, total_expense = account_totals(user_data)

        balance_label.config(text=currency(user_data.get("balance", 0)))
        total_payment_label.config(text=currency(total_payment))
        total_expense_label.config(text=currency(total_expense))
        transaction_count_label.config(
            text=str(len(user_data.get("transactions", [])))
        )
        last_updated_label.config(
            text=f"Updated {datetime.now().strftime('%b %d, %Y • %I:%M %p')}"
        )

        update_budget()

    def refresh_table(*_):
        query = search_var.get().strip().casefold()
        selected_filter = filter_var.get()

        for item in tree.get_children():
            tree.delete(item)

        visible_count = 0

        for index, transaction in enumerate(user_data.get("transactions", [])):
            transaction_type = transaction.get("Type", "Expense")
            if selected_filter == "Payments" and transaction_type != "Payment":
                continue
            if selected_filter == "Expenses" and transaction_type != "Expense":
                continue

            searchable_text = " ".join(
                [
                    str(transaction.get("Type", "")),
                    str(transaction.get("Name/Purpose", "")),
                    str(transaction.get("Category", "")),
                    str(transaction.get("Method", "")),
                    str(transaction.get("Date", "")),
                ]
            ).casefold()

            if query and query not in searchable_text:
                continue

            amount = transaction_amount(transaction)
            amount_text = (
                f"+ {currency(amount)}"
                if transaction_type == "Payment"
                else f"- {currency(amount)}"
            )
            tag = "payment" if transaction_type == "Payment" else "expense"

            tree.insert(
                "",
                "end",
                iid=f"tx_{index}",
                values=(
                    transaction_type,
                    transaction.get("Name/Purpose", ""),
                    transaction.get("Category", "General"),
                    transaction.get("Method", "Cash"),
                    amount_text,
                    transaction.get("Date", ""),
                    transaction.get("Time", "—"),
                ),
                tags=(tag,),
            )
            visible_count += 1

        if visible_count:
            empty_label.place_forget()
        else:
            empty_label.config(
                text=(
                    "No matching transactions."
                    if user_data.get("transactions") and (query or selected_filter != "All")
                    else "No transactions yet.\nAdd a payment or expense to start the ledger."
                )
            )
            empty_label.place(relx=0.5, rely=0.5, anchor="center")

    def clear_filters():
        search_var.set("")
        filter_var.set("All")
        refresh_table()
        search_entry.focus()

    def add_payment():
        name = payment_name.get().strip()
        amount = parse_amount(payment_amount.get())

        if not name:
            show_feedback(
                payment_feedback,
                "Enter the student's name or choose a contact.",
                "error",
            )
            payment_name.focus()
            return

        if amount is None:
            show_feedback(payment_feedback, "Enter a valid amount.", "error")
            payment_amount.focus()
            return

        if amount <= 0:
            show_feedback(
                payment_feedback,
                "Amount must be greater than zero.",
                "error",
            )
            payment_amount.focus()
            return

        transaction = make_transaction(
            "Payment",
            name,
            amount,
            payment_category.get() or "Contribution",
            payment_method.get() or "Cash",
        )
        user_data["balance"] = round(user_data["balance"] + amount, 2)
        user_data["transactions"].append(transaction)
        save_data()

        payment_name.set("")
        payment_amount.delete(0, tk.END)
        refresh_table()
        update_information()
        show_feedback(
            payment_feedback,
            f"Payment recorded • new balance {currency(user_data['balance'])}",
            "success",
        )
        payment_name.focus()

    def add_expense():
        purpose = expense_name.get().strip()
        amount = parse_amount(expense_amount.get())

        if not purpose:
            show_feedback(
                expense_feedback,
                "Enter a purpose for this expense.",
                "error",
            )
            expense_name.focus()
            return

        if amount is None:
            show_feedback(expense_feedback, "Enter a valid amount.", "error")
            expense_amount.focus()
            return

        if amount <= 0:
            show_feedback(
                expense_feedback,
                "Amount must be greater than zero.",
                "error",
            )
            expense_amount.focus()
            return

        available = parse_amount(user_data.get("balance", 0)) or 0

        if amount > available:
            shortfall = amount - available
            show_feedback(
                expense_feedback,
                (
                    f"INSUFFICIENT FUNDS • Available {currency(available)} • "
                    f"Need {currency(shortfall)} more. Nothing was saved."
                ),
                "warning",
            )
            expense_amount.focus()
            return

        transaction = make_transaction(
            "Expense",
            purpose,
            amount,
            expense_category.get() or "Other",
            expense_method.get() or "Cash",
        )
        user_data["balance"] = round(user_data["balance"] - amount, 2)
        user_data["transactions"].append(transaction)
        save_data()

        expense_name.delete(0, tk.END)
        expense_amount.delete(0, tk.END)
        refresh_table()
        update_information()
        show_feedback(
            expense_feedback,
            f"Expense recorded • remaining balance {currency(user_data['balance'])}",
            "success",
        )
        expense_name.focus()

    def set_budget():
        dialog = tk.Toplevel(window)
        dialog.title("Set Budget")
        dialog.geometry("390x235")
        dialog.resizable(False, False)
        dialog.configure(bg=theme["bg"])
        dialog.transient(window)

        card = tk.Frame(
            dialog,
            bg=theme["card"],
            highlightbackground=theme["border"],
            highlightthickness=1,
        )
        card.pack(fill="both", expand=True, padx=18, pady=18)

        tk.Label(
            card,
            text="SET SPENDING BUDGET",
            font=("Segoe UI", 12, "bold"),
            bg=theme["card"],
            fg=theme["text"],
        ).pack(pady=(18, 3))
        tk.Label(
            card,
            text="Enter 0 to turn budget tracking off.",
            font=("Segoe UI", 9),
            bg=theme["card"],
            fg=theme["muted"],
        ).pack(pady=(0, 12))

        budget_entry = make_entry(card, width=25)
        current_budget = parse_amount(user_data.get("budget", 0)) or 0
        budget_entry.insert(0, f"{current_budget:.2f}" if current_budget else "")
        budget_entry.pack(ipady=5)

        dialog_feedback = tk.Label(
            card,
            text="",
            font=("Segoe UI", 8),
            bg=theme["card"],
            fg=theme["danger"],
        )
        dialog_feedback.pack(pady=(5, 0))

        def apply_budget():
            value = parse_amount(budget_entry.get())

            if value is None or value < 0:
                dialog_feedback.config(
                    text="Enter a valid non-negative amount.",
                    fg=theme["danger"],
                )
                return

            user_data["budget"] = round(value, 2)
            save_data()
            update_information()
            show_feedback(
                ledger_status_label,
                "Budget tracking disabled." if value == 0 else "Budget updated.",
                "success",
            )
            dialog.destroy()

        make_button(
            card,
            "SAVE BUDGET",
            apply_budget,
            color=theme["primary"],
            active_color=theme["primary_dark"],
            width=20,
        ).pack(pady=8)

        budget_entry.focus()
        dialog.bind("<Return>", lambda event: apply_budget())
        dialog.grab_set()

    def manage_contacts():
        dialog = tk.Toplevel(window)
        dialog.title("Manage Contacts")
        dialog.geometry("560x470")
        dialog.minsize(500, 400)
        dialog.configure(bg=theme["bg"])
        dialog.transient(window)

        tk.Label(
            dialog,
            text="CONTACTS",
            font=("Segoe UI", 17, "bold"),
            bg=theme["bg"],
            fg=theme["text"],
        ).pack(anchor="w", padx=22, pady=(18, 2))
        tk.Label(
            dialog,
            text="Save student names once, then reuse them when recording payments.",
            font=("Segoe UI", 9),
            bg=theme["bg"],
            fg=theme["muted"],
        ).pack(anchor="w", padx=22, pady=(0, 12))

        form = tk.Frame(
            dialog,
            bg=theme["card"],
            highlightbackground=theme["border"],
            highlightthickness=1,
        )
        form.pack(fill="x", padx=22)
        form.columnconfigure(1, weight=1)

        tk.Label(
            form,
            text="Name",
            font=("Segoe UI", 9, "bold"),
            bg=theme["card"],
            fg=theme["text"],
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(12, 5))
        contact_name_entry = make_entry(form, width=32)
        contact_name_entry.grid(
            row=0,
            column=1,
            sticky="ew",
            padx=12,
            pady=(12, 5),
            ipady=4,
        )

        tk.Label(
            form,
            text="Details",
            font=("Segoe UI", 9, "bold"),
            bg=theme["card"],
            fg=theme["text"],
        ).grid(row=1, column=0, sticky="w", padx=12, pady=5)
        contact_details_entry = make_entry(form, width=32)
        contact_details_entry.grid(
            row=1,
            column=1,
            sticky="ew",
            padx=12,
            pady=5,
            ipady=4,
        )

        contact_feedback = tk.Label(
            form,
            text="",
            font=("Segoe UI", 8),
            bg=theme["card"],
            fg=theme["muted"],
        )
        contact_feedback.grid(
            row=2,
            column=0,
            columnspan=2,
            sticky="w",
            padx=12,
            pady=(2, 5),
        )

        list_frame = tk.Frame(
            dialog,
            bg=theme["card"],
            highlightbackground=theme["border"],
            highlightthickness=1,
        )
        list_frame.pack(fill="both", expand=True, padx=22, pady=12)
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)

        contact_tree = ttk.Treeview(
            list_frame,
            columns=("Name", "Details"),
            show="headings",
            selectmode="browse",
        )
        contact_tree.heading("Name", text="NAME", anchor="w")
        contact_tree.heading("Details", text="DETAILS", anchor="w")
        contact_tree.column("Name", width=220, anchor="w")
        contact_tree.column("Details", width=240, anchor="w")
        contact_tree.grid(row=0, column=0, sticky="nsew")

        contact_scrollbar = ttk.Scrollbar(
            list_frame,
            orient="vertical",
            command=contact_tree.yview,
        )
        contact_scrollbar.grid(row=0, column=1, sticky="ns")
        contact_tree.configure(yscrollcommand=contact_scrollbar.set)

        def refresh_contacts():
            for item in contact_tree.get_children():
                contact_tree.delete(item)

            for index, contact in enumerate(user_data.get("contacts", [])):
                contact_tree.insert(
                    "",
                    "end",
                    iid=f"contact_{index}",
                    values=(
                        contact.get("name", ""),
                        contact.get("details", "") or "—",
                    ),
                )

        def save_contact():
            name = contact_name_entry.get().strip()
            details = contact_details_entry.get().strip()

            if not name:
                contact_feedback.config(
                    text="Enter a contact name.",
                    fg=theme["danger"],
                )
                return

            existing = None
            for contact in user_data["contacts"]:
                if contact["name"].casefold() == name.casefold():
                    existing = contact
                    break

            if existing:
                existing["name"] = name
                existing["details"] = details
                action = "updated"
            else:
                user_data["contacts"].append({
                    "name": name,
                    "details": details,
                })
                action = "added"

            save_data()
            update_contact_values()
            refresh_contacts()
            contact_name_entry.delete(0, tk.END)
            contact_details_entry.delete(0, tk.END)
            contact_feedback.config(
                text=f"Contact {action}.",
                fg=theme["success"],
            )
            contact_name_entry.focus()

        def remove_contact():
            selection = contact_tree.selection()

            if not selection:
                contact_feedback.config(
                    text="Select a contact to remove.",
                    fg=theme["danger"],
                )
                return

            index = int(selection[0].replace("contact_", ""))
            contact = user_data["contacts"][index]

            if not messagebox.askyesno(
                "Remove Contact",
                f"Remove {contact['name']} from your contact list?",
                parent=dialog,
            ):
                return

            user_data["contacts"].pop(index)
            save_data()
            update_contact_values()
            refresh_contacts()
            contact_feedback.config(
                text="Contact removed.",
                fg=theme["success"],
            )

        contact_buttons = tk.Frame(dialog, bg=theme["bg"])
        contact_buttons.pack(fill="x", padx=22, pady=(0, 15))

        make_button(
            contact_buttons,
            "SAVE CONTACT",
            save_contact,
            color=theme["primary"],
            active_color=theme["primary_dark"],
            width=15,
        ).pack(side="left")
        make_button(
            contact_buttons,
            "REMOVE SELECTED",
            remove_contact,
            color=theme["danger"],
            active_color=theme["danger_dark"],
            width=17,
        ).pack(side="left", padx=8)
        make_button(
            contact_buttons,
            "CLOSE",
            dialog.destroy,
            color=theme["soft"],
            fg=theme["primary"],
            active_color=theme["selected"],
            width=10,
        ).pack(side="right")

        refresh_contacts()
        contact_name_entry.focus()
        dialog.grab_set()

    def export_csv():
        transactions = user_data.get("transactions", [])

        if not transactions:
            show_feedback(
                ledger_status_label,
                "There are no transactions to export yet.",
                "warning",
            )
            return

        default_name = (
            f"{current_user}_ledger_{datetime.now().strftime('%Y%m%d')}.csv"
        )
        filename = filedialog.asksaveasfilename(
            title="Export Accounting Ledger",
            initialfile=default_name,
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        )

        if not filename:
            return

        try:
            with open(filename, "w", newline="", encoding="utf-8-sig") as file:
                writer = csv.writer(file)
                writer.writerow([
                    "Type",
                    "Name/Purpose",
                    "Category",
                    "Method",
                    "Amount",
                    "Date",
                    "Time Added",
                    "Timestamp",
                ])

                for transaction in transactions:
                    writer.writerow([
                        transaction.get("Type", ""),
                        transaction.get("Name/Purpose", ""),
                        transaction.get("Category", ""),
                        transaction.get("Method", ""),
                        transaction.get("Amount", ""),
                        transaction.get("Date", ""),
                        transaction.get("Time", ""),
                        transaction.get("Timestamp", ""),
                    ])

            show_feedback(
                ledger_status_label,
                f"Ledger exported • {os.path.basename(filename)}",
                "success",
            )
        except OSError as error:
            show_feedback(
                ledger_status_label,
                f"Export failed: {error}",
                "error",
            )

    def void_selected():
        selection = tree.selection()

        if not selection:
            show_feedback(
                ledger_status_label,
                "Select a transaction first.",
                "warning",
            )
            return

        try:
            index = int(selection[0].replace("tx_", ""))
            transaction = user_data["transactions"][index]
        except (ValueError, IndexError):
            show_feedback(
                ledger_status_label,
                "That transaction is no longer available.",
                "error",
            )
            refresh_table()
            return

        amount = transaction_amount(transaction)
        transaction_type = transaction.get("Type", "Expense")
        name = transaction.get("Name/Purpose", "transaction")

        if transaction_type == "Payment" and amount > user_data["balance"]:
            show_feedback(
                ledger_status_label,
                (
                    "This payment cannot be voided yet because some of its "
                    "funds have already been spent. Void the related expense first."
                ),
                "warning",
            )
            return

        if not messagebox.askyesno(
            "Void Transaction",
            f"Void this {transaction_type.lower()} for {name} ({currency(amount)})?",
        ):
            return

        if transaction_type == "Payment":
            user_data["balance"] = round(user_data["balance"] - amount, 2)
        else:
            user_data["balance"] = round(user_data["balance"] + amount, 2)

        user_data["transactions"].pop(index)
        save_data()
        refresh_table()
        update_information()
        show_feedback(
            ledger_status_label,
            "Transaction voided and balance recalculated.",
            "success",
        )

    def show_transaction_details(_event=None):
        selection = tree.selection()

        if not selection:
            return

        try:
            index = int(selection[0].replace("tx_", ""))
            transaction = user_data["transactions"][index]
        except (ValueError, IndexError):
            return

        dialog = tk.Toplevel(window)
        dialog.title("Transaction Details")
        dialog.geometry("430x360")
        dialog.resizable(False, False)
        dialog.configure(bg=theme["bg"])
        dialog.transient(window)

        card = tk.Frame(
            dialog,
            bg=theme["card"],
            highlightbackground=theme["border"],
            highlightthickness=1,
        )
        card.pack(fill="both", expand=True, padx=18, pady=18)

        tk.Label(
            card,
            text="TRANSACTION DETAILS",
            font=("Segoe UI", 13, "bold"),
            bg=theme["card"],
            fg=theme["text"],
        ).pack(pady=(18, 12))

        details = [
            ("Type", transaction.get("Type", "")),
            ("Name / Purpose", transaction.get("Name/Purpose", "")),
            ("Category", transaction.get("Category", "General")),
            ("Method", transaction.get("Method", "Cash")),
            ("Amount", transaction.get("Amount", "")),
            ("Date", transaction.get("Date", "")),
            ("Time Added", transaction.get("Time", "—")),
        ]

        for label_text, value in details:
            row = tk.Frame(card, bg=theme["card"])
            row.pack(fill="x", padx=24, pady=2)

            tk.Label(
                row,
                text=f"{label_text}:",
                font=("Segoe UI", 9, "bold"),
                width=16,
                anchor="w",
                bg=theme["card"],
                fg=theme["muted"],
            ).pack(side="left")
            tk.Label(
                row,
                text=value,
                font=("Segoe UI", 9),
                anchor="w",
                bg=theme["card"],
                fg=theme["text"],
            ).pack(side="left", fill="x", expand=True)

        make_button(
            card,
            "CLOSE",
            dialog.destroy,
            color=theme["soft"],
            fg=theme["primary"],
            active_color=theme["selected"],
            width=12,
        ).pack(pady=15)

        dialog.grab_set()

    # --------------------------------------------------------
    # ACTION BUTTONS
    # --------------------------------------------------------

    make_button(
        payment_frame,
        "ADD PAYMENT",
        add_payment,
        color=theme["success"],
        active_color=theme["success_dark"],
        width=17,
    ).grid(row=4, column=2, sticky="e", padx=4, pady=(7, 0))

    make_button(
        expense_frame,
        "ADD EXPENSE",
        add_expense,
        color=theme["danger"],
        active_color=theme["danger_dark"],
        width=17,
    ).grid(row=4, column=1, sticky="e", padx=4, pady=(7, 0))

    make_button(
        payment_frame,
        "MANAGE CONTACTS",
        manage_contacts,
        color=theme["soft"],
        fg=theme["primary"],
        active_color=theme["selected"],
        width=17,
    ).grid(row=4, column=1, sticky="w", padx=4, pady=(7, 0))

    make_button(
        budget_top,
        "SET BUDGET",
        set_budget,
        color=theme["soft"],
        fg=theme["primary"],
        active_color=theme["selected"],
        width=11,
    ).pack(side="right")

    make_button(
        toolbar_top,
        "VOID SELECTED",
        void_selected,
        color=theme["danger"],
        active_color=theme["danger_dark"],
        width=13,
    ).pack(side="right", padx=(6, 0))
    make_button(
        toolbar_top,
        "EXPORT CSV",
        export_csv,
        color=theme["secondary"],
        active_color=theme["primary_dark"],
        width=11,
    ).pack(side="right", padx=(6, 0))
    make_button(
        toolbar_top,
        "CONTACTS",
        manage_contacts,
        color=theme["soft"],
        fg=theme["primary"],
        active_color=theme["selected"],
        width=10,
    ).pack(side="right", padx=(6, 0))

    make_button(
        toolbar,
        "CLEAR FILTERS",
        clear_filters,
        color=theme["soft"],
        fg=theme["primary"],
        active_color=theme["selected"],
        width=13,
    ).pack(side="left")

    search_entry.bind("<KeyRelease>", refresh_table)
    filter_box.bind("<<ComboboxSelected>>", refresh_table)
    tree.bind("<Double-1>", show_transaction_details)

    refresh_table()
    update_information()


# ============================================================
# START PROGRAM
# ============================================================

window.bind("<F11>", lambda _event: toggle_fullscreen())
show_login()
window.mainloop()
