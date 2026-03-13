"""
ATTENDR — Complete College Setup
Real departments, staff, subjects, and timetable based on actual student data.

Departments found in stud_data.xlsx:
  BAD  — AI & Data Science          (12 students)
  BAE  — Aerospace Engineering       (13 students)
  BCE  — Civil Engineering           (12 students)
  BCS  — Computer Science            (12 students)
  BEE  — Electrical Engineering      (10 students)
  BMC  — Mathematics & Computing     (11 students)

Run:
    python setup_college.py
"""

import sys, os, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core.database import init_db, get_conn, add_user

# ─────────────────────────────────────────────────────────────────────────────
# COLLEGE DATA
# ─────────────────────────────────────────────────────────────────────────────

DEPARTMENTS = [
    ('BAD', 'AI & Data Science',        'Dr. Suresh Babu'),
    ('BAE', 'Aerospace Engineering',     'Dr. Ramesh Kumar'),
    ('BCE', 'Civil Engineering',         'Dr. Anitha Rao'),
    ('BCS', 'Computer Science',          'Dr. Meena Iyer'),
    ('BEE', 'Electrical Engineering',    'Dr. Priya Nair'),
    ('BMC', 'Mathematics & Computing',   'Dr. Vikram Singh'),
]

STAFF = [
    # (username, password, role, display_name, dept)
    ('STAFF_BAD1', 'staff123', 'staff', 'Prof. Kavitha R',      'BAD'),
    ('STAFF_BAD2', 'staff123', 'staff', 'Prof. Arun Kumar S',   'BAD'),
    ('STAFF_BAE1', 'staff123', 'staff', 'Prof. Senthil M',      'BAE'),
    ('STAFF_BAE2', 'staff123', 'staff', 'Prof. Divya P',        'BAE'),
    ('STAFF_BCE1', 'staff123', 'staff', 'Prof. Rajesh T',       'BCE'),
    ('STAFF_BCS1', 'staff123', 'staff', 'Prof. Lakshmi V',      'BCS'),
    ('STAFF_BCS2', 'staff123', 'staff', 'Prof. Mohan G',        'BCS'),
    ('STAFF_BEE1', 'staff123', 'staff', 'Prof. Sathya K',       'BEE'),
    ('STAFF_BMC1', 'staff123', 'staff', 'Prof. Preethi N',      'BMC'),
]

# (course_code, course_name, dept_code, semester, staff_username)
COURSES = [
    # ── AI & Data Science (BAD) ───────────────────────────────────────
    ('BAD301', 'Machine Learning',              'BAD', 3, 'STAFF_BAD1'),
    ('BAD302', 'Deep Learning',                 'BAD', 3, 'STAFF_BAD1'),
    ('BAD303', 'Computer Vision',               'BAD', 3, 'STAFF_BAD2'),
    ('BAD304', 'Natural Language Processing',   'BAD', 3, 'STAFF_BAD2'),
    ('BAD305', 'Data Structures & Algorithms',  'BAD', 3, 'STAFF_BAD1'),
    ('BAD306', 'Big Data Analytics',            'BAD', 3, 'STAFF_BAD2'),

    # ── Aerospace Engineering (BAE) ───────────────────────────────────
    ('BAE301', 'Aerodynamics',                  'BAE', 3, 'STAFF_BAE1'),
    ('BAE302', 'Propulsion Systems',            'BAE', 3, 'STAFF_BAE1'),
    ('BAE303', 'Flight Mechanics',              'BAE', 3, 'STAFF_BAE2'),
    ('BAE304', 'Structural Analysis',           'BAE', 3, 'STAFF_BAE2'),
    ('BAE305', 'Avionics',                      'BAE', 3, 'STAFF_BAE1'),

    # ── Civil Engineering (BCE) ───────────────────────────────────────
    ('BCE301', 'Structural Engineering',        'BCE', 3, 'STAFF_BCE1'),
    ('BCE302', 'Soil Mechanics',                'BCE', 3, 'STAFF_BCE1'),
    ('BCE303', 'Fluid Mechanics',               'BCE', 3, 'STAFF_BCE1'),
    ('BCE304', 'Transportation Engineering',    'BCE', 3, 'STAFF_BCE1'),
    ('BCE305', 'Environmental Engineering',     'BCE', 3, 'STAFF_BCE1'),

    # ── Computer Science (BCS) ────────────────────────────────────────
    ('BCS301', 'Operating Systems',             'BCS', 3, 'STAFF_BCS1'),
    ('BCS302', 'Database Management Systems',   'BCS', 3, 'STAFF_BCS1'),
    ('BCS303', 'Computer Networks',             'BCS', 3, 'STAFF_BCS2'),
    ('BCS304', 'Software Engineering',          'BCS', 3, 'STAFF_BCS2'),
    ('BCS305', 'Web Technologies',              'BCS', 3, 'STAFF_BCS1'),
    ('BCS306', 'Cloud Computing',               'BCS', 3, 'STAFF_BCS2'),

    # ── Electrical Engineering (BEE) ──────────────────────────────────
    ('BEE301', 'Circuit Theory',                'BEE', 3, 'STAFF_BEE1'),
    ('BEE302', 'Power Systems',                 'BEE', 3, 'STAFF_BEE1'),
    ('BEE303', 'Control Systems',               'BEE', 3, 'STAFF_BEE1'),
    ('BEE304', 'Electrical Machines',           'BEE', 3, 'STAFF_BEE1'),
    ('BEE305', 'Power Electronics',             'BEE', 3, 'STAFF_BEE1'),

    # ── Mathematics & Computing (BMC) ─────────────────────────────────
    ('BMC301', 'Linear Algebra',                'BMC', 3, 'STAFF_BMC1'),
    ('BMC302', 'Probability & Statistics',      'BMC', 3, 'STAFF_BMC1'),
    ('BMC303', 'Numerical Methods',             'BMC', 3, 'STAFF_BMC1'),
    ('BMC304', 'Discrete Mathematics',          'BMC', 3, 'STAFF_BMC1'),
    ('BMC305', 'Optimization Techniques',       'BMC', 3, 'STAFF_BMC1'),
]

