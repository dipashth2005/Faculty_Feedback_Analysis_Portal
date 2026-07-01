"""
database.py — Faculty Feedback Portal
SQLite database setup, schema creation, and seed data.
"""

import sqlite3
import hashlib
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "feedback.db")

# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────
def hash_password(plain: str) -> str:
    return hashlib.sha256(plain.encode()).hexdigest()

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row          # dict-like rows
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

# ─────────────────────────────────────────────
# Schema
# ─────────────────────────────────────────────
SCHEMA = """
CREATE TABLE IF NOT EXISTS programs (
    code      TEXT PRIMARY KEY,
    name      TEXT NOT NULL,
    sems      INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS students (
    id        TEXT PRIMARY KEY,
    name      TEXT NOT NULL,
    program   TEXT NOT NULL REFERENCES programs(code),
    dept      TEXT NOT NULL,
    password  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS faculty (
    id        TEXT PRIMARY KEY,
    name      TEXT NOT NULL,
    dept      TEXT NOT NULL,
    email     TEXT NOT NULL UNIQUE,
    password  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS courses (
    code      TEXT PRIMARY KEY,
    name      TEXT NOT NULL,
    program   TEXT NOT NULL REFERENCES programs(code),
    faculty_id TEXT NOT NULL REFERENCES faculty(id),
    sem       INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS feedback (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id    TEXT NOT NULL REFERENCES students(id),
    faculty_id    TEXT NOT NULL REFERENCES faculty(id),
    course_code   TEXT NOT NULL REFERENCES courses(code),
    teaching      INTEGER NOT NULL CHECK(teaching BETWEEN 1 AND 5),
    knowledge     INTEGER NOT NULL CHECK(knowledge BETWEEN 1 AND 5),
    communication INTEGER NOT NULL CHECK(communication BETWEEN 1 AND 5),
    punctuality   INTEGER NOT NULL CHECK(punctuality BETWEEN 1 AND 5),
    interaction   INTEGER NOT NULL CHECK(interaction BETWEEN 1 AND 5),
    comment       TEXT DEFAULT '',
    sem           INTEGER NOT NULL,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(student_id, course_code)     -- prevent duplicate feedback
);

CREATE TABLE IF NOT EXISTS admins (
    id        TEXT PRIMARY KEY,
    name      TEXT NOT NULL,
    password  TEXT NOT NULL
);
"""

# ─────────────────────────────────────────────
# Seed data
# ─────────────────────────────────────────────
PROGRAMS = [
    ("BCA",   "Bachelor of Computer Applications",      6),
    ("BSCCS", "B.Sc. Computer Science",                 6),
    ("BSCIT", "B.Sc. Information Technology",           6),
    ("MCA",   "Master of Computer Applications",        4),
    ("BTECH", "B.Tech Computer Science & Engineering",  8),
    ("MTECH", "M.Tech Computer Science",                4),
]

STUDENTS = [
    # (id, name, program, dept)
    ("H23001", "Navi Thakur",    "BCA",   "Computer Applications"),
    ("H23002", "Arshdeep",      "BCA",   "Computer Applications"),
    ("H22003", "Ravi Teja",       "BCA",   "Computer Applications"),
    ("H22004", "Sunita Yadav",    "BCA",   "Computer Applications"),
    ("H21005", "Preethi Das",     "BCA",   "Computer Applications"),
    ("H22006", "Rahul Mehta",     "BSCCS", "Computer Science"),
    ("H23007", "Kavya Reddy",     "BSCCS", "Computer Science"),
    ("H23008", "Sneha Joshi",     "BSCIT", "Information Technology"),
    ("H22009", "Aditya Pillai",   "BSCIT", "Information Technology"),
    ("H23010", "Vikram Rao",      "MCA",   "Computer Applications"),
    ("H22011", "Meghna Soni",     "MCA",   "Computer Applications"),
    ("H20012", "Anjali Singh",    "BTECH", "CSE"),
    ("H20013", "Rohan Kulkarni",  "BTECH", "CSE"),
    ("H21014", "Divya Menon",     "BTECH", "CSE"),
    ("H23015", "Nikhil Gupta",    "BTECH", "CSE"),
    ("H23016", "Deepa Krishnan",  "MTECH", "CSE"),
    ("H22017", "Siddharth Bose",  "MTECH", "CSE"),
]

FACULTY = [
    # (id, name, dept, email)
    ("FAC001", "Dr. Anita Verma",      "Computer Science",       "anita@university.edu"),
    ("FAC002", "Prof. Suresh Kumar",   "Computer Science",       "suresh@university.edu"),
    ("FAC003", "Dr. Meera Patel",      "Mathematics",            "meera@university.edu"),
    ("FAC004", "Prof. Rajiv Desai",    "Electronics & Hardware", "rajiv@university.edu"),
    ("FAC005", "Dr. Kavita Sharma",    "Information Technology", "kavita@university.edu"),
    ("FAC006", "Prof. Arun Mishra",    "Computer Applications",  "arun@university.edu"),
    ("FAC007", "Dr. Preethi Iyer",     "Computer Science",       "preethi@university.edu"),
    ("FAC008", "Prof. Sanjay Tiwari",  "Software Engineering",   "sanjay@university.edu"),
    ("FAC009", "Dr. Latha Nair",       "Data Science",           "latha@university.edu"),
    ("FAC010", "Prof. Harish Pandey",  "Networks & Security",    "harish@university.edu"),
]

