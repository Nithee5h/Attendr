import sqlite3
import random
import hashlib
from datetime import date, timedelta
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "attendr.db")

def quick_hash(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def create_mock_data():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Get valid departments
    c.execute("SELECT code FROM departments")
    depts = [r[0] for r in c.fetchall()]
    if not depts:
        depts = ["BAD", "BAE", "BCE", "BCS", "BEE", "BMC"]

    slots = [
        (1, "08:30", "09:30", False),
        (2, "09:30", "10:30", False),
        (3, "10:30", "10:45", True), 
        (4, "10:45", "11:45", False),
        (5, "11:45", "12:45", False),
        (6, "12:45", "13:40", True),  # Lunch
        (7, "13:40", "14:40", False),
        (8, "14:40", "15:40", False),
        (9, "15:40", "16:40", False),
    ]
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]

    # Clear old data
    c.execute("DELETE FROM courses")
    c.execute("DELETE FROM timetable")
    c.execute("DELETE FROM attendance")
    c.execute("DELETE FROM leave_requests")
    # Carefully delete mock staff so we can regenerate them precisely (BAD01, etc)
    c.execute("DELETE FROM users WHERE role='staff'") 

    all_courses = []
    timetable_entries = []
    
    for dept in depts:
        # Create courses for this department
        dept_courses = [
            (f"{dept}101", "Core Subject I", dept, 1),
            (f"{dept}102", "Core Subject II", dept, 1),
            (f"{dept}103", "Laboratory I", dept, 1),
            (f"{dept}104", "Elective Foundation", dept, 1),
        ]
        all_courses.extend(dept_courses)

    c.executemany("INSERT INTO courses (course_code, course_name, dept_code, semester) VALUES (?, ?, ?, ?)", all_courses)
    
    # Map back the DB IDs
    c.execute("SELECT id, course_code, dept_code FROM courses")
    course_data = c.fetchall()
    
    for dept in depts:
        # For each department, generate Staff Data & Assign to Courses
        dept_course_ids = [row[0] for row in course_data if row[2] == dept]
        
        # We assign 1-2 subjects per staff. So we need at least 2 staff per dept.
        staff_assigned = {}
        for idx in range(1, 4): # Create 3 staff per dept: BAD01, BAD02, BAD03
            staff_uname = f"{dept}{idx:02}" # BAD01
            display_name = f"Prof. {staff_uname}"
            c.execute("INSERT INTO users (username, password, role, display_name, dept_code) VALUES (?, ?, 'staff', ?, ?)",
                      (staff_uname, quick_hash(staff_uname), display_name, dept))
            staff_assigned[staff_uname] = c.lastrowid
        
        staff_ids = list(staff_assigned.values())
        
        # Link Courses to Staff
        for cid in dept_course_ids:
            # Randomly assign 1 staff to teach this course
            sid = random.choice(staff_ids)
            c.execute("UPDATE courses SET staff_id=? WHERE id=?", (sid, cid))
            
        # Timetable generation for this department
        for day in days:
            for period, start, end, is_break in slots:
                if is_break:
                    # null course assignment for break
                    timetable_entries.append((dept, day, period, start, end, None))
                else:
                    assigned_c = random.choice(dept_course_ids)
                    timetable_entries.append((dept, day, period, start, end, assigned_c))

    c.executemany("INSERT INTO timetable (dept_code, day, period, start_time, end_time, course_id) VALUES (?, ?, ?, ?, ?, ?)", timetable_entries)

    # Re-Allocate Passwords for all users to ensure consistency across the board
    c.execute("SELECT username FROM users")
    users = c.fetchall()
    for (uname,) in users:
        pw_hash = quick_hash(uname)
        c.execute("UPDATE users SET password=? WHERE username=?", (pw_hash, uname))

    # Optional: Generate bulk random attendance for existing enrolled students 
    # to fix the dummy behavior mapping strictly to start_time
    c.execute("SELECT roll_number, dept_code FROM students")
    students = c.fetchall()
    today = date.today()
    
    attendance_entries = []
    for (roll, sdept) in students:
        for i in range(14):
            d = today - timedelta(days=i)
            if d.weekday() >= 5: continue
            day_str = d.strftime("%A")
            
            c.execute("SELECT course_id, start_time FROM timetable WHERE dept_code=? AND day=? AND course_id IS NOT NULL", (sdept, day_str))
            daily_courses = c.fetchall()
            
            for (cid, st_time) in daily_courses:
                status = "present" if random.random() < 0.85 else "absent"
                attendance_entries.append((roll, cid, d.strftime("%Y-%m-%d"), st_time, status, 1))
                
    c.executemany("INSERT OR IGNORE INTO attendance (student_roll, course_id, date, time_marked, status, marked_by) VALUES (?, ?, ?, ?, ?, ?)", attendance_entries)

    conn.commit()
    conn.close()
    print("Mock database populated successfully across all departments!")

if __name__ == "__main__":
    create_mock_data()
