"""ATTENDR — Admin Portal"""
import streamlit as st
import pandas as pd
import sys, os, re, zipfile, io
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import database as db
from core.face_engine import generate_encoding_from_bytes
from views.components import (topbar, sidebar_nav, stat_card, section,
                               card_header, status_badge, DEPT_COLORS, DEPT_ICONS)


def extract_dept(roll):
    m = re.search(r'\d{2}([A-Z]{2,4})\d+', str(roll).strip().upper())
    return m.group(1) if m else 'UNKNOWN'


def extract_image_map(xlsx_bytes):
    import xml.etree.ElementTree as ET
    zf = zipfile.ZipFile(io.BytesIO(xlsx_bytes))
    rels_xml  = zf.read('xl/richData/_rels/richValueRel.xml.rels').decode()
    rels_root = ET.fromstring(rels_xml)
    r_ns = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    rid_to_img = {rel.get('Id'): rel.get('Target').split('/')[-1] for rel in rels_root}
    rvrel_xml  = zf.read('xl/richData/richValueRel.xml').decode()
    rvrel_root = ET.fromstring(rvrel_xml)
    ordered    = [rel.get(f'{{{r_ns}}}id') for rel in rvrel_root]
    idx_to_img = {i: rid_to_img[rid] for i,rid in enumerate(ordered) if rid in rid_to_img}
    sheet_xml  = zf.read('xl/worksheets/sheet1.xml').decode()
    sheet_root = ET.fromstring(sheet_xml)
    x_ns = {'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    row_to_meta = {}
    for row_el in sheet_root.findall('.//x:row', x_ns):
        rn = int(row_el.get('r'))
        for cell in row_el.findall('x:c', x_ns):
            vm = cell.get('vm')
            if vm:
                row_to_meta[rn] = int(vm)-1; break
    result = {}
    for excel_row, meta_idx in row_to_meta.items():
        student_idx = excel_row - 2
        img_file = idx_to_img.get(meta_idx)
        if img_file:
            path = f'xl/media/{img_file}'
            if path in zf.namelist():
                result[student_idx] = zf.read(path)
    return result


# ─── Pages ────────────────────────────────────────────────────────────────────

def page_dashboard():
    topbar("Admin Dashboard", "System-wide overview")
    stats = db.get_dept_stats()
    total = sum(s['total'] for s in stats)
    encoded = sum(s['encoded'] for s in stats)
    pending = len(db.get_leaves(status='pending'))
    users = db.get_all_users()

    c1,c2,c3,c4 = st.columns(4)
    with c1: stat_card("Total Students", total, "Across all departments", "#4f8eff")
    with c2: stat_card("Face Encoded", encoded, f"{round(encoded/total*100)}% coverage" if total else "0%", "#00e5a0")
    with c3: stat_card("Pending Leaves", pending, "Awaiting approval", "#ff6b6b")
    with c4: stat_card("System Users", len(users), f"Admin·Staff·Students", "#7c5cfc")

    st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)
    c1, c2 = st.columns(2)

    with c1:
        section("Department Breakdown")
        for s in stats:
            if s['total'] == 0: continue
            color = DEPT_COLORS.get(s['code'], '#4f8eff')
            icon  = DEPT_ICONS.get(s['code'], '🏫')
            pct   = round(s['encoded']/s['total']*100) if s['total'] else 0
            st.markdown(f"""
            <div style="background:#ffffff;border:1px solid rgba(0,0,0,0.06);
                        border-radius:12px;padding:14px 18px;margin-bottom:8px">
                <div style="display:flex;align-items:center;gap:12px;margin-bottom:8px">
                    <div style="width:34px;height:34px;background:{color}20;border-radius:9px;
                                display:flex;align-items:center;justify-content:center;font-size:16px">{icon}</div>
                    <div style="flex:1">
                        <div style="font-size:11px;font-weight:600;color:#1D1D1F">{s['name']}</div>
                        <div style="font-size:9px;color:#86868b">{s['code']} · {s['total']} students · {s['encoded']} encoded</div>
                    </div>
                    <div style="font-family:'Syne',sans-serif;font-weight:800;font-size:18px;color:{color}">{pct}%</div>
                </div>
                <div style="background:#f3f4f6;border-radius:4px;height:4px">
                    <div style="width:{pct}%;height:100%;background:{color};border-radius:4px"></div>
                </div>
            </div>
            """, unsafe_allow_html=True)

    with c2:
        section("Recent System Activity")
        conn = db.get_conn()
        recent_msgs = conn.execute("""
            SELECT m.message, m.timestamp, d.name as dept_name, u.display_name as sender 
            FROM messages m
            JOIN departments d ON d.code = m.dept_code
            JOIN users u ON u.id = m.sender_id
            ORDER BY m.timestamp DESC LIMIT 10
        """).fetchall()
        conn.close()
        
        if recent_msgs:
            activity_html = '<div style="max-height: 250px; overflow-y: auto; padding-right: 8px;">'
            for msg in recent_msgs:
                from datetime import datetime
                dt = datetime.strptime(msg['timestamp'], "%Y-%m-%d %H:%M:%S")
                time_str = dt.strftime("%b %d, %I:%M %p")
                
                activity_html += f"""
                <div style="background:#ffffff;border:1px solid rgba(0,0,0,0.06);
                            border-radius:12px;padding:12px 16px;margin-bottom:8px">
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px">
                        <div style="font-size:10px;font-weight:600;color:#0071e3">{msg['dept_name']}</div>
                        <div style="font-size:9px;color:#86868b">{time_str}</div>
                    </div>
                    <div style="font-size:12px;color:#1D1D1F;margin-bottom:4px;line-height:1.4">"{msg['message']}"</div>
                    <div style="font-size:10px;color:#86868b;font-weight:500">Sent by {msg['sender']}</div>
                </div>"""
            activity_html += '</div>'
            st.markdown(activity_html, unsafe_allow_html=True)
        else:
            st.info("No recent announcements or activity found.")

        section("At-Risk Students (<75%)")
        at_risk = db.get_at_risk_students(threshold_pct=75)[:10]
        if at_risk:
            for s in at_risk:
                color = '#ff3b30' if s['pct'] < 60 else '#ff9f0a'
                icon = DEPT_ICONS.get(s['dept_code'], '')
                
                col_info, col_btn = st.columns([4, 1])
                with col_info:
                    st.markdown(f"""
                    <div style="display:flex;align-items:center;gap:10px;padding:8px 0;">
                        <div style="font-size:16px;">{icon}</div>
                        <div style="flex:1">
                            <div style="font-size:13px;font-weight:600;color:#1D1D1F">{s['name']}</div>
                            <div style="font-size:11px;color:#86868b">{s['roll_number']} · {s['dept_code']}</div>
                        </div>
                        <div style="font-family:'Inter',sans-serif;font-weight:700;font-size:14px;color:{color}">{s['pct']}%</div>
                    </div>
                    """, unsafe_allow_html=True)
                with col_btn:
                    if st.button("View", key=f"view_{s['roll_number']}", use_container_width=True):
                        # From app.py global scope
                        import app
                        app.push_page('student_detail', {'roll': s['roll_number']})
                st.markdown("<div style='border-bottom:1px solid rgba(0,0,0,0.05)'></div>", unsafe_allow_html=True)
        else:
             st.info("No at-risk students right now. Great job!")