COURSES = [
    # BCA
    ("BCA101","Fundamentals of Computers",       "BCA","FAC001",1),
    ("BCA102","Mathematics for Computing",        "BCA","FAC003",1),
    ("BCA103","Communication Skills",             "BCA","FAC008",1),
    ("BCA201","Programming in C",                 "BCA","FAC001",2),
    ("BCA202","Digital Electronics",              "BCA","FAC004",2),
    ("BCA203","Discrete Mathematics",             "BCA","FAC003",2),
    ("BCA301","Data Structures",                  "BCA","FAC001",3),
    ("BCA302","Database Management Systems",      "BCA","FAC002",3),
    ("BCA303","Object Oriented Programming",      "BCA","FAC008",3),
    ("BCA304","Numerical Methods",                "BCA","FAC003",3),
    ("BCA305","Computer Organisation",            "BCA","FAC009",3),
    ("BCA401","Operating Systems",                "BCA","FAC001",4),
    ("BCA402","Computer Networks",                "BCA","FAC002",4),
    ("BCA403","Java Programming",                 "BCA","FAC008",4),
    ("BCA501","Software Engineering",             "BCA","FAC006",5),
    ("BCA502","Web Technologies",                 "BCA","FAC008",5),
    ("BCA503","Python Programming",               "BCA","FAC009",5),
    ("BCA504","Information Security",             "BCA","FAC009",5),
    ("BCA601","Artificial Intelligence",          "BCA","FAC007",6),
    ("BCA602","Mobile Application Development",   "BCA","FAC008",6),
    ("BCA603","Project Work",                     "BCA","FAC001",6),
    # BSc CS
    ("BSCCS101","Programming in C",               "BSCCS","FAC001",1),
    ("BSCCS102","Mathematics I",                  "BSCCS","FAC003",1),
    ("BSCCS201","Data Structures",                "BSCCS","FAC001",2),
    ("BSCCS202","Statistics",                     "BSCCS","FAC003",2),
    ("BSCCS301","Operating Systems",              "BSCCS","FAC001",3),
    ("BSCCS302","Computer Networks",              "BSCCS","FAC002",3),
    ("BSCCS401","Database Systems",               "BSCCS","FAC001",4),
    ("BSCCS402","Discrete Mathematics",           "BSCCS","FAC003",4),
    ("BSCCS403","Internet Technologies",          "BSCCS","FAC005",4),
    ("BSCCS404","Machine Learning Basics",        "BSCCS","FAC009",4),
    ("BSCCS501","Software Engineering",           "BSCCS","FAC008",5),
    ("BSCCS502","Cloud Computing",                "BSCCS","FAC007",5),
    ("BSCCS601","Data Mining",                    "BSCCS","FAC009",6),
    ("BSCCS602","Project Work",                   "BSCCS","FAC001",6),
    # BSc IT
    ("BSCIT101","IT Fundamentals",                "BSCIT","FAC005",1),
    ("BSCIT102","Web Design Basics",              "BSCIT","FAC008",1),
    ("BSCIT201","Computer Hardware & Networking", "BSCIT","FAC004",2),
    ("BSCIT202","Database Administration",        "BSCIT","FAC005",2),
    ("BSCIT203","Python Scripting",               "BSCIT","FAC009",2),
    ("BSCIT301","Linux Administration",           "BSCIT","FAC004",3),
    ("BSCIT302","PHP & MySQL",                    "BSCIT","FAC008",3),
    ("BSCIT401","Cyber Security",                 "BSCIT","FAC005",4),
    ("BSCIT501","Cloud Services",                 "BSCIT","FAC007",5),
    ("BSCIT601","IT Project Management",          "BSCIT","FAC008",6),
    # MCA
    ("MCA101","Advanced Programming",             "MCA","FAC001",1),
    ("MCA102","Advanced DBMS",                    "MCA","FAC002",1),
    ("MCA103","Computer Architecture",            "MCA","FAC004",1),
    ("MCA201","Software Engineering",             "MCA","FAC005",2),
    ("MCA202","Advanced Java",                    "MCA","FAC006",2),
    ("MCA203","Data Warehousing & Mining",        "MCA","FAC008",2),
    ("MCA301","Machine Learning",                 "MCA","FAC009",3),
    ("MCA302","Network Security",                 "MCA","FAC010",3),
    ("MCA401","Dissertation",                     "MCA","FAC006",4),
    ("MCA402","Cloud Architecture",               "MCA","FAC007",4),
    # B.Tech
    ("BT101","Engineering Mathematics I",         "BTECH","FAC003",1),
    ("BT102","Engineering Physics",               "BTECH","FAC004",1),
    ("BT103","Programming in C",                  "BTECH","FAC001",1),
    ("BT201","Engineering Mathematics II",        "BTECH","FAC003",2),
    ("BT202","Digital Logic Design",              "BTECH","FAC004",2),
    ("BT203","Data Structures",                   "BTECH","FAC001",2),
    ("BT301","Algorithms",                        "BTECH","FAC001",3),
    ("BT302","Computer Organisation",             "BTECH","FAC004",3),
    ("BT303","OOP with Java",                     "BTECH","FAC008",3),
    ("BT401","Operating Systems",                 "BTECH","FAC001",4),
    ("BT402","Database Management Systems",       "BTECH","FAC002",4),
    ("BT403","Theory of Computation",             "BTECH","FAC007",4),
    ("BT501","Computer Networks",                 "BTECH","FAC002",5),
    ("BT502","Software Engineering",              "BTECH","FAC008",5),
    ("BT503","Artificial Intelligence",           "BTECH","FAC007",5),
    ("BT601","Machine Learning",                  "BTECH","FAC001",6),
    ("BT602","Distributed Systems",               "BTECH","FAC002",6),
    ("BT603","Embedded Systems",                  "BTECH","FAC004",6),
    ("BT604","Engineering Mathematics IV",        "BTECH","FAC003",6),
    ("BT605","Information Security",              "BTECH","FAC007",6),
    ("BT701","Deep Learning",                     "BTECH","FAC009",7),
    ("BT702","Cloud Computing",                   "BTECH","FAC007",7),
    ("BT703","Big Data Analytics",                "BTECH","FAC009",7),
    ("BT801","Natural Language Processing",       "BTECH","FAC002",8),
    ("BT802","Blockchain Technology",             "BTECH","FAC007",8),
    ("BT803","Major Project",                     "BTECH","FAC008",8),
    # M.Tech
    ("MT101","Advanced Algorithms",               "MTECH","FAC003",1),
    ("MT102","Research Methodology",              "MTECH","FAC006",1),
    ("MT103","Advanced Machine Learning",         "MTECH","FAC007",1),
    ("MT201","Deep Neural Networks",              "MTECH","FAC009",2),
    ("MT202","Distributed Computing",             "MTECH","FAC007",2),
    ("MT301","Thesis Phase I",                    "MTECH","FAC006",3),
    ("MT401","Thesis Phase II",                   "MTECH","FAC006",4),
]