# Timetable: (dept, day, period, start_time, end_time, course_code)
# Monday=0, Tuesday=1, ... Saturday=5
TIMETABLE = [
    # ── BAD Timetable ──────────────────────────────────────────────────
    ('BAD', 'Monday',    1, '08:00', '09:00', 'BAD301'),
    ('BAD', 'Monday',    2, '09:00', '10:00', 'BAD302'),
    ('BAD', 'Monday',    3, '10:15', '11:15', 'BAD303'),
    ('BAD', 'Monday',    4, '11:15', '12:15', 'BAD304'),
    ('BAD', 'Tuesday',   1, '08:00', '09:00', 'BAD305'),
    ('BAD', 'Tuesday',   2, '09:00', '10:00', 'BAD306'),
    ('BAD', 'Tuesday',   3, '10:15', '11:15', 'BAD301'),
    ('BAD', 'Tuesday',   4, '11:15', '12:15', 'BAD302'),
    ('BAD', 'Wednesday', 1, '08:00', '09:00', 'BAD303'),
    ('BAD', 'Wednesday', 2, '09:00', '10:00', 'BAD304'),
    ('BAD', 'Wednesday', 3, '10:15', '11:15', 'BAD305'),
    ('BAD', 'Wednesday', 4, '11:15', '12:15', 'BAD306'),
    ('BAD', 'Thursday',  1, '08:00', '09:00', 'BAD301'),
    ('BAD', 'Thursday',  2, '09:00', '10:00', 'BAD303'),
    ('BAD', 'Thursday',  3, '10:15', '11:15', 'BAD302'),
    ('BAD', 'Thursday',  4, '11:15', '12:15', 'BAD305'),
    ('BAD', 'Friday',    1, '08:00', '09:00', 'BAD304'),
    ('BAD', 'Friday',    2, '09:00', '10:00', 'BAD306'),
    ('BAD', 'Friday',    3, '10:15', '11:15', 'BAD301'),
    ('BAD', 'Friday',    4, '11:15', '12:15', 'BAD302'),

    # ── BAE Timetable ──────────────────────────────────────────────────
    ('BAE', 'Monday',    1, '08:00', '09:00', 'BAE301'),
    ('BAE', 'Monday',    2, '09:00', '10:00', 'BAE302'),
    ('BAE', 'Monday',    3, '10:15', '11:15', 'BAE303'),
    ('BAE', 'Monday',    4, '11:15', '12:15', 'BAE304'),
    ('BAE', 'Tuesday',   1, '08:00', '09:00', 'BAE305'),
    ('BAE', 'Tuesday',   2, '09:00', '10:00', 'BAE301'),
    ('BAE', 'Tuesday',   3, '10:15', '11:15', 'BAE302'),
    ('BAE', 'Wednesday', 1, '08:00', '09:00', 'BAE303'),
    ('BAE', 'Wednesday', 2, '09:00', '10:00', 'BAE304'),
    ('BAE', 'Wednesday', 3, '10:15', '11:15', 'BAE305'),
    ('BAE', 'Thursday',  1, '08:00', '09:00', 'BAE301'),
    ('BAE', 'Thursday',  2, '09:00', '10:00', 'BAE302'),
    ('BAE', 'Thursday',  3, '10:15', '11:15', 'BAE303'),
    ('BAE', 'Friday',    1, '08:00', '09:00', 'BAE304'),
    ('BAE', 'Friday',    2, '09:00', '10:00', 'BAE305'),
    ('BAE', 'Friday',    3, '10:15', '11:15', 'BAE301'),

    # ── BCE Timetable ──────────────────────────────────────────────────
    ('BCE', 'Monday',    1, '08:00', '09:00', 'BCE301'),
    ('BCE', 'Monday',    2, '09:00', '10:00', 'BCE302'),
    ('BCE', 'Monday',    3, '10:15', '11:15', 'BCE303'),
    ('BCE', 'Tuesday',   1, '08:00', '09:00', 'BCE304'),
    ('BCE', 'Tuesday',   2, '09:00', '10:00', 'BCE305'),
    ('BCE', 'Tuesday',   3, '10:15', '11:15', 'BCE301'),
    ('BCE', 'Wednesday', 1, '08:00', '09:00', 'BCE302'),
    ('BCE', 'Wednesday', 2, '09:00', '10:00', 'BCE303'),
    ('BCE', 'Wednesday', 3, '10:15', '11:15', 'BCE304'),
    ('BCE', 'Thursday',  1, '08:00', '09:00', 'BCE305'),
    ('BCE', 'Thursday',  2, '09:00', '10:00', 'BCE301'),
    ('BCE', 'Thursday',  3, '10:15', '11:15', 'BCE302'),
    ('BCE', 'Friday',    1, '08:00', '09:00', 'BCE303'),
    ('BCE', 'Friday',    2, '09:00', '10:00', 'BCE304'),
    ('BCE', 'Friday',    3, '10:15', '11:15', 'BCE305'),

    # ── BCS Timetable ──────────────────────────────────────────────────
    ('BCS', 'Monday',    1, '08:00', '09:00', 'BCS301'),
    ('BCS', 'Monday',    2, '09:00', '10:00', 'BCS302'),
    ('BCS', 'Monday',    3, '10:15', '11:15', 'BCS303'),
    ('BCS', 'Monday',    4, '11:15', '12:15', 'BCS304'),
    ('BCS', 'Tuesday',   1, '08:00', '09:00', 'BCS305'),
    ('BCS', 'Tuesday',   2, '09:00', '10:00', 'BCS306'),
    ('BCS', 'Tuesday',   3, '10:15', '11:15', 'BCS301'),
    ('BCS', 'Wednesday', 1, '08:00', '09:00', 'BCS302'),
    ('BCS', 'Wednesday', 2, '09:00', '10:00', 'BCS303'),
    ('BCS', 'Wednesday', 3, '10:15', '11:15', 'BCS304'),
    ('BCS', 'Thursday',  1, '08:00', '09:00', 'BCS305'),
    ('BCS', 'Thursday',  2, '09:00', '10:00', 'BCS306'),
    ('BCS', 'Thursday',  3, '10:15', '11:15', 'BCS301'),
    ('BCS', 'Friday',    1, '08:00', '09:00', 'BCS302'),
    ('BCS', 'Friday',    2, '09:00', '10:00', 'BCS303'),
    ('BCS', 'Friday',    3, '10:15', '11:15', 'BCS304'),

    # ── BEE Timetable ──────────────────────────────────────────────────
    ('BEE', 'Monday',    1, '08:00', '09:00', 'BEE301'),
    ('BEE', 'Monday',    2, '09:00', '10:00', 'BEE302'),
    ('BEE', 'Monday',    3, '10:15', '11:15', 'BEE303'),
    ('BEE', 'Tuesday',   1, '08:00', '09:00', 'BEE304'),
    ('BEE', 'Tuesday',   2, '09:00', '10:00', 'BEE305'),
    ('BEE', 'Tuesday',   3, '10:15', '11:15', 'BEE301'),
    ('BEE', 'Wednesday', 1, '08:00', '09:00', 'BEE302'),
    ('BEE', 'Wednesday', 2, '09:00', '10:00', 'BEE303'),
    ('BEE', 'Wednesday', 3, '10:15', '11:15', 'BEE304'),
    ('BEE', 'Thursday',  1, '08:00', '09:00', 'BEE305'),
    ('BEE', 'Thursday',  2, '09:00', '10:00', 'BEE301'),
    ('BEE', 'Thursday',  3, '10:15', '11:15', 'BEE302'),
    ('BEE', 'Friday',    1, '08:00', '09:00', 'BEE303'),
    ('BEE', 'Friday',    2, '09:00', '10:00', 'BEE304'),
    ('BEE', 'Friday',    3, '10:15', '11:15', 'BEE305'),

    # ── BMC Timetable ──────────────────────────────────────────────────
    ('BMC', 'Monday',    1, '08:00', '09:00', 'BMC301'),
    ('BMC', 'Monday',    2, '09:00', '10:00', 'BMC302'),
    ('BMC', 'Monday',    3, '10:15', '11:15', 'BMC303'),
    ('BMC', 'Tuesday',   1, '08:00', '09:00', 'BMC304'),
    ('BMC', 'Tuesday',   2, '09:00', '10:00', 'BMC305'),
    ('BMC', 'Tuesday',   3, '10:15', '11:15', 'BMC301'),
    ('BMC', 'Wednesday', 1, '08:00', '09:00', 'BMC302'),
    ('BMC', 'Wednesday', 2, '09:00', '10:00', 'BMC303'),
    ('BMC', 'Wednesday', 3, '10:15', '11:15', 'BMC304'),
    ('BMC', 'Thursday',  1, '08:00', '09:00', 'BMC305'),
    ('BMC', 'Thursday',  2, '09:00', '10:00', 'BMC301'),
    ('BMC', 'Thursday',  3, '10:15', '11:15', 'BMC302'),
    ('BMC', 'Friday',    1, '08:00', '09:00', 'BMC303'),
    ('BMC', 'Friday',    2, '09:00', '10:00', 'BMC304'),
    ('BMC', 'Friday',    3, '10:15', '11:15', 'BMC305'),
]


