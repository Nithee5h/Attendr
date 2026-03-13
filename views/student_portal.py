"""
ATTENDR — Student Portal
"""
import streamlit as st
import pandas as pd
from datetime import date, timedelta
from core import database as db
from views.components import topbar, stat_card, section, status_badge, progress_row, timetable_grid, DEPT_COLORS, DEPT_ICONS

def page_dashboard():
    user = st.session_state.user
    roll = user['username']
    student = db.get_student(roll)
    
    if not student:
        st.error(f"Student record not found for {roll}.")
        return

    dept = student.get('dept_code', '')
    color = DEPT_COLORS.get(dept, '#00e5a0')
    
    import base64
    b64_img = ""
    # Ensure raw binary is cast correctly
    raw_photo = student.get('profile_photo')
    if raw_photo:
        # Check if the sqlite backend returned memory view or bytes wrapper
        if not isinstance(raw_photo, bytes):
            raw_photo = bytes(raw_photo)
        b64_img = base64.b64encode(raw_photo).decode('utf-8')
    
    # Use the standardized topbar with the popover profile menu, matching Admin and Staff
    topbar(f"Welcome back, {student['name']}!", f"{roll} • {dept}")
    
    pcts = db.get_attendance_pct(roll)
    overall = round(sum(p['pct'] for p in pcts)/len(pcts), 1) if pcts else 0
    total_p = sum(p['present_count'] for p in pcts)
    total_t = sum(p['total'] for p in pcts)
    pending_leaves = db.get_leaves(roll=roll, status='pending')
    streak = db.get_student_streak(roll)

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        c = "#34c759" if overall >= 75 else ("#ff9f0a" if overall >= 60 else "#ff3b30")
        stat_card("Overall Attendance", f"{overall}%", 
                 "Good standing" if overall>=75 else "Below threshold", c)
    with col2:
        stat_card("Classes Present", str(total_p), f"out of {total_t} total", "#0071e3")
    with col3:
        stat_card("Attendance Streak", f"{streak} Days", "Consecutive days attended", "#ff9f0a")
    with col4:
        stat_card("Pending Leaves", str(len(pending_leaves)), "awaiting approval", "#5e5ce6")

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)
    
    # Threshold warning
    if overall < 75:
        st.markdown(f"""
        <div style="padding:16px 20px;background:#fff2f2;
                    border:1px solid rgba(255,59,48,0.3);border-radius:12px;margin-bottom:24px;
                    display:flex;align-items:center;gap:16px">
            <div>
                <div style="font-size:13px;color:#ff3b30;font-weight:700;margin-bottom:4px">
                    Attendance Below 75% Threshold
                </div>
                <div style="font-size:12px;color:#86868b">
                    You are currently at {overall}%. Students below 75% may be barred from semester exams.
                </div>
            </div>
        </div>""", unsafe_allow_html=True)

    colA, colB = st.columns([1.5, 1])
    
    with colA:
        section("Course Breakdown")
        if pcts:
            for p in pcts:
                progress_row(f"{p['course_code']} — {p['course_name']}", p['pct'])
        else:
            st.info("No course data available.")

    with colB:
        with st.container(border=True):
            section("Attendance Health")
            st.markdown("<div style='font-family:\"Inter\",sans-serif;font-size:12px;color:#86868b;margin-top:-12px;margin-bottom:16px;'>Target: 75% requirement</div>", unsafe_allow_html=True)
            
            if pcts:
                import math
                for p in pcts:
                    present = p['present_count']
                    total = p['total']
                    pct = p['pct']
                    course = p['course_code']
                    
                    if total == 0:
                        continue
                        
                    # Calculate safe skips or required classes
                    # Formula for safe skips: (present / 0.75) - total => floor
                    # Formula for required: (0.75*total - present) / 0.25 => ceil
                    
                    if pct >= 75.0:
                        safe_bunks = math.floor((present / 0.75) - total)
                        if safe_bunks > 0:
                            msg = f"Can safely miss {safe_bunks} class{'es' if safe_bunks>1 else ''}"
                            color = "#34c759"
                            bg = "rgba(52, 199, 89, 0.1)"
                        else:
                            msg = "At boundary (0 safe skips)"
                            color = "#ff9f0a"
                            bg = "rgba(255, 159, 10, 0.1)"
                    else:
                        req_classes = math.ceil((0.75 * total - present) / 0.25)
                        msg = f"Must attend next {req_classes} class{'es' if req_classes>1 else ''}"
                        color = "#ff3b30"
                        bg = "rgba(255, 59, 48, 0.1)"
                        
                    st.markdown(f"""
                    <div style="margin-bottom:12px;padding:10px;background:{bg};border-radius:10px;border:1px solid {color}30;">
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <span style="font-family:'Inter',sans-serif;font-size:13px;font-weight:700;color:#1D1D1F">{course}</span>
                            <span style="font-family:'Inter',sans-serif;font-size:12px;font-weight:800;color:{color}">{pct}%</span>
                        </div>
                        <div style="font-family:'Inter',sans-serif;font-size:11px;font-weight:600;color:{color};margin-top:4px;">
                            ↳ {msg}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("No attendance data to calculate health.")

    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
    
    # Split the remaining space for Announcements and Leaves to sit horizontally side-by-side
    sub_col1, sub_col2 = st.columns(2)
    
    with sub_col1:
        unread_msgs = db.get_unread_messages(dept, roll)
        if unread_msgs:
            with st.container(border=True):
                section("Unread Announcements")
                for m in unread_msgs:
                    st.markdown(f"""
                    <div style="padding:10px 0;border-bottom:1px solid rgba(0,0,0,0.05);">
                        <div style="display:flex;justify-content:space-between;margin-bottom:4px">
                            <span style="color:#0071e3;font-size:12px;font-weight:600;font-family:'Inter',sans-serif">{m['sender_name']}</span>
                            <span style="color:#86868b;font-size:10px;font-family:'Inter',sans-serif">{m['timestamp'][:16]}</span>
                        </div>
                        <div style="color:#1D1D1F;font-size:13px;line-height:1.5;margin-bottom:8px;font-family:'Inter',sans-serif">{m['message']}</div>
                    </div>
                    """, unsafe_allow_html=True)
                    if st.button("Mark as Read ✓", key=f"mark_read_{m['id']}", use_container_width=True):
                        db.mark_message_read(roll, m['id'])
                        st.rerun()
                        
    with sub_col2:
        recent_leaves = db.get_leaves(roll=roll)
        if recent_leaves:
            with st.container(border=True):
                section("Recent Leave Requests")
                for l in recent_leaves[:3]:  # Show top 3
                    status_colors = {'pending': 'warning', 'approved': 'success', 'rejected': 'danger'}
                    badge = status_badge(l['status'], status_colors.get(l['status'], 'info'))
                    
                    st.markdown(f"""
                    <div style="padding:10px 0;border-bottom:1px solid rgba(0,0,0,0.05);">
                        <div style="display:flex;justify-content:space-between;align-items:start;margin-bottom:4px">
                            <span style="font-family:'Inter',sans-serif;font-size:13px;font-weight:600;color:#1D1D1F">{l['leave_type']}</span>
                            {badge}
                        </div>
                        <div style="font-family:'Inter',sans-serif;font-size:11px;color:#86868b;">{l['from_date']} &rarr; {l['to_date']}</div>
                    </div>
                    """, unsafe_allow_html=True)


def page_calendar():
    user = st.session_state.user
    topbar("My Calendar", "View daily timetable & interactive history")
    
    roll = user['username']
    student = db.get_student(roll)
    dept = student.get('dept_code', '') if student else ''
    
    import calendar
    from datetime import date
    
    if 'cal_year' not in st.session_state:
        st.session_state.cal_year = date.today().year
        st.session_state.cal_month = date.today().month
        st.session_state.cal_day = date.today().day

    def prev_month():
        if st.session_state.cal_month == 1:
            st.session_state.cal_month = 12
            st.session_state.cal_year -= 1
        else:
            st.session_state.cal_month -= 1
            
    def next_month():
        if st.session_state.cal_month == 12:
            st.session_state.cal_month = 1
            st.session_state.cal_year += 1
        else:
            st.session_state.cal_month += 1

    # Inline CSS for professional calendar layout
    st.markdown("""
    <style>
    div[data-testid="stButton"] button {
        border-radius: 8px !important;
        border: 1px solid rgba(0,0,0,0.1) !important;
        background: transparent !important;
        color: #1D1D1F !important;
        padding: 4px 12px !important;
    }
    div[data-testid="stButton"] button:hover {
        background: rgba(0,0,0,0.03) !important;
        border: 1px solid rgba(0,0,0,0.1) !important;
        color: #0071e3 !important;
    }
    div[data-testid="stButton"] button[data-baseweb="button"] { 
        box-shadow: none !important; 
    }
    /* Highlight active day */
    div[data-testid="stButton"] button[kind="primary"] {
        background: #0071e3 !important;
        color: white !important;
        border: 1px solid #0071e3 !important;
    }
    div[data-testid="stButton"] button[kind="primary"]:hover {
        background: #0077ED !important;
    }
    </style>
    """, unsafe_allow_html=True)

    try:
        target_date = date(st.session_state.cal_year, st.session_state.cal_month, st.session_state.cal_day)
    except ValueError:
        target_date = date.today()
        
    day_str = target_date.strftime('%A')
    
    # ROW 1: CALENDAR WIDGET & SELECTED DAY DETAILS
    ca, cb = st.columns([1.2, 1])
    
    with ca:
        with st.container(border=True):
            # Interactive monthly picker grid
            c1, c2, c3 = st.columns([1, 4, 1])
            with c1: st.button("◀", on_click=prev_month, key='cal_prev', use_container_width=True)
            with c2: 
                month_name = calendar.month_name[st.session_state.cal_month]
                st.markdown(f"<div style='text-align:center;font-family:\"Inter\",sans-serif;font-weight:700;font-size:18px;line-height:2.2'>{month_name} {st.session_state.cal_year}</div>", unsafe_allow_html=True)
            with c3: st.button("▶", on_click=next_month, key='cal_next', use_container_width=True)
            
            st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
            
            # Load holidays for current calendar year
            holidays = db.get_indian_holidays(st.session_state.cal_year)
            
            days_of_week = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
            cols = st.columns(7)
            for i, dow_name in enumerate(days_of_week):
                cols[i].markdown(f"<div style='text-align:center;font-family:\"Inter\",sans-serif;font-size:11px;font-weight:600;color:#86868b;margin-bottom:8px'>{dow_name}</div>", unsafe_allow_html=True)
                
            # Add CSS for holiday badge and today badge styling
            st.markdown("""
            <style>
            .holiday-badge {
                text-align: center;
                font-size: 7.5px;
                font-weight: 800;
                color: #fff;
                background: linear-gradient(135deg, #ff7c00, #ff9f0a);
                border-radius: 4px;
                padding: 1px 3px;
                margin-top: -4px;
                line-height: 1.3;
                overflow: hidden;
                white-space: nowrap;
                text-overflow: ellipsis;
                max-width: 100%;
                box-sizing: border-box;
                letter-spacing: 0.2px;
            }
            .today-badge {
                text-align: center;
                font-size: 7px;
                font-weight: 900;
                color: #fff;
                background: linear-gradient(135deg, #0071e3, #34aadc);
                border-radius: 4px;
                padding: 1px 4px;
                margin-top: -4px;
                line-height: 1.4;
                letter-spacing: 0.5px;
                text-transform: uppercase;
            }
            </style>
            """, unsafe_allow_html=True)

            # Pre-compute today for highlighting
            _today = date.today()

            cal_grid = calendar.monthcalendar(st.session_state.cal_year, st.session_state.cal_month)
            for week in cal_grid:
                w_cols = st.columns(7)
                for i, day_val in enumerate(week):
                    if day_val != 0:
                        is_active = (day_val == st.session_state.cal_day)
                        btn_type = "primary" if is_active else "secondary"
                        # Check if this day is today or an Indian holiday
                        day_date_str = f"{st.session_state.cal_year}-{st.session_state.cal_month:02d}-{day_val:02d}"
                        holiday_name = holidays.get(day_date_str)
                        is_today = (
                            day_val == _today.day and
                            st.session_state.cal_month == _today.month and
                            st.session_state.cal_year == _today.year
                        )
                        if w_cols[i].button(str(day_val), use_container_width=True, key=f"cal_btn_{day_val}_{st.session_state.cal_month}", type=btn_type):
                            st.session_state.cal_day = day_val
                            st.rerun()
                        # Show TODAY badge (takes priority over holiday in badge row)
                        if is_today and not is_active:
                            w_cols[i].markdown(
                                "<div class='today-badge'>TODAY</div>",
                                unsafe_allow_html=True
                            )
                        elif holiday_name:
                            display_name = holiday_name[:13] + ("…" if len(holiday_name) > 13 else "")
                            w_cols[i].markdown(
                                f"<div class='holiday-badge' title='{holiday_name}'>{display_name}</div>",
                                unsafe_allow_html=True
                            )
                    else:
                        w_cols[i].markdown("<div style='height:38px;'></div>", unsafe_allow_html=True)

    with cb:
        with st.container(border=True):
            st.markdown(f"<div style='font-family:\"Inter\",sans-serif;font-size:16px;font-weight:600;color:#1D1D1F;margin-bottom:12px'>Timetable: {target_date.strftime('%b %d')} ({day_str})</div>", unsafe_allow_html=True)
            
            if dept:
                all_slots = db.get_timetable(dept)
                day_slots = [t for t in all_slots if t['day'] == day_str]
                
                if day_slots and day_str not in ['Saturday', 'Sunday']:
                    for slot in day_slots:
                        c_code = slot.get('course_code')
                        if not c_code:
                            # Break Rendering Logic matched to main grid
                            label = "BREAK"
                            color = "#ff9f43"
                            if "13:40" in slot["end_time"]:
                                label = "LUNCH BREAK"
                                color = "#ff6b6b"
                            elif "10:45" in slot["end_time"]:
                                label = "SHORT BREAK"

                            st.markdown(f"""
                            <div style="border-left:2px dashed {color};padding-left:12px;margin-bottom:10px">
                                <div style="color:#1D1D1F;font-family:'Inter',sans-serif;font-size:12px;font-weight:600">
                                    {slot['start_time'][:5]} - {slot['end_time'][:5]}
                                </div>
                                <div style="color:{color};font-family:'Inter',sans-serif;font-size:11px;font-weight:700;letter-spacing:1px;margin-top:2px;">{label}</div>
                            </div>
                            """, unsafe_allow_html=True)
                        else:
                            st.markdown(f"""
                            <div style="border-left:2px solid #0071e3;padding-left:12px;margin-bottom:10px">
                                <div style="color:#1D1D1F;font-family:'Inter',sans-serif;font-size:12px;font-weight:600">
                                    {slot['start_time'][:5]} - {slot['end_time'][:5]}
                                </div>
                                <div style="color:#86868b;font-family:'Inter',sans-serif;font-size:12px;margin-top:2px;">{c_code} — {slot.get('course_name','')}</div>
                            </div>
                            """, unsafe_allow_html=True)
                else:
                    st.info("No classes scheduled for this day.")
            else:
                st.info("Department info missing.")
                
        with st.container(border=True):
            st.markdown(f"<div style='font-family:\"Inter\",sans-serif;font-size:16px;font-weight:600;color:#1D1D1F;margin-bottom:12px'>Attendance: {target_date.strftime('%b %d')}</div>", unsafe_allow_html=True)
            logs = db.get_attendance_log(roll=roll, date_str=target_date.isoformat())
            
            if logs:
                for log in logs:
                    status = log['status'].lower()
                    badge_type = 'success' if status == 'present' else ('danger' if status == 'absent' else 'warning')
                    b_ui = status_badge(log['status'], badge_type)
                    st.markdown(f"""
                    <div style="display:flex;justify-content:space-between;align-items:center;padding:12px 0;border-bottom:1px solid rgba(0,0,0,0.05)">
                        <div>
                            <div style="font-family:'Inter',sans-serif;font-size:13px;font-weight:600;color:#1D1D1F">{log['course_name']}</div>
                            <div style="font-family:'Inter',sans-serif;font-size:11px;color:#86868b;margin-top:2px;">{log['course_code']} · {log['time_marked']}</div>
                        </div>
                        <div>{b_ui}</div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("No attendance recorded on this particular day.")

    # ROW 2: FULL WIDTH HISTORY
    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
    
    with st.container(border=True):
        section("Overall Attendance History (By Subject)")
        logs = db.get_attendance_log(roll=roll)
        
        if logs:
            # Group logs by subject
            grouped_logs = {}
            for log in logs:
                subject_key = f"{log['course_code']} — {log['course_name']}"
                if subject_key not in grouped_logs:
                    grouped_logs[subject_key] = []
                grouped_logs[subject_key].append(log)

            # Display an expander for each subject
            for subject, sub_logs in grouped_logs.items():
                # Sort descending by date (though likely already sorted from DB)
                sub_logs.sort(key=lambda x: f"{x['date']} {x['time_marked']}", reverse=True)
                
                # Calculate basic stats for the expander label
                present_count = sum(1 for sl in sub_logs if sl['status'].lower() == 'present')
                total_classes = len(sub_logs)
                
                with st.expander(f"📘 {subject}  ·  ({present_count}/{total_classes} Present)", expanded=False):
                    for idx, log in enumerate(sub_logs):
                        status = log['status'].lower()
                        if status == 'present':
                            badge = status_badge("Present", "success")
                        elif status == 'absent':
                            badge = status_badge("Absent", "danger")
                        else:
                            badge = status_badge("Excused", "warning")
                        
                        border_btm = 'border-bottom:1px solid rgba(0,0,0,0.05)' if idx < len(sub_logs)-1 else ''
                        
                        st.markdown(f"""
                        <div style="display:flex;align-items:center;padding:12px 0;{border_btm}">
                            <div style="width:48px;height:48px;background:#f5f5f7;border-radius:12px;
                                        display:flex;flex-direction:column;align-items:center;justify-content:center;
                                        margin-right:16px;border:1px solid rgba(0,0,0,0.04)">
                                <div style="font-family:'Inter',sans-serif;font-size:10px;font-weight:700;color:#86868b;text-transform:uppercase">{log['date'][-2:]}</div>
                                <div style="font-family:'Inter',sans-serif;font-size:9px;color:#a1a1a6">{log['date'][5:7]}</div>
                            </div>
                            <div style="flex:1">
                                <div style="font-family:'Inter',sans-serif;font-size:14px;font-weight:600;color:#1D1D1F">{log['time_marked']}</div>
                                <div style="font-family:'Inter',sans-serif;font-size:11px;color:#86868b;margin-top:2px;">Logged by Lecturer</div>
                            </div>
                            <div>{badge}</div>
                        </div>
                        """, unsafe_allow_html=True)
        else:
            st.info("No attendance records found.")

def page_apply_leave():
    user = st.session_state.user
    topbar("Apply Leave", "Submit a new leave request")
    
    if 'leave_reason' not in st.session_state:
        st.session_state.leave_reason = ""
        
    with st.form("apply_leave_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            from_date = st.date_input("From Date", min_value=date.today())
        with col2:
            to_date = st.date_input("To Date", min_value=date.today())
            
        leave_type = st.selectbox("Leave Type", ["General", "Medical", "Duty Leave", "Other"])
        reason = st.text_area("Reason for Leave", placeholder="Please provide details...")
        
        # Proof upload — mandatory for ALL leave types
        st.markdown("""
        <div style="margin-top:4px;margin-bottom:2px;font-size:13px;font-weight:600;color:#1D1D1F">
            Supporting Proof <span style="color:#ff3b30;font-weight:600;font-size:11px">(Required)</span>
        </div>
        """, unsafe_allow_html=True)
        proof_file = st.file_uploader(
            "Upload Proof Document",
            type=["pdf", "png", "jpg", "jpeg", "webp", "doc", "docx"],
            help="Upload a medical certificate, permission letter, or any supporting document.",
            label_visibility="collapsed"
        )
        
        st.markdown("<div style='height: 12px'></div>", unsafe_allow_html=True)
        submitted = st.form_submit_button("Submit Request →", type="primary", use_container_width=True)
        
        if submitted:
            if from_date > to_date:
                st.error("Invalid date range!")
            elif not reason.strip():
                st.error("Please provide a reason.")
            elif not proof_file:
                st.error("Please upload a supporting proof document to submit your leave request.")
            else:
                proof_bytes    = proof_file.read()         if proof_file else None
                proof_filename = proof_file.name           if proof_file else None
                db.submit_leave(
                    user['username'], str(from_date), str(to_date),
                    reason.strip(), leave_type,
                    proof_bytes, proof_filename
                )
                st.success("Leave request submitted successfully! Your mentor will review it shortly.")

def page_leave_status():
    user = st.session_state.user
    topbar("Leave Status", "Track your submitted requests")
    
    leaves = db.get_leaves(roll=user['username'])
    if leaves:
        for l in leaves:
            status_colors = {'pending': 'warning', 'approved': 'success', 'rejected': 'danger'}
            badge = status_badge(l['status'], status_colors.get(l['status'], 'info'))
            proof_badge = ''
            if l.get('has_proof'):
                fname = l.get('proof_filename') or 'proof'
                proof_badge = f'<span style="background:#e5f0fa;color:#0071e3;padding:3px 9px;border-radius:6px;font-size:10px;font-weight:600;margin-left:8px;">📎 {fname}</span>'
            
            st.markdown(f"""
            <div style="background:#ffffff;border:1px solid rgba(0,0,0,0.06);
                        border-radius:12px;padding:16px 20px;margin-bottom:12px;
                        box-shadow:0 4px 16px rgba(0,0,0,0.03)">
                <div style="display:flex;justify-content:space-between;align-items:start;margin-bottom:8px">
                    <div>
                        <div style="font-size:14px;font-weight:600;color:#1D1D1F">{l['leave_type']} Leave {proof_badge}</div>
                        <div style="font-size:11px;color:#86868b">📅 {l['from_date']} → {l['to_date']}</div>
                    </div>
                    {badge}
                </div>
                <div style="font-size:13px;color:#52525b;margin-top:8px;font-style:italic">"{l['reason']}"</div>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("You have no past or pending leave requests.")

def page_timetable():
    user = st.session_state.user
    roll = user['username']
    student = db.get_student(roll)
    topbar("My Timetable", "Weekly class schedule")
    
    if student and student.get('dept_code'):
        slots = db.get_timetable(student['dept_code'])
        if slots:
            timetable_grid(slots)
        else:
            st.info("No timetable configured for your department yet.")
    else:
        st.info("Department info missing.")


def page_announcements():
    user = st.session_state.user
    roll = user['username']
    student = db.get_student(roll)
    dept = student.get('dept_code', '') if student else ''
    
    topbar("Department Announcements", "Alerts and messages directly from your faculty")
    
    msgs = db.get_messages(dept)
    if msgs:
        for m in msgs:
            st.markdown(f"""
            <div style="background:#ffffff;border:1px solid rgba(0,0,0,0.06);border-radius:12px;padding:16px 20px;margin-bottom:12px;box-shadow:0 4px 12px rgba(0,0,0,0.02)">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
                    <div style="display:flex;align-items:center;gap:8px">
                        <div style="width:32px;height:32px;border-radius:50%;background:#0071e3;color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:12px">
                            {m['sender_name'][0] if m['sender_name'] else 'F'}
                        </div>
                        <div>
                            <div style="font-size:13px;font-weight:600;color:#1D1D1F">{m['sender_name']}</div>
                            <div style="font-size:10px;color:#86868b">{m['timestamp'][:16]}</div>
                        </div>
                    </div>
                    <div style="font-size:10px;color:#0071e3;background:rgba(0,113,227,0.08);padding:4px 8px;border-radius:6px;font-weight:600">
                        ANNOUNCEMENT
                    </div>
                </div>
                <div style="font-size:15px;color:#1D1D1F;line-height:1.6;margin-top:12px">{m['message']}</div>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("No announcements have been posted yet.")
