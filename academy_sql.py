"""Read-only SQL practice engine for the Learning Academy.

Student queries run against a fresh in-memory sample database. No application,
workspace, user or model data is attached to this connection.
"""
import sqlite3
import time

MAX_QUERY_LENGTH = 4000
MAX_ROWS = 100
QUERY_TIMEOUT_SECONDS = 0.35
_ALLOWED_TABLES = {"employees", "sales", "products"}
_ALLOWED_FUNCTIONS = {
    "abs", "avg", "coalesce", "count", "date", "ifnull", "length",
    "lower", "max", "min", "round", "strftime", "substr", "sum",
    "typeof", "upper",
}


def _database():
    connection = sqlite3.connect(":memory:")
    connection.executescript("""
        CREATE TABLE employees (
            employee_id INTEGER PRIMARY KEY, employee_name TEXT NOT NULL,
            department TEXT NOT NULL, city TEXT NOT NULL, salary INTEGER NOT NULL
        );
        CREATE TABLE products (
            product_id INTEGER PRIMARY KEY, product_name TEXT NOT NULL,
            category TEXT NOT NULL, unit_price REAL NOT NULL
        );
        CREATE TABLE sales (
            sale_id INTEGER PRIMARY KEY, employee_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL, quantity INTEGER NOT NULL, sale_date TEXT NOT NULL
        );
        INSERT INTO employees VALUES
            (1,'Ada','Engineering','Lagos',82000),
            (2,'Tunde','Sales','Abuja',56000),
            (3,'Mira','Sales','Lagos',61000),
            (4,'Chidi','Operations','Enugu',49000),
            (5,'Zara','Engineering','Abuja',91000),
            (6,'Ife','Operations','Lagos',52000);
        INSERT INTO products VALUES
            (1,'Laptop','Computers',850.0),
            (2,'Monitor','Displays',220.0),
            (3,'Keyboard','Accessories',45.0),
            (4,'Mouse','Accessories',25.0);
        INSERT INTO sales VALUES
            (1,1,1,2,'2026-01-04'),(2,2,2,3,'2026-01-05'),
            (3,3,3,5,'2026-01-06'),(4,1,4,4,'2026-01-08'),
            (5,5,1,1,'2026-01-09'),(6,6,2,2,'2026-01-10'),
            (7,3,4,3,'2026-01-12'),(8,2,3,2,'2026-01-13');
    """)
    return connection


def execute_student_query(query):
    """Run one bounded SELECT/CTE against the fixed teaching dataset."""
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Enter a SQL query first.")
    if len(query) > MAX_QUERY_LENGTH:
        raise ValueError("Query is too long. Keep it under 4,000 characters.")
    if "\x00" in query:
        raise ValueError("The query contains an invalid character.")
    if not query.lstrip().lower().startswith(("select", "with")):
        raise ValueError("Only SELECT queries and read-only WITH queries are allowed.")

    connection = _database()
    deadline = time.monotonic() + QUERY_TIMEOUT_SECONDS

    def authorise(action, arg1, arg2, database_name, trigger_name):
        if action in (sqlite3.SQLITE_SELECT, getattr(sqlite3, "SQLITE_RECURSIVE", -1)):
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_READ:
            return sqlite3.SQLITE_OK if arg1 in _ALLOWED_TABLES else sqlite3.SQLITE_DENY
        if action == sqlite3.SQLITE_FUNCTION:
            function_name = (arg2 or arg1 or "").lower()
            return sqlite3.SQLITE_OK if function_name in _ALLOWED_FUNCTIONS else sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_DENY

    def timed_out():
        return 1 if time.monotonic() > deadline else 0

    started = time.monotonic()
    try:
        connection.set_authorizer(authorise)
        connection.set_progress_handler(timed_out, 1000)
        cursor = connection.execute(query)
        columns = [item[0] for item in (cursor.description or [])]
        if len(columns) > 20:
            raise ValueError("Return no more than 20 columns.")
        rows = cursor.fetchmany(MAX_ROWS + 1)
        truncated = len(rows) > MAX_ROWS
        rows = rows[:MAX_ROWS]
        return {
            "columns": columns,
            "rows": [list(row) for row in rows],
            "row_count": len(rows),
            "truncated": truncated,
            "duration_ms": round((time.monotonic() - started) * 1000, 2),
        }
    except sqlite3.Error as exc:
        message = str(exc)
        if "interrupted" in message.lower():
            raise ValueError("That query took too long. Try a simpler query.") from None
        if "not authorized" in message.lower():
            raise ValueError("That operation is blocked. Use SELECT with the three sample tables only.") from None
        if "one statement at a time" in message.lower():
            raise ValueError("Run one SQL statement at a time.") from None
        raise ValueError("SQL error: " + message[:220]) from None
    finally:
        connection.close()