# ─────────────────────────────────────────────────────────────────────────────
# SETUP
# ─────────────────────────────────────────────────────────────────────────────

def run():
    print("\n" + "═"*55)
    print("  ATTENDR — College Setup")
    print("═"*55)

    init_db()
    conn = get_conn()

    # ── 1. Departments ────────────────────────────────────────
    print("\n[1/6] Setting up departments...")
    conn.executemany(
        "INSERT OR REPLACE INTO departments(code, name, hod_name) VALUES(?,?,?)",
        DEPARTMENTS
    )
    conn.commit()
    print(f"  ✓ {len(DEPARTMENTS)} departments configured")

    # ── 2. Staff accounts ─────────────────────────────────────
    print("\n[2/6] Creating staff accounts...")
    # Add display_name column if not exists
    try:
        conn.execute("ALTER TABLE users ADD COLUMN display_name TEXT")
        conn.execute("ALTER TABLE users ADD COLUMN dept_code TEXT")
        conn.commit()
    except Exception:
        pass  # columns already exist

    staff_ids = {}
    for username, password, role, display_name, dept in STAFF:
        pw_hash = hashlib.sha256(password.encode()).hexdigest()
        try:
            conn.execute(
                "INSERT OR IGNORE INTO users(username, password, role, display_name, dept_code) VALUES(?,?,?,?,?)",
                (username, pw_hash, role, display_name, dept)
            )
            conn.commit()
        except Exception:
            conn.execute(
                "INSERT OR IGNORE INTO users(username, password, role) VALUES(?,?,?)",
                (username, pw_hash, role)
            )
            conn.commit()
        row = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
        staff_ids[username] = row['id']
        print(f"  ✓ {username:<15} {display_name:<28} ({dept})")

    # ── 3. Courses ────────────────────────────────────────────
    print("\n[3/6] Creating courses...")
    course_ids = {}
    for code, name, dept, sem, staff_user in COURSES:
        staff_id = staff_ids.get(staff_user)
        conn.execute("""
            INSERT OR IGNORE INTO courses(course_code, course_name, dept_code, semester, staff_id)
            VALUES(?,?,?,?,?)
        """, (code, name, dept, sem, staff_id))
        conn.commit()
        row = conn.execute("SELECT id FROM courses WHERE course_code=?", (code,)).fetchone()
        course_ids[code] = row['id']
        print(f"  ✓ {code}  {name:<40} [{dept}] → {staff_user}")

    # ── 4. Timetable ──────────────────────────────────────────
    print("\n[4/6] Building timetable...")
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS timetable (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                dept_code   TEXT NOT NULL,
                day         TEXT NOT NULL,
                period      INTEGER NOT NULL,
                start_time  TEXT NOT NULL,
                end_time    TEXT NOT NULL,
                course_id   INTEGER,
                FOREIGN KEY(course_id) REFERENCES courses(id),
                UNIQUE(dept_code, day, period)
            )
        """)
        conn.commit()
    except Exception:
        pass

    tt_inserted = 0
    for dept, day, period, start, end, course_code in TIMETABLE:
        course_id = course_ids.get(course_code)
        if course_id:
            conn.execute("""
                INSERT OR REPLACE INTO timetable(dept_code, day, period, start_time, end_time, course_id)
                VALUES(?,?,?,?,?,?)
            """, (dept, day, period, start, end, course_id))
            tt_inserted += 1
    conn.commit()
    print(f"  ✓ {tt_inserted} timetable slots created across 6 departments")

    # ── 5. Student login accounts ─────────────────────────────
    print("\n[5/6] Creating student login accounts...")
    students = conn.execute("SELECT roll_number FROM students").fetchall()
    created = 0
    for s in students:
        roll    = s['roll_number']
        pw_hash = hashlib.sha256("student123".encode()).hexdigest()
        try:
            conn.execute(
                "INSERT OR IGNORE INTO users(username, password, role) VALUES(?,?,?)",
                (roll, pw_hash, 'student')
            )
            created += 1
        except Exception:
            pass
    conn.commit()
    print(f"  ✓ {created} student login accounts created")

    # ── 6. Admin account ──────────────────────────────────────
    print("\n[6/6] Admin account...")
    pw_hash = hashlib.sha256("admin123".encode()).hexdigest()
    conn.execute("INSERT OR IGNORE INTO users(username, password, role) VALUES(?,?,?)",
                 ('ADMIN001', pw_hash, 'admin'))
    conn.commit()
    print("  ✓ ADMIN001 / admin123")

    conn.close()

    # ── Summary ───────────────────────────────────────────────
    print("\n" + "═"*55)
    print("  ✅  SETUP COMPLETE")
    print("═"*55)
    print(f"""
  Run the server:
      python app.py

  Open: http://localhost:5000

  ┌─────────────────────────────────────────────┐
  │  LOGIN CREDENTIALS                          │
  ├─────────────────────────────────────────────┤
  │  Admin   → ADMIN001       / admin123        │
  │                                             │
  │  Staff (BAD) → STAFF_BAD1 / staff123        │
  │  Staff (BAD) → STAFF_BAD2 / staff123        │
  │  Staff (BAE) → STAFF_BAE1 / staff123        │
  │  Staff (BAE) → STAFF_BAE2 / staff123        │
  │  Staff (BCE) → STAFF_BCE1 / staff123        │
  │  Staff (BCS) → STAFF_BCS1 / staff123        │
  │  Staff (BCS) → STAFF_BCS2 / staff123        │
  │  Staff (BEE) → STAFF_BEE1 / staff123        │
  │  Staff (BMC) → STAFF_BMC1 / staff123        │
  │                                             │
  │  Student → <roll_number>  / student123      │
  │  Example → 24BAD079       / student123      │
  │  Example → 24BAE013       / student123      │
  └─────────────────────────────────────────────┘

  TIMETABLE SUMMARY:
""")
    for dept, _, _, _, _ in DEPARTMENTS:
        slots = [t for t in TIMETABLE if t[0] == dept]
        print(f"  {dept}  →  {len(slots)} periods/week")
    print()


if __name__ == '__main__':
    run()
