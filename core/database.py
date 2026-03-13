"""
ATTENDR — Database Module (SQLite)
"""
import sqlite3, json, os, hashlib
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'attendr.db')

def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn

def init_db():
    conn = get_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            username     TEXT UNIQUE NOT NULL,
            password     TEXT NOT NULL,
            role         TEXT NOT NULL CHECK(role IN ('admin','staff','student')),
            display_name TEXT,
            dept_code    TEXT
        );
        CREATE TABLE IF NOT EXISTS departments (
            code      TEXT PRIMARY KEY,
            name      TEXT NOT NULL,
            hod_name  TEXT
        );
        CREATE TABLE IF NOT EXISTS students (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            sno             INTEGER,
            name            TEXT NOT NULL,
            roll_number     TEXT UNIQUE NOT NULL,
            dept_code       TEXT,
            face_encoding   TEXT,
            mentor_id       INTEGER,
            profile_photo   BLOB,
            enrolled_on     TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS courses (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            course_code TEXT UNIQUE NOT NULL,
            course_name TEXT NOT NULL,
            dept_code   TEXT,
            semester    INTEGER,
            staff_id    INTEGER
        );
        CREATE TABLE IF NOT EXISTS timetable (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            dept_code   TEXT NOT NULL,
            day         TEXT NOT NULL,
            period      INTEGER NOT NULL,
            start_time  TEXT NOT NULL,
            end_time    TEXT NOT NULL,
            course_id   INTEGER,
            UNIQUE(dept_code, day, period)
        );
        CREATE TABLE IF NOT EXISTS attendance (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            student_roll    TEXT NOT NULL,
            course_id       INTEGER NOT NULL,
            date            TEXT NOT NULL,
            time_marked     TEXT,
            status          TEXT NOT NULL CHECK(status IN ('present','absent','excused')),
            marked_by       INTEGER,
            UNIQUE(student_roll, course_id, date)
        );
        CREATE TABLE IF NOT EXISTS leave_requests (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            student_roll    TEXT NOT NULL,
            from_date       TEXT NOT NULL,
            to_date         TEXT NOT NULL,
            reason          TEXT,
            leave_type      TEXT,
            status          TEXT DEFAULT 'pending',
            reviewed_by     INTEGER,
            reviewed_on     TEXT,
            submitted_on    TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS messages (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id    INTEGER NOT NULL,
            dept_code    TEXT NOT NULL,
            message      TEXT NOT NULL,
            timestamp    TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS message_reads (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            student_roll TEXT NOT NULL,
            message_id   INTEGER NOT NULL,
            UNIQUE(student_roll, message_id)
        );
    """)
    # Add columns if missing (for old DBs)
    for col in ['display_name TEXT', 'dept_code TEXT']:
        try:
            conn.execute(f"ALTER TABLE users ADD COLUMN {col}")
        except Exception:
            pass
            
    for col in ['mentor_id INTEGER', 'profile_photo BLOB']:
        try:
            conn.execute(f"ALTER TABLE students ADD COLUMN {col}")
        except Exception:
            pass
    # Add proof_file to leave_requests if missing
    try:
        conn.execute("ALTER TABLE leave_requests ADD COLUMN proof_file BLOB")
        conn.execute("ALTER TABLE leave_requests ADD COLUMN proof_filename TEXT")
    except Exception:
        pass
    # Seed departments
    conn.executemany("INSERT OR IGNORE INTO departments(code,name,hod_name) VALUES(?,?,?)", [
        ('BAD','AI & Data Science',       'Dr. Suresh Babu'),
        ('BAE','Aerospace Engineering',   'Dr. Ramesh Kumar'),
        ('BCE','Civil Engineering',       'Dr. Anitha Rao'),
        ('BCS','Computer Science',        'Dr. Meena Iyer'),
        ('BEE','Electrical Engineering',  'Dr. Priya Nair'),
        ('BMC','Mathematics & Computing', 'Dr. Vikram Singh'),
    ])
    # Seed admin
    pw = hashlib.sha256("admin123".encode()).hexdigest()
    conn.execute("INSERT OR IGNORE INTO users(username,password,role,display_name) VALUES(?,?,?,?)",
                 ('ADMIN001', pw, 'admin', 'Administrator'))
    conn.commit()
    conn.close()

# ── Auth ──────────────────────────────────────────────────────────────────────
def verify_user(username, password):
    pw = hashlib.sha256(password.encode()).hexdigest()
    conn = get_conn()
    row = conn.execute(
        "SELECT id, username, password, role, "
        "COALESCE(display_name,'') as display_name, "
        "COALESCE(dept_code,'') as dept_code "
        "FROM users WHERE username=? AND password=?",
        (username, pw)
    ).fetchone()
    conn.close()
    if not row:
        return None
    return {
        'id':           row[0],
        'username':     row[1],
        'password':     row[2],
        'role':         row[3],
        'display_name': row[4],
        'dept_code':    row[5],
    }

def add_user(username, password, role, display_name='', dept_code=''):
    pw = hashlib.sha256(password.encode()).hexdigest()
    conn = get_conn()
    try:
        conn.execute("INSERT OR IGNORE INTO users(username,password,role,display_name,dept_code) VALUES(?,?,?,?,?)",
                     (username, pw, role, display_name, dept_code))
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()

def change_password(user_id, old_password, new_password):
    """Verify old password then update to new one. Returns True on success."""
    old_pw = hashlib.sha256(old_password.encode()).hexdigest()
    new_pw = hashlib.sha256(new_password.encode()).hexdigest()
    conn = get_conn()
    row = conn.execute("SELECT id FROM users WHERE id=? AND password=?", (user_id, old_pw)).fetchone()
    if not row:
        conn.close()
        return False
    conn.execute("UPDATE users SET password=? WHERE id=?", (new_pw, user_id))
    conn.commit()
    conn.close()
    return True

# ── Students ──────────────────────────────────────────────────────────────────
def get_students(dept_code=None):
    conn = get_conn()
    if dept_code:
        rows = conn.execute("SELECT * FROM students WHERE dept_code=? ORDER BY roll_number", (dept_code,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM students ORDER BY dept_code, roll_number").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_student(roll):
    conn = get_conn()
    row = conn.execute("SELECT * FROM students WHERE roll_number=?", (roll,)).fetchone()
    conn.close()
    return dict(row) if row else None

def set_student_mentor(roll_number, staff_id):
    conn = get_conn()
    conn.execute("UPDATE students SET mentor_id=? WHERE roll_number=?", (staff_id, roll_number))
    conn.commit()
    conn.close()

def get_mentees(staff_id):
    conn = get_conn()
    rows = conn.execute("SELECT * FROM students WHERE mentor_id=? ORDER BY name", (staff_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_encodings(dept_code=None):
    conn = get_conn()
    q = "SELECT roll_number,name,face_encoding FROM students WHERE face_encoding IS NOT NULL"
    rows = conn.execute(q + (" AND dept_code=?" if dept_code else ""),
                        (dept_code,) if dept_code else ()).fetchall()
    conn.close()
    return [(r['roll_number'], r['name'], json.loads(r['face_encoding'])) for r in rows]

def upsert_student(sno, name, roll, dept, encoding=None, profile_photo=None):
    conn = get_conn()
    enc_json = json.dumps(encoding) if encoding else None
    conn.execute("""INSERT INTO students(sno,name,roll_number,dept_code,face_encoding,profile_photo) VALUES(?,?,?,?,?,?)
        ON CONFLICT(roll_number) DO UPDATE SET name=excluded.name,dept_code=excluded.dept_code,
        face_encoding=COALESCE(excluded.face_encoding,face_encoding),
        profile_photo=COALESCE(excluded.profile_photo,profile_photo)""",
        (sno, name, roll, dept, enc_json, profile_photo))
    conn.commit()
    conn.close()

# ── Courses ───────────────────────────────────────────────────────────────────
def get_courses(dept_code=None, staff_id=None):
    conn = get_conn()
    q = "SELECT c.*, u.display_name as staff_name FROM courses c LEFT JOIN users u ON u.id=c.staff_id WHERE 1=1"
    params = []
    if dept_code: q += " AND c.dept_code=?"; params.append(dept_code)
    if staff_id:  q += " AND c.staff_id=?";  params.append(staff_id)
    rows = conn.execute(q + " ORDER BY c.course_code", params).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_course(course_id):
    conn = get_conn()
    row = conn.execute("SELECT * FROM courses WHERE id=?", (course_id,)).fetchone()
    conn.close()
    return dict(row) if row else None

def assign_course_staff(course_id, staff_id):
    """Assign a staff member to a course (1:1 mapping)."""
    conn = get_conn()
    conn.execute("UPDATE courses SET staff_id=? WHERE id=?", (staff_id, course_id))
    conn.commit()
    conn.close()

# ── Timetable ─────────────────────────────────────────────────────────────────
def get_timetable(dept_code):
    conn = get_conn()
    rows = conn.execute("""
        SELECT t.*, c.course_code, c.course_name, u.display_name as staff_name
        FROM timetable t
        LEFT JOIN courses c ON c.id = t.course_id
        LEFT JOIN users u ON u.id = c.staff_id
        WHERE t.dept_code=?
        ORDER BY t.day, t.period
    """, (dept_code,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_todays_classes(dept_code):
    from datetime import date
    day_name = date.today().strftime('%A')
    return [t for t in get_timetable(dept_code) if t['day'] == day_name]

def get_time_slots():
    """Returns the fixed daily period schedule: period number, start_time, end_time, and whether it's a break."""
    return [
        {'period': 1,  'start_time': '08:45', 'end_time': '09:35', 'is_break': False},
        {'period': 2,  'start_time': '09:35', 'end_time': '10:25', 'is_break': False},
        {'period': 3,  'start_time': '10:25', 'end_time': '10:45', 'is_break': True,  'label': 'SHORT BREAK'},
        {'period': 4,  'start_time': '10:45', 'end_time': '11:35', 'is_break': False},
        {'period': 5,  'start_time': '11:35', 'end_time': '12:25', 'is_break': False},
        {'period': 6,  'start_time': '12:25', 'end_time': '13:15', 'is_break': False},
        {'period': 7,  'start_time': '13:15', 'end_time': '13:40', 'is_break': True,  'label': 'LUNCH BREAK'},
        {'period': 8,  'start_time': '13:40', 'end_time': '14:30', 'is_break': False},
        {'period': 9,  'start_time': '14:30', 'end_time': '15:20', 'is_break': False},
    ]

def upsert_timetable_slot(dept_code, day, period, start_time, end_time, course_id):
    """Insert or replace a single timetable slot. course_id=None clears the slot."""
    conn = get_conn()
    conn.execute("""
        INSERT INTO timetable(dept_code, day, period, start_time, end_time, course_id)
        VALUES(?,?,?,?,?,?)
        ON CONFLICT(dept_code, day, period) DO UPDATE SET
            start_time=excluded.start_time,
            end_time=excluded.end_time,
            course_id=excluded.course_id
    """, (dept_code, day, period, start_time, end_time, course_id))
    conn.commit()
    conn.close()

def get_timetable_for_staff(staff_id):
    """Returns timetable slots only for periods where this staff member's courses are assigned."""
    conn = get_conn()
    rows = conn.execute("""
        SELECT t.*, c.course_code, c.course_name, u.display_name as staff_name
        FROM timetable t
        JOIN courses c ON c.id = t.course_id
        JOIN users u ON u.id = c.staff_id
        WHERE c.staff_id = ?
        ORDER BY t.day, t.period
    """, (staff_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

# ── Attendance ────────────────────────────────────────────────────────────────
def mark_attendance(records, course_id, date_str, marked_by=None):
    conn = get_conn()
    now = datetime.now().strftime('%H:%M:%S')
    for rec in records:
        conn.execute("""INSERT INTO attendance(student_roll,course_id,date,time_marked,status,marked_by)
            VALUES(?,?,?,?,?,?) ON CONFLICT(student_roll,course_id,date) DO UPDATE SET
            status=excluded.status,time_marked=excluded.time_marked""",
            (rec['roll'], course_id, date_str, now, rec['status'], marked_by))
    conn.commit()
    conn.close()

def get_attendance_log(course_id=None, date_str=None, roll=None):
    conn = get_conn()
    q = """SELECT a.*, s.name, c.course_name, c.course_code
           FROM attendance a JOIN students s ON s.roll_number=a.student_roll
           JOIN courses c ON c.id=a.course_id WHERE 1=1"""
    params = []
    if course_id: q += " AND a.course_id=?"; params.append(course_id)
    if date_str:  q += " AND a.date=?";      params.append(date_str)
    if roll:      q += " AND a.student_roll=?"; params.append(roll)
    rows = conn.execute(q + " ORDER BY a.date DESC, a.student_roll", params).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_attendance_pct(roll):
    conn = get_conn()
    rows = conn.execute("""SELECT c.course_code, c.course_name,
        SUM(CASE WHEN a.status='present' THEN 1 ELSE 0 END) as present_count,
        COUNT(*) as total FROM attendance a JOIN courses c ON c.id=a.course_id
        WHERE a.student_roll=? GROUP BY a.course_id""", (roll,)).fetchall()
    conn.close()
    result = []
    for r in rows:
        pct = round(r['present_count']/r['total']*100, 1) if r['total'] else 0
        result.append({**dict(r), 'pct': pct})
    return result

def get_student_streak(roll):
    conn = get_conn()
    # Get distinct dates where attendance was marked, ordered descending
    rows = conn.execute("""SELECT DISTINCT date, 
        CASE WHEN SUM(CASE WHEN status='absent' THEN 1 ELSE 0 END) > 0 THEN 'absent'
        ELSE 'present' END as daily_status 
        FROM attendance WHERE student_roll=? GROUP BY date ORDER BY date DESC""", (roll,)).fetchall()
    conn.close()
    
    streak = 0
    for r in rows:
        if r['daily_status'] == 'present':
            streak += 1
        elif r['daily_status'] == 'absent':
            break # streak broken
    return streak

# ── Leaves ────────────────────────────────────────────────────────────────────
def submit_leave(roll, from_date, to_date, reason, leave_type, proof_file=None, proof_filename=None):
    conn = get_conn()
    conn.execute(
        "INSERT INTO leave_requests(student_roll,from_date,to_date,reason,leave_type,proof_file,proof_filename) VALUES(?,?,?,?,?,?,?)",
        (roll, from_date, to_date, reason, leave_type, proof_file, proof_filename)
    )
    conn.commit()
    conn.close()

def get_leaves(roll=None, dept_code=None, status=None, mentor_id=None):
    conn = get_conn()
    q = """SELECT l.id, l.student_roll, l.from_date, l.to_date, l.reason, l.leave_type,
                  l.status, l.reviewed_by, l.reviewed_on, l.submitted_on,
                  l.proof_filename,
                  CASE WHEN l.proof_file IS NOT NULL THEN 1 ELSE 0 END as has_proof,
                  s.name, s.dept_code
           FROM leave_requests l JOIN students s ON s.roll_number=l.student_roll WHERE 1=1"""
    params = []
    if roll:      q += " AND l.student_roll=?"; params.append(roll)
    if dept_code: q += " AND s.dept_code=?";    params.append(dept_code)
    if mentor_id: q += " AND s.mentor_id=?";    params.append(mentor_id)
    if status:    q += " AND l.status=?";        params.append(status)
    rows = conn.execute(q + " ORDER BY l.submitted_on DESC", params).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_leave_proof(leave_id):
    """Return (proof_file_bytes, proof_filename) for a given leave request ID."""
    conn = get_conn()
    row = conn.execute("SELECT proof_file, proof_filename FROM leave_requests WHERE id=?", (leave_id,)).fetchone()
    conn.close()
    if row and row['proof_file']:
        return bytes(row['proof_file']), row['proof_filename']
    return None, None

def get_indian_holidays(year=None):
    """Returns a dict of date_str -> holiday_name for Indian national/gazetted holidays."""
    from datetime import date as _date
    if year is None:
        year = _date.today().year

    # Core fixed-date national holidays (same every year)
    fixed = {
        f"{year}-01-01": "New Year's Day",
        f"{year}-01-14": "Makar Sankranti / Pongal",
        f"{year}-01-26": "Republic Day",
        f"{year}-04-14": "Dr. Ambedkar Jayanti",
        f"{year}-05-01": "Labour Day",
        f"{year}-08-15": "Independence Day",
        f"{year}-10-02": "Gandhi Jayanti",
        f"{year}-12-25": "Christmas Day",
    }

    # Lunar/variable holidays per year (accurate dates)
    variable_2025 = {
        "2025-01-29": "Eid al-Fitr",
        "2025-02-26": "Maha Shivaratri",
        "2025-03-14": "Holi",
        "2025-03-31": "Id-ul-Fitr (Ramzan)",
        "2025-04-06": "Ram Navami",
        "2025-04-10": "Mahavir Jayanti",
        "2025-04-18": "Good Friday",
        "2025-06-07": "Eid al-Adha (Bakrid)",
        "2025-07-06": "Muharram",
        "2025-08-16": "Raksha Bandhan",
        "2025-08-23": "Janmashtami",
        "2025-09-29": "Milad-un-Nabi",
        "2025-10-02": "Dussehra",
        "2025-10-20": "Diwali",
        "2025-11-05": "Guru Nanak Jayanti",
        "2025-11-15": "Tribal Pride Day / Birsa Munda Jayanti",
    }

    variable_2026 = {
        "2026-01-20": "Eid al-Fitr (approx)",
        "2026-02-15": "Maha Shivaratri",
        "2026-03-03": "Holi",
        "2026-04-02": "Good Friday",
        "2026-04-14": "Tamil New Year / Ambedkar Jayanti",
        "2026-05-27": "Eid al-Adha (approx)",
        "2026-08-09": "Janmashtami",
        "2026-10-08": "Dussehra (approx)",
        "2026-10-28": "Diwali (approx)",
        "2026-11-23": "Guru Nanak Jayanti",
    }

    variable = variable_2025 if year == 2025 else (variable_2026 if year == 2026 else {})
    merged = {**fixed, **variable}
    return dict(sorted(merged.items()))


def update_leave(leave_id, status, reviewer_id):
    conn = get_conn()
    conn.execute("UPDATE leave_requests SET status=?,reviewed_by=?,reviewed_on=datetime('now') WHERE id=?",
                 (status, reviewer_id, leave_id))
    conn.commit()
    conn.close()

# ── Messages ──────────────────────────────────────────────────────────────────
def push_message(sender_id, dept_code, message):
    conn = get_conn()
    conn.execute("INSERT INTO messages(sender_id, dept_code, message) VALUES(?,?,?)", (sender_id, dept_code, message))
    conn.commit()
    conn.close()

def get_messages(dept_code):
    conn = get_conn()
    rows = conn.execute("""
        SELECT m.*, u.display_name as sender_name 
        FROM messages m 
        JOIN users u ON u.id = m.sender_id 
        WHERE m.dept_code=? 
        ORDER BY m.timestamp DESC
    """, (dept_code,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_unread_messages(dept_code, roll):
    conn = get_conn()
    rows = conn.execute("""
        SELECT m.*, u.display_name as sender_name 
        FROM messages m 
        JOIN users u ON u.id = m.sender_id 
        WHERE m.dept_code=? 
        AND m.id NOT IN (SELECT message_id FROM message_reads WHERE student_roll=?)
        ORDER BY m.timestamp DESC
    """, (dept_code, roll)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def mark_message_read(roll, message_id):
    conn = get_conn()
    conn.execute("INSERT OR IGNORE INTO message_reads(student_roll, message_id) VALUES(?,?)", (roll, message_id))
    conn.commit()
    conn.close()

# ── Stats ─────────────────────────────────────────────────────────────────────
def get_dept_stats():
    conn = get_conn()
    rows = conn.execute("""SELECT d.code, d.name,
        COUNT(DISTINCT s.id) as total,
        SUM(CASE WHEN s.face_encoding IS NOT NULL THEN 1 ELSE 0 END) as encoded
        FROM departments d LEFT JOIN students s ON s.dept_code=d.code
        GROUP BY d.code""").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_at_risk_students(threshold_pct=75):
    """Returns students with overall attendance below threshold."""
    conn = get_conn()
    # For each student, calculate total present and total classes, then filter
    rows = conn.execute("""
        SELECT s.roll_number, s.name, s.dept_code,
            SUM(CASE WHEN a.status='present' THEN 1 ELSE 0 END) as present_count,
            COUNT(a.id) as total_classes
        FROM students s
        JOIN attendance a ON a.student_roll = s.roll_number
        GROUP BY s.roll_number
        HAVING total_classes > 0 AND (CAST(present_count AS FLOAT) / total_classes * 100) < ?
        ORDER BY (CAST(present_count AS FLOAT) / total_classes * 100) ASC
    """, (threshold_pct,)).fetchall()
    conn.close()
    
    result = []
    for r in rows:
        d = dict(r)
        d['pct'] = round(d['present_count'] / d['total_classes'] * 100, 1)
        result.append(d)
    return result

def get_all_users():
    conn = get_conn()
    rows = conn.execute("SELECT id,username,role,COALESCE(display_name,'') as display_name,COALESCE(dept_code,'') as dept_code FROM users ORDER BY role,username").fetchall()
    conn.close()
    return [dict(r) for r in rows]