# ─────────────────────────────────────────────
# Init DB
# ─────────────────────────────────────────────
def init_db(force: bool = False):
    """Create tables and seed data. Set force=True to drop and recreate."""
    if force and os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = get_connection()
    conn.executescript(SCHEMA)

    # Seed only if empty
    cur = conn.cursor()
    if cur.execute("SELECT COUNT(*) FROM programs").fetchone()[0] == 0:
        cur.executemany("INSERT OR IGNORE INTO programs VALUES (?,?,?)", PROGRAMS)

        student_pass = hash_password("pass123")
        cur.executemany(
            "INSERT OR IGNORE INTO students VALUES (?,?,?,?,?)",
            [(s[0], s[1], s[2], s[3], student_pass) for s in STUDENTS]
        )

        fac_pass = hash_password("fac123")
        cur.executemany(
            "INSERT OR IGNORE INTO faculty VALUES (?,?,?,?,?)",
            [(f[0], f[1], f[2], f[3], fac_pass) for f in FACULTY]
        )

        cur.executemany("INSERT OR IGNORE INTO courses VALUES (?,?,?,?,?)", COURSES)

        cur.execute(
            "INSERT OR IGNORE INTO admins VALUES (?,?,?)",
            ("admin", "System Administrator", hash_password("admin123"))
        )

        # Sample feedback
        sample_fb = [
            ("H21005","FAC006","BCA501",4,5,4,5,4,"Excellent teaching!",5),
            ("H21005","FAC008","BCA502",3,4,3,4,3,"Good but too fast",5),
            ("H22006","FAC001","BSCCS301",5,5,5,4,5,"Best professor!",3),
            ("H22006","FAC002","BSCCS302",4,4,3,5,4,"",3),
            ("H20012","FAC009","BT701",5,5,4,5,5,"Inspiring lectures",7),
            ("H20012","FAC007","BT702",4,4,4,4,4,"",7),
            ("H23010","FAC001","MCA101",4,5,4,4,5,"Very interactive",1),
        ]
        cur.executemany(
            """INSERT OR IGNORE INTO feedback
               (student_id,faculty_id,course_code,teaching,knowledge,
                communication,punctuality,interaction,comment,sem)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            sample_fb
        )

    conn.commit()
    conn.close()
    print(f"[DB] Initialized → {DB_PATH}")


if __name__ == "__main__":
    init_db(force=True)
    print("[DB] Database seeded successfully!")