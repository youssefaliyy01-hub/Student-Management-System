import hashlib
import hmac
import secrets
import sqlite3
from contextlib import contextmanager


class Database:
    PASSWORD_ITERATIONS = 200_000

    def __init__(self, db_name="student.db"):
        self.db_name = db_name

    def connect(self):
        return sqlite3.connect(self.db_name)

    @contextmanager
    def _connection(self):
        conn = self.connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def create_table(self):
        with self._connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_code TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    department TEXT NOT NULL,
                    level TEXT NOT NULL,
                    email TEXT,
                    phone TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS departments (
                    name TEXT PRIMARY KEY COLLATE NOCASE
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    username TEXT PRIMARY KEY COLLATE NOCASE,
                    password_salt TEXT NOT NULL,
                    password_hash TEXT NOT NULL
                )
            """)
            conn.execute("""
                INSERT OR IGNORE INTO departments (name)
                SELECT DISTINCT TRIM(department)
                FROM students
                WHERE TRIM(department) != ''
            """)

    def has_users(self):
        with self._connection() as conn:
            return conn.execute("SELECT 1 FROM users LIMIT 1").fetchone() is not None

    def create_user(self, username, password):
        salt = secrets.token_bytes(16)
        password_hash = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, self.PASSWORD_ITERATIONS
        )
        with self._connection() as conn:
            conn.execute(
                "INSERT INTO users (username, password_salt, password_hash) VALUES (?, ?, ?)",
                (username, salt.hex(), password_hash.hex()),
            )

    def authenticate(self, username, password):
        with self._connection() as conn:
            user = conn.execute(
                "SELECT password_salt, password_hash FROM users WHERE username = ?",
                (username,),
            ).fetchone()
        if user is None:
            return False
        salt = bytes.fromhex(user[0])
        candidate = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, self.PASSWORD_ITERATIONS
        )
        return hmac.compare_digest(candidate.hex(), user[1])

    def change_password(self, username, current_password, new_password):
        if not self.authenticate(username, current_password):
            return False
        salt = secrets.token_bytes(16)
        password_hash = hashlib.pbkdf2_hmac(
            "sha256", new_password.encode("utf-8"), salt, self.PASSWORD_ITERATIONS
        )
        with self._connection() as conn:
            conn.execute(
                "UPDATE users SET password_salt = ?, password_hash = ? WHERE username = ?",
                (salt.hex(), password_hash.hex(), username),
            )
        return True

    def add_student(self, student):
        with self._connection() as conn:
            conn.execute(
                """INSERT INTO students
                   (student_code, name, department, level, email, phone)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    student.student_code,
                    student.name,
                    student.department,
                    student.level,
                    student.email,
                    student.phone,
                ),
            )
            conn.execute(
                "INSERT OR IGNORE INTO departments (name) VALUES (?)",
                (student.department,),
            )

    def get_all_students(self):
        with self._connection() as conn:
            return conn.execute(
                "SELECT * FROM students ORDER BY id"
            ).fetchall()

    def update_student(self, student):
        with self._connection() as conn:
            conn.execute(
                """UPDATE students SET name = ?, department = ?, level = ?,
                   email = ?, phone = ? WHERE student_code = ?""",
                (
                    student.name,
                    student.department,
                    student.level,
                    student.email,
                    student.phone,
                    student.student_code,
                ),
            )
            conn.execute(
                "INSERT OR IGNORE INTO departments (name) VALUES (?)",
                (student.department,),
            )

    def delete_student(self, student_code):
        with self._connection() as conn:
            conn.execute(
                "DELETE FROM students WHERE student_code = ?", (student_code,)
            )

    def search_student(self, keyword):
        with self._connection() as conn:
            return conn.execute(
                """SELECT * FROM students
                   WHERE student_code = ? OR name LIKE ?
                   ORDER BY id""",
                (keyword, f"%{keyword}%"),
            ).fetchall()

    def get_departments(self):
        with self._connection() as conn:
            return conn.execute(
                """SELECT departments.name, COUNT(students.id)
                   FROM departments
                   LEFT JOIN students
                   ON students.department = departments.name COLLATE NOCASE
                   GROUP BY departments.name
                   ORDER BY departments.name COLLATE NOCASE"""
            ).fetchall()

    def add_department(self, name):
        with self._connection() as conn:
            conn.execute("INSERT INTO departments (name) VALUES (?)", (name,))

    def rename_department(self, old_name, new_name):
        with self._connection() as conn:
            conn.execute(
                "UPDATE departments SET name = ? WHERE name = ?",
                (new_name, old_name),
            )
            conn.execute(
                "UPDATE students SET department = ? WHERE department = ? COLLATE NOCASE",
                (new_name, old_name),
            )

    def delete_department(self, name):
        with self._connection() as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM students WHERE department = ? COLLATE NOCASE", (name,)
            ).fetchone()[0]
            if count:
                raise ValueError("This department still has students.")
            conn.execute("DELETE FROM departments WHERE name = ?", (name,))

    def get_report_counts(self, field):
        if field not in ("department", "level"):
            raise ValueError("Unsupported report field.")
        with self._connection() as conn:
            return conn.execute(
                f"SELECT {field}, COUNT(*) FROM students GROUP BY {field} ORDER BY {field}"
            ).fetchall()