def page_onboard():
    topbar("Bulk Onboarding", "Upload Excel with embedded photos to enroll students")
    c1, c2 = st.columns(2)

    with c1:
        section("Upload Files")
        xlsx_file = st.file_uploader("Student Excel File (.xlsx)", type=['xlsx'],
                                     help="Your stud_data.xlsx with embedded student photos")

        if xlsx_file:
            st.success(f"✓ {xlsx_file.name} loaded ({xlsx_file.size//1024} KB)")

            if st.button(" Process & Enroll Students", type="primary", use_container_width=True):
                xlsx_bytes = xlsx_file.read()

                with c2:
                    section("Processing Pipeline")
                    steps = [
                        "📊 Parsing Excel rows",
                        "📁 Extracting embedded photos",
                        "🔍 Detecting faces in each photo",
                        "🧠 Generating 128-d face encodings",
                        "💾 Saving to database",
                    ]
                    bars    = [st.empty() for _ in steps]
                    result  = st.empty()

                    def update_step(i, status):
                        icons = {'wait':'○','run':'⏳','ok':'✅','err':'✗'}
                        colors = {'wait':'#525c7a','run':'#4f8eff','ok':'#00e5a0','err':'#ff6b6b'}
                        bars[i].markdown(f"""
                        <div style="display:flex;align-items:center;gap:10px;padding:9px 14px;
                                    border-radius:8px;border:1px solid rgba(0,0,0,0.06);
                                    background:#f3f4f6;margin-bottom:6px;font-size:11px;
                                    color:{colors[status]}">
                            {icons[status]}  {steps[i]}
                        </div>""", unsafe_allow_html=True)

                    for i in range(len(steps)): update_step(i, 'wait')

                    # Step 1
                    update_step(0, 'run')
                    import pandas as pd
                    df = pd.read_excel(io.BytesIO(xlsx_bytes))
                    df.columns = [c.strip().lower().replace(' ','_') for c in df.columns]
                    for col in list(df.columns):
                        if 'roll' in col and col != 'roll_number':
                            df.rename(columns={col:'roll_number'}, inplace=True)
                    df['roll_number'] = df['roll_number'].astype(str).str.strip()
                    df = df[df['roll_number'].str.match(r'^\d{2}[A-Z]')]
                    update_step(0, 'ok')

                    # Step 2
                    update_step(1, 'run')
                    image_map = extract_image_map(xlsx_bytes)
                    update_step(1, 'ok')

                    # Steps 3–5
                    update_step(2, 'run'); update_step(3, 'run'); update_step(4, 'run')
                    ok = no_photo = no_face = 0
                    prog = st.progress(0)

                    for idx, row in df.iterrows():
                        roll = str(row.get('roll_number','')).strip().upper()
                        name = str(row.get('name','')).strip()
                        if not roll or not name: continue
                        dept = extract_dept(roll)
                        img  = image_map.get(idx)
                        if img is None:
                            no_photo += 1
                            db.upsert_student(idx+1, name, roll, dept)
                        else:
                            enc = generate_encoding_from_bytes(img)
                            if enc:
                                ok += 1
                                db.upsert_student(idx+1, name, roll, dept, enc, img)
                            else:
                                no_face += 1
                                db.upsert_student(idx+1, name, roll, dept, None, img)
                        prog.progress(min((idx+1)/len(df), 1.0))

                    # Create student login accounts
                    import hashlib
                    students = db.get_students()
                    for s in students:
                        pw = hashlib.sha256("student123".encode()).hexdigest()
                        conn = db.get_conn()
                        conn.execute("INSERT OR IGNORE INTO users(username,password,role) VALUES(?,?,?)",
                                     (s['roll_number'], pw, 'student'))
                        conn.commit()
                        conn.close()

                    update_step(2,'ok'); update_step(3,'ok'); update_step(4,'ok')
                    result.success(f"✅ Done! {ok} enrolled with face encoding · {no_photo} no photo · {no_face} no face detected")


