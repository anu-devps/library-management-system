from datetime import date, timedelta
import psycopg2
from db import get_connection

FINE_PER_DAY=5
LOAN_DAYS=14

def add_book():
    title=input("Book title:").strip()
    author=input("Author:").strip()
    copies=int(input("Copies:"))

    conn=get_connection()
    cur=conn.cursor()
    cur.execute(
        "insert into books (title, author, total_copies, available_copies) values (%s, %s, %s ,%s)",
        (title, author, copies, copies)
    ) 
    conn.commit()
    conn.close()
    print("Book add!")

def list_books():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("select id, title, author, available_copies, total_copies from books order by id")
    rows = cur.fetchall()
    conn.close()

    if not rows:
        print("I will add the books later.")
    for r in rows:
        print(f"ID:{r[0]} | {r[1]} | {r[2]} | Available: {r[3]}/{r[4]}")

def add_member():
    name = input("Member name: ").strip()
    phone = input("Phone: ").strip()
    conn = get_connection()

    try:
        cur = conn.cursor()
        cur.execute(
            "insert into members (name, phone) values (%s, %s) returning id",
            (name, phone)
        )
        member_id = cur.fetchone()[0]
        conn.commit()
        print(f" The Member has been added! Member ID = {member_id}")
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        print("The phone number already exists.")
    finally:
        conn.close()

def issue_book():
    member_id = int(input("Member ID: "))
    book_id = int(input("Book ID: "))
    conn = get_connection()

    try:
        cur = conn.cursor()
        cur.execute("select 1 from members where id = %s", (member_id,))
        if cur.fetchone() is None:
            print("This Member ID does not exists.")
            return
        cur.execute("select available_copies from books where id = %s for update", (book_id,))
        row = cur.fetchone()

        if row is None:
            print("This Book ID does not exists.")
            return
        if row[0] <= 0:
            print("No copies, All copies have been issued.")
            return
        due = date.today() + timedelta(days=LOAN_DAYS)
        cur.execute(
            "insert into issues (member_id, book_id, due_date) values (%s, %s, %s) returning id",
            (member_id, book_id, due)
        )
        issue_id = cur.fetchone()[0]
        cur.execute(
            "update books set available_copies = available_copies - 1 where id = %s",
            (book_id,)
        )
        conn.commit()
        print(f"Already issued! Issue ID = {issue_id}, Due date = {due}")
    except Exception as e:
        conn.rollback()
        print("Error:", e)
    finally:
        conn.close()

def return_book():
    issue_id = int(input("Issue ID: "))
    conn = get_connection()

    try:
        cur = conn.cursor()
        cur.execute(
            "select book_id, due_date, return_date from issues where id = %s",
            (issue_id,)
        )
        row = cur.fetchone()
        if row is None:
            print("This Issue ID does not exists.")
            return
        book_id, due_date, return_date = row
        if return_date is not None:
            print("This book has already been returned.")
            return
        today = date.today()
        late_days = (today - due_date).days
        fine = late_days * FINE_PER_DAY if late_days > 0 else 0
        cur.execute(
            "update issues set return_date = %s, fine = %s where id = %s",
            (today, fine, issue_id)
        )
        cur.execute(
            "update books set available_copies = available_copies + 1 where id = %s",
            (book_id,)
        )
        conn.commit()
        print(" It has been Returned!")
        if fine > 0:
            print(f"{late_days} naal late. Fine = Rs.{fine}")
    except Exception as e:
        conn.rollback()
        print("Error:", e)
    finally:
        conn.close()

def search_books():
    keyword = input("Enter book title or author name: ").strip()
    conn = get_connection()

    try:
        cur = conn.cursor()
        cur.execute(
            "select id, title, author, available_copies, total_copies "
            "from books where title ilike %s or author ilike %s order by title",
            (f"%{keyword}%", f"%{keyword}%")
        )
        rows = cur.fetchall()
        if not rows:
            print("No books found.")
        for r in rows:
            print(f"ID:{r[0]} | {r[1]} | {r[2]} | Available: {r[3]}/{r[4]}")
    finally:
        conn.close()

def overdue_list():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            select i.id, m.name, b.title, i.due_date,
                   (current_date - i.due_date) as late_days
            from issues i
            join members m on m.id = i.member_id
            join books b on b.id = i.book_id
            where i.return_date is null and i.due_date < current_date
            order by i.due_date
            """
        )
        rows = cur.fetchall()
        if not rows:
            print("No Overdue books.")
        for r in rows:
            print(f"Issue:{r[0]} | {r[1]} | {r[2]} | Due: {r[3]} | {r[4]} naal late | Fine: Rs.{r[4] * FINE_PER_DAY}")
    finally:
        conn.close()

def main():
    while True:
        print("\n===== Library Management =====")
        print("1. Book add")
        print("2. Ellaa books paaka")
        print("3. Member add")
        print("4. Book issue")
        print("5. Book return")
        print("6. Book search")
        print("7. Overdue list")
        print("0. Exit")
        choice = input("Choice: ").strip()

        if choice == "1":
            add_book()
        elif choice == "2":
            list_books()
        elif choice == "3":
            add_member()
        elif choice == "4":
            issue_book()
        elif choice == "5":
            return_book()
        elif choice == "6":
            search_books()
        elif choice == "7":
            overdue_list()
        elif choice == "0":
            print("Bye!")
            break
        else:
            print("Wrong choice.")
main()
issue_book()
return_book()
list_books()
add_member()
add_book()
    