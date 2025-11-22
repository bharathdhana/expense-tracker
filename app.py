import mysql.connector
from datetime import datetime
from tabulate import tabulate

# Database Configuration
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "bharath@1",
    "database": "expense_tracker"
}

def connect_db():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except mysql.connector.Error as err:
        print(f"Error connecting to MySQL: {err}")
        return None

# Global connection
db = connect_db()
if not db:
    exit()

cursor = db.cursor()

# Create table if not exists
cursor.execute("""
CREATE TABLE IF NOT EXISTS transactions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    type ENUM('income', 'expense') NOT NULL,
    amount DECIMAL(10, 2) NOT NULL CHECK (amount > 0),
    category VARCHAR(100),
    note VARCHAR(255),
    date DATE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")
db.commit()

def add_transaction():
    print("\n--- Add New Transaction ---")

    while True:
        t_type = input("Type (income/expense): ").strip().lower()
        if t_type in ['income', 'expense']:
            break
        print("Invalid! Please enter 'income' or 'expense'.")

    while True:
        try:
            amount = float(input("Amount ($): "))
            if amount <= 0:
                raise ValueError("Amount must be positive!")
            break
        except ValueError as e:
            print(f"Invalid input: {e}")

    category = input("Category (e.g., Salary, Food, Rent): ").strip()
    note = input("Note (optional): ").strip()

    while True:
        date_input = input("Date (YYYY-MM-DD) [Press Enter for today]: ").strip()
        if not date_input:
            date = datetime.today().strftime('%Y-%m-%d')
            break
        try:
            parsed_date = datetime.strptime(date_input, '%Y-%m-%d')
            date = parsed_date.strftime('%Y-%m-%d')
            break
        except ValueError:
            print("Invalid format! Use YYYY-MM-DD")

    try:
        cursor.execute(
            """INSERT INTO transactions 
               (type, amount, category, note, date) 
               VALUES (%s, %s, %s, %s, %s)""",
            (t_type, amount, category or None, note or None, date)
        )
        db.commit()
        print(f"{t_type.capitalize()} of ${amount:,.2f} added successfully on {date}!")
    except Exception as e:
        db.rollback()
        print(f"Failed to add transaction: {e}")

def show_balance():
    print("\n--- Current Financial Summary ---")
    cursor.execute("SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE type='income'")
    total_income = cursor.fetchone()[0] or 0.0

    cursor.execute("SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE type='expense'")
    total_expense = cursor.fetchone()[0] or 0.0

    balance = total_income - total_expense

    print(f"{'Total Income:':<15} ${total_income:>12,.2f}")
    print(f"{'Total Expense:':<15} ${total_expense:>12,.2f}")
    print("-" * 32)
    color = "\033[92m" if balance >= 0 else "\033[91m"  # Green if positive, Red if negative
    reset = "\033[0m"
    print(f"{'Balance:':<15} {color}${balance:>12,.2f}{reset}")

def view_recent_transactions(limit=10):
    print(f"\n--- Recent {limit} Transactions ---")
    cursor.execute("""
        SELECT date, type, amount, category, note 
        FROM transactions 
        ORDER BY date DESC, id DESC 
        LIMIT %s
    """, (limit,))
    rows = cursor.fetchall()

    if not rows:
        print("No transactions found.")
        return

    # Format for beautiful table
    table_data = []
    for row in rows:
        date, t_type, amount, cat, note = row
        t_type = t_type.capitalize()
        amount_str = f"${amount:,.2f}"
        table_data.append([date, t_type, amount_str, cat or "-", note or "-"])

    print(tabulate(table_data,
                   headers=["Date", "Type", "Amount", "Category", "Note"],
                   tablefmt="github"))

def monthly_report():
    print("\n--- Monthly Report ---")
    month_input = input("Enter month (MM): ").strip()
    year_input = input("Enter year (YYYY): ").strip()

    if not (month_input.isdigit() and year_input.isdigit()):
        print("Invalid input!")
        return

    month, year = int(month_input), int(year_input)

    if not (1 <= month <= 12 and 2000 <= year <= 9999):
        print("Invalid month or year range!")
        return

    cursor.execute("""
        SELECT type, COALESCE(SUM(amount), 0) 
        FROM transactions 
        WHERE MONTH(date) = %s AND YEAR(date) = %s 
        GROUP BY type
    """, (month, year))

    result = cursor.fetchall()
    income = expense = 0.0
    for t_type, amt in result:
        if t_type == 'income':
            income = float(amt)
        else:
            expense = float(amt)

    balance = income - expense

    print(f"\n--- Report: {month:02d}/{year} ---")
    print(f"{'Income':<12}: ${income:>10,.2f}")
    print(f"{'Expense':<12}: ${expense:>10,.2f}")
    print("-" * 26)
    status = "Surplus" if balance > 0 else "Deficit" if balance < 0 else "Balanced"
    color = "\033[92m" if balance >= 0 else "\033[91m"
    print(f"{status + 'Net ' + status + ':':<12} {color}${balance:>10,.2f}\033[0m")

def category_breakdown():
    print("\n--- Expense Breakdown by Category (All Time) ---")
    cursor.execute("""
        SELECT category, SUM(amount) as total 
        FROM transactions 
        WHERE type='expense' AND category IS NOT NULL 
        GROUP BY category 
        ORDER BY total DESC
    """)
    rows = cursor.fetchall()

    if not rows:
        print("No expense categories recorded yet.")
        return

    table = [[cat or "Uncategorized", f"${amt:,.2f}"] for cat, amt in rows]
    print(tabulate(table, headers=["Category", "Total Spent"], tablefmt="simple"))

def main_menu():
    print("\n" + "="*50)
    print("     EXPENSE TRACKER - PERSONAL FINANCE")
    print("="*50)

    while True:
        print("\nMenu:")
        print("1. Add Transaction")
        print("2. Show Balance")
        print("3. View Recent Transactions")
        print("4. Monthly Report")
        print("5. Expense by Category")
        print("6. Exit")

        choice = input("\nEnter your choice (1-6): ").strip()

        if choice == '1':
            add_transaction()
        elif choice == '2':
            show_balance()
        elif choice == '3':
            limit = input("How many recent transactions? (default 10): ").strip()
            view_recent_transactions(int(limit) if limit.isdigit() else 10)
        elif choice == '4':
            monthly_report()
        elif choice == '5':
            category_breakdown()
        elif choice == '6':
            print("\nThank you for using Expense Tracker! Stay financially aware!")
            db.close()
            break
        else:
            print("Invalid choice! Please select 1–6.")

if __name__ == "__main__":
    try:
        main_menu()
    except KeyboardInterrupt:
        print("\n\nGoodbye!")
        db.close()