def page_departments():
    topbar("Departments", "All academic departments and course structure")
    stats = db.get_dept_stats()
    
    all_users = db.get_all_users()
    all_staff = [u for u in all_users if u['role'] == 'staff']

    for s in stats:
        if s['total'] == 0: continue
        color = DEPT_COLORS.get(s['code'], '#4f8eff')
        icon  = DEPT_ICONS.get(s['code'], '🏫')
        with st.expander(f"{icon} {s['code']} — {s['name']}  ·  {s['total']} students"):
            courses = db.get_courses(dept_code=s['code'])
            students = db.get_students(dept_code=s['code'])
            dept_staff = [u for u in all_staff if u.get('dept_code') == s['code']]
            
            c1, c2, c3 = st.columns([1.2, 1, 1])
            with c1:
                st.markdown("**Courses**")
                if courses:
                    courses_html = '<div style="max-height: 350px; overflow-y: auto; padding-right: 8px;">'
                    for c in courses:
                        courses_html += f"""
                        <div style="padding:8px 12px;background:#f3f4f6;border-radius:8px;
                                    margin-bottom:6px;border-left:3px solid {color}">
                            <div style="font-size:11px;color:#1D1D1F;font-weight:600">{c['course_code']} — {c['course_name']}</div>
                            <div style="font-size:9px;color:#86868b">{c.get('staff_name') or 'Unassigned'}</div>
                        </div>"""
                    courses_html += '</div>'
                    st.markdown(courses_html, unsafe_allow_html=True)
                else:
                    st.caption("No courses available.")
            with c2:
                st.markdown("**Staff**")
                if dept_staff:
                    staff_html = '<div style="max-height: 350px; overflow-y: auto; padding-right: 8px;">'
                    for stf in dept_staff:
                        staff_html += f"""
                        <div style="display:flex;align-items:center;gap:10px;padding:8px 0;
                                    border-bottom:1px solid rgba(0,0,0,0.03);font-size:11px">
                            <div style="width:24px;height:24px;background:{color}20;border-radius:6px;
                                        display:flex;align-items:center;justify-content:center;
                                        font-size:10px;font-weight:700;color:{color}">{stf['username'][0].upper()}</div>
                            <div>
                                <div style="color:#1D1D1F;font-weight:600;line-height:1.2">{stf.get('display_name') or stf['username']}</div>
                                <div style="color:#86868b;font-size:9px">{stf['username']}</div>
                            </div>
                        </div>"""
                    staff_html += '</div>'
                    st.markdown(staff_html, unsafe_allow_html=True)
                else:
                    st.caption("No staff assigned.")
            with c3:
                st.markdown("**Students**")
                if students:
                    students_html = '<div style="max-height: 350px; overflow-y: auto; padding-right: 8px;">'
                    for st_ in students:
                        enc_dot = "" if st_['face_encoding'] else ""
                        students_html += f"""
                        <div style="display:flex;align-items:center;gap:8px;padding:8px 0;
                                    border-bottom:1px solid rgba(0,0,0,0.03);font-size:11px">
                            <span>{enc_dot}</span>
                            <span style="color:#86868b;font-size:10px">{st_['roll_number']}</span>
                            <span style="color:#1D1D1F">{st_['name']}</span>
                        </div>"""
                    students_html += '</div>'
                    st.markdown(students_html, unsafe_allow_html=True)
                else:
                    st.caption("No students enrolled.")


