
import sqlite3
from pathlib import Path

# Create database directory
BASE_DIR = Path(__file__).resolve().parent
DB_DIR = BASE_DIR / "database"
DB_DIR.mkdir(exist_ok=True)

# Database file path
DB_PATH = DB_DIR / "student.db"

# Connect to database
connection = sqlite3.connect(DB_PATH)

# Enable foreign key constraints
connection.execute("PRAGMA foreign_keys = ON")

cursor = connection.cursor()

# 1. DEPARTMENTS
cursor.execute("""
CREATE TABLE IF NOT EXISTS DEPARTMENTS (
    department_id INTEGER PRIMARY KEY,
    department_name TEXT NOT NULL UNIQUE
)
""")

# 2. STUDENTS
cursor.execute("""
CREATE TABLE IF NOT EXISTS STUDENTS (
    student_id INTEGER PRIMARY KEY,
    student_name TEXT NOT NULL,
    email TEXT UNIQUE,
    department_id INTEGER,
    FOREIGN KEY (department_id)
        REFERENCES DEPARTMENTS(department_id)
)
""")

# 3. COURSES
cursor.execute("""
CREATE TABLE IF NOT EXISTS COURSES (
    course_id INTEGER PRIMARY KEY,
    course_name TEXT NOT NULL,
    credits INTEGER,
    department_id INTEGER,
    FOREIGN KEY (department_id)
        REFERENCES DEPARTMENTS(department_id)
)
""")

# 4. ENROLLMENTS
cursor.execute("""
CREATE TABLE IF NOT EXISTS ENROLLMENTS (
    enrollment_id INTEGER PRIMARY KEY,
    student_id INTEGER,
    course_id INTEGER,
    enrollment_date TEXT,
    grade REAL,
    FOREIGN KEY (student_id)
        REFERENCES STUDENTS(student_id),
    FOREIGN KEY (course_id)
        REFERENCES COURSES(course_id),
    UNIQUE(student_id, course_id)
)
""")

# 5. INSTRUCTORS
cursor.execute("""
CREATE TABLE IF NOT EXISTS INSTRUCTORS (
    instructor_id INTEGER PRIMARY KEY,
    instructor_name TEXT NOT NULL,
    department_id INTEGER,
    FOREIGN KEY (department_id)
        REFERENCES DEPARTMENTS(department_id)
)
""")

# Insert sample departments
cursor.executemany("""
INSERT OR IGNORE INTO DEPARTMENTS
(department_id, department_name)
VALUES (?, ?)
""", [
    (1, "Information Technology"),
    (2, "Computer Science"),
    (3, "Electronics")
])

# Insert sample students
cursor.executemany("""
INSERT OR IGNORE INTO STUDENTS
(student_id, student_name, email, department_id)
VALUES (?, ?, ?, ?)
""", [
    (101, "Aarav", "aarav@example.com", 1),
    (102, "Priya", "priya@example.com", 1),
    (103, "Rahul", "rahul@example.com", 2),
    (104, "Sneha", "sneha@example.com", 3),
    (105, "Kiran", "kiran@example.com", 2)
])

# Insert sample courses
cursor.executemany("""
INSERT OR IGNORE INTO COURSES
(course_id, course_name, credits, department_id)
VALUES (?, ?, ?, ?)
""", [
    (201, "Python Programming", 4, 1),
    (202, "Database Management", 3, 1),
    (203, "Machine Learning", 4, 2),
    (204, "Computer Networks", 3, 2),
    (205, "Digital Electronics", 4, 3)
])

# Insert sample enrollments
cursor.executemany("""
INSERT OR IGNORE INTO ENROLLMENTS
(enrollment_id, student_id, course_id, enrollment_date, grade)
VALUES (?, ?, ?, ?, ?)
""", [
    (301, 101, 201, "2026-01-10", 92),
    (302, 101, 202, "2026-01-12", 85),
    (303, 102, 201, "2026-01-10", 88),
    (304, 103, 203, "2026-01-15", 95),
    (305, 103, 204, "2026-01-18", 78),
    (306, 104, 205, "2026-01-20", 89),
    (307, 105, 203, "2026-01-15", 91)
])

# Insert sample instructors
cursor.executemany("""
INSERT OR IGNORE INTO INSTRUCTORS
(instructor_id, instructor_name, department_id)
VALUES (?, ?, ?)
""", [
    (401, "Dr. Sharma", 1),
    (402, "Dr. Kumar", 2),
    (403, "Dr. Mehta", 3)
])

# Save changes
connection.commit()

# Display created tables
cursor.execute("""
SELECT name
FROM sqlite_master
WHERE type = 'table'
AND name NOT LIKE 'sqlite_%'
""")

print("Database created successfully!")
print("\nTables:")

for table in cursor.fetchall():
    print("-", table[0])

connection.close()

print("\nDatabase location:", DB_PATH)