def page_add_user():
    topbar("Manage Users & Mentors", "Create staff accounts and assign student mentors")
    
    # Initialize add-user form key counter
    if 'add_user_form_key' not in st.session_state:
        st.session_state.add_user_form_key = 0

    c1, c2 = st.columns([1,1.2])
    with c1:
        section("Create New Account")
        
        fk = st.session_state.add_user_form_key
        username     = st.text_input("Username / ID", placeholder="e.g. STAFF_BCE2", key=f'add_username_{fk}')
        display_name = st.text_input("Full Name", placeholder="Prof. Ravi Kumar", key=f'add_display_name_{fk}')
        dept         = st.selectbox("Department", ['BAD','BAE','BCE','BCS','BEE','BMC','—'], index=6, key=f'add_dept_{fk}')
        role         = st.selectbox("Role", ['staff','student','admin'], index=0, key=f'add_role_{fk}')
        password     = st.text_input("Password", type="password", value="staff123", key=f'add_password_{fk}')
        
        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
        if st.button("➕ Create Account", type="primary", use_container_width=True):
            if not username or not password:
                st.error("Username and password required.")
            else:
                ok = db.add_user(username.upper(), password, role,
                                 display_name, dept if dept != '—' else '')
                if ok: 
                    st.success(f"✅ Account created: {username.upper()}")
                    # Reset the form by bumping the key suffix
                    st.session_state.add_user_form_key += 1
                    import time
                    time.sleep(1)
                    st.rerun()
                else:  
                    st.error("Username already exists.")

    with c2:
        section("Existing Staff Accounts")
        users = [u for u in db.get_all_users() if u['role'] in ('staff','admin')]
        users_html = '<div style="max-height: 480px; overflow-y: auto; padding-right: 12px;">'
        for u in users:
            rc = '#4f8eff' if u['role']=='staff' else '#7c5cfc'
            users_html += f"""
            <div style="display:flex;align-items:center;gap:10px;padding:10px 14px;
                        border:1px solid rgba(0,0,0,0.06);border-radius:10px;margin-bottom:8px;
                        background:rgba(255,255,255,0.7);">
                <div style="width:30px;height:30px;background:{rc}20;border-radius:8px;
                            display:flex;align-items:center;justify-content:center;
                            font-size:12px;font-weight:700;color:{rc}">{u['username'][0]}</div>
                <div style="flex:1">
                    <div style="font-size:11px;color:#1D1D1F;font-weight:600;">{u['username']}</div>
                    <div style="font-size:9px;color:#86868b">{u.get('display_name') or ''} · {u.get('dept_code') or 'SYSTEM'}</div>
                </div>
                {status_badge(u['role'], u['role'])}
            </div>"""
        users_html += '</div>'
        st.markdown(users_html, unsafe_allow_html=True)

    st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)
    section("Mentor Assignment", "Map unassigned students to staff members")
    c3, c4 = st.columns([1,2])
    
    with c3:
        departments = [s['code'] for s in db.get_dept_stats()]
        selected_dept = st.selectbox("Select Department for Mapping", departments)
        
        staff_in_dept = [u for u in db.get_all_users() if u['role']=='staff' and u.get('dept_code') == selected_dept]
        if not staff_in_dept:
            st.warning(f"No staff accounts exist for {selected_dept}. Please create one above first.")
        else:
            staff_opts = {f"{u['username']} — {u.get('display_name')}": u['id'] for u in staff_in_dept}
            chosen_staff = st.selectbox("Assign to Staff Mentor", list(staff_opts.keys()))
            staff_id = staff_opts[chosen_staff]
            
            with c4:
                students = db.get_students(dept_code=selected_dept)
                unassigned = [s for s in students if not s.get('mentor_id')]
                
                if not unassigned:
                    st.success(f"All students in {selected_dept} have assigned mentors!")
                else:
                    st.info(f"{len(unassigned)} students in {selected_dept} lack a mentor.")
                    with st.form("mentor_assign_form"):
                        student_rolls = st.multiselect("Select Students", [s['roll_number'] for s in unassigned])
                        if st.form_submit_button("Mapping → Apply", type="primary"):
                            for r in student_rolls:
                                db.set_student_mentor(r, staff_id)
                            st.success(f"Assigned {len(student_rolls)} students to {chosen_staff.split(' — ')[0]} successfully!")
                            st.rerun()

    # ── Subject Assignment ──────────────────────────────────────────────────
    st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)
    section("Subject Assignment", "Assign one staff member per subject/course")

    all_users_list = db.get_all_users()
    sa_col1, sa_col2 = st.columns([1, 2])

    with sa_col1:
        dept_list = [s['code'] for s in db.get_dept_stats() if s['total'] > 0]
        sa_dept = st.selectbox("Department", dept_list, key="sa_dept")

    with sa_col2:
        sa_courses = db.get_courses(dept_code=sa_dept)
        sa_staff   = [u for u in all_users_list if u['role'] == 'staff' and u.get('dept_code') == sa_dept]

        if not sa_courses:
            st.info(f"No courses found for {sa_dept}.")
        elif not sa_staff:
            st.warning(f"No staff accounts for {sa_dept}. Create staff accounts first.")
        else:
            staff_map = {f"{u['username']} — {u.get('display_name', '')}": u['id'] for u in sa_staff}
            staff_map["— Unassigned —"] = None

            with st.form("subject_assign_form"):
                st.markdown(f"**Assign faculty to each {sa_dept} subject:**")
                assignments = {}
                for course in sa_courses:
                    current_staff_id = course.get('staff_id')
                    # Find current label
                    current_label = "— Unassigned —"
                    for label, sid in staff_map.items():
                        if sid == current_staff_id:
                            current_label = label
                            break

                    options = list(staff_map.keys())
                    default_idx = options.index(current_label) if current_label in options else 0

                    chosen = st.selectbox(
                        f"{course['course_code']} — {course['course_name']}",
                        options=options,
                        index=default_idx,
                        key=f"sa_course_{course['id']}"
                    )
                    assignments[course['id']] = staff_map[chosen]

                if st.form_submit_button("Save Subject Assignments", type="primary"):
                    for cid, sid in assignments.items():
                        db.assign_course_staff(cid, sid)
                    st.success("Subject assignments saved successfully!")
                    st.rerun()



def page_timetable():
    topbar("Timetable Manager", "Edit department schedules — changes reflect for all students & staff")
    from views.components import timetable_grid

    DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    time_slots = db.get_time_slots()

    stats = db.get_dept_stats()
    depts = [s['code'] for s in stats if s['total'] > 0]
    if not depts:
        st.info("No departments with students found.")
        return

    selected = st.selectbox("Select Department to Edit", depts,
                            format_func=lambda d: f"{DEPT_ICONS.get(d,'')} {d}")

    courses = db.get_courses(dept_code=selected)
    # Build option list: None = "— Free / Break —"
    course_opts   = {"— Free / Break —": None}
    course_opts.update({f"{c['course_code']} — {c['course_name']}": c['id'] for c in courses})
    opt_labels    = list(course_opts.keys())

    # Load existing timetable for quick lookup
    existing = db.get_timetable(selected)
    existing_map = {(e['day'], e['period']): e for e in existing}

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
    section("Edit Timetable", f"{selected} — click Save Timetable when done")

    st.markdown("""
    <style>
    div[data-testid="stHorizontalBlock"] > div[data-testid="column"] > div[data-testid="stVerticalBlock"] > div.element-container,
    div[data-testid="stHorizontalBlock"] > div[data-testid="column"] > div[data-testid="stVerticalBlock"] {
        gap: 0 !important;
        padding: 0 !important;
    }
    .tt-day-label {
        font-size: 11px; font-weight: 700; color: #1D1D1F;
        text-align: center; padding: 8px 4px 4px; text-transform: uppercase; letter-spacing: 0.5px;
    }
    .tt-period-label {
        font-size: 10px; font-weight: 600; color: #86868b;
        text-align: right; padding: 8px 8px 0; line-height: 1.3;
    }
    </style>
    """, unsafe_allow_html=True)

    # Build actual UI - using a form for batch save
    with st.form("timetable_edit_form"):
        selections = {}  # key: (day, period) → course_id

        # Header row: Day labels
        header_cols = st.columns([0.7] + [1]*5)
        header_cols[0].markdown("<div class='tt-period-label'>Period</div>", unsafe_allow_html=True)
        for i, day in enumerate(DAYS):
            header_cols[i+1].markdown(f"<div class='tt-day-label'>{day[:3]}</div>", unsafe_allow_html=True)

        # Period rows
        for slot in time_slots:
            p         = slot['period']
            s_time    = slot['start_time']
            e_time    = slot['end_time']
            is_break  = slot.get('is_break', False)
            brk_label = slot.get('label', 'BREAK')

            row_cols = st.columns([0.7] + [1]*5)

            # Period label column
            row_cols[0].markdown(
                f"<div class='tt-period-label'><b>P{p}</b><br>{s_time}<br><span style='color:#c7c7cc'>→{e_time}</span></div>",
                unsafe_allow_html=True
            )

            if is_break:
                # Breaks span all 5 day columns — show static label
                brk_color = '#ff6b6b' if 'LUNCH' in brk_label else '#ff9f43'
                for col in row_cols[1:]:
                    col.markdown(
                        f"<div style='text-align:center;padding:8px 4px;font-size:10px;"
                        f"font-weight:700;color:{brk_color};letter-spacing:0.5px'>{brk_label}</div>",
                        unsafe_allow_html=True
                    )
            else:
                # Editable slots
                for i, day in enumerate(DAYS):
                    ex = existing_map.get((day, p))
                    # Find current label
                    if ex and ex.get('course_id'):
                        current_label = next(
                            (lbl for lbl, cid in course_opts.items() if cid == ex['course_id']),
                            "— Free / Break —"
                        )
                    else:
                        current_label = "— Free / Break —"

                    default_idx = opt_labels.index(current_label) if current_label in opt_labels else 0
                    chosen = row_cols[i+1].selectbox(
                        label=f"P{p}_{day}",
                        options=opt_labels,
                        index=default_idx,
                        key=f"tt_{selected}_{day}_{p}",
                        label_visibility="collapsed"
                    )
                    selections[(day, p)] = course_opts[chosen]

        saved = st.form_submit_button("💾 Save Timetable", type="primary", use_container_width=True)

    if saved:
        count = 0
        for (day, p), course_id in selections.items():
            slot_meta = next(s for s in time_slots if s['period'] == p)
            db.upsert_timetable_slot(
                selected, day, p,
                slot_meta['start_time'], slot_meta['end_time'],
                course_id
            )
            count += 1
        st.success(f"✅ Timetable saved! {count} slot(s) updated for {selected}. Students and staff will see the new schedule immediately.")
        st.rerun()

    # Read-only visual preview below
    st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)
    section("Current Timetable Preview")
    slots = db.get_timetable(selected)
    if slots:
        timetable_grid(slots)
    else:
        st.info("No timetable configured yet — fill in the grid above and save.")


# ─── Entry ────────────────────────────────────────────────────────────────────
# Remove the show() loop entirely, relying on app.py router

def page_student_detail(props):
    roll = props.get('roll')
    if not roll:
        st.error("No student specified.")
        return
    
    st.markdown(f"<h2>Student Profile: {roll}</h2>", unsafe_allow_html=True)
    records = db.get_attendance_log(roll=roll)
    
    if records:
        df = pd.DataFrame(records)
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No attendance records for this student yet.")
