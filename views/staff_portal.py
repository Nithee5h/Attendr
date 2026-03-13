"""ATTENDR — Staff Portal"""
import streamlit as st
import pandas as pd
import io
from datetime import date
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import database as db
from core.face_engine import identify_faces_in_frame, draw_boxes_on_frame
from views.components import (topbar, sidebar_nav, stat_card, section,
                               card_header, status_badge, progress_row, timetable_grid,
                               DEPT_COLORS, DEPT_ICONS)
try:
    import plotly.graph_objects as go
    _PLOTLY = True
except ImportError:
    _PLOTLY = False


# ─── Dashboard ────────────────────────────────────────────────────────────────
def page_dashboard():
    user = st.session_state.user
    dept = user.get('dept_code', '')
    topbar(f"Welcome, {user.get('display_name') or user['username']}",
           f"{DEPT_ICONS.get(dept,'')} {dept} Department · {date.today().strftime('%A, %d %b %Y')}")

    students = db.get_students(dept)
    my_courses   = db.get_courses(staff_id=user['id'])     # ONLY this staff's courses
    all_today_slots = db.get_timetable_for_staff(user['id'])  # ONLY assigned periods
    # Filter to today only
    from datetime import date as _date
    today_day = _date.today().strftime('%A')
    today_slots = [s for s in all_today_slots if s['day'] == today_day]
    pending_leaves = db.get_leaves(mentor_id=user['id'], status='pending')

    c1,c2,c3,c4 = st.columns(4)
    with c1: stat_card("My Students", len(students), f"{dept} department", DEPT_COLORS.get(dept,'#4f8eff'))
    with c2: stat_card("My Courses",  len(my_courses),  "Assigned subjects", "#7c5cfc")
    with c3: stat_card("Today's Classes", len(today_slots), date.today().strftime('%A'), "#00e5a0")
    with c4: stat_card("Pending Leaves",  len(pending_leaves), "Awaiting review", "#ff6b6b")

    c1, c2 = st.columns(2)

    with c1:
        section("Today's Schedule", date.today().strftime('%A'))
        if today_slots:
            for slot in today_slots:
                color = DEPT_COLORS.get(dept, '#4f8eff')
                st.markdown(f"""
                <div style="display:flex;align-items:center;gap:14px;padding:12px 16px;
                            background:#ffffff;border:1px solid rgba(0,0,0,0.06);
                            border-left:3px solid {color};border-radius:10px;margin-bottom:8px;">
                    <div style="flex:1">
                        <div style="font-size:12px;font-weight:600;color:#1D1D1F">{slot['course_name']}</div>
                        <div style="font-size:10px;color:#86868b">{slot['course_code']} · Period {slot['period']}</div>
                    </div>
                    <div style="text-align:right">
                        <div style="font-size:11px;color:{color}">{slot['start_time'][:5]}</div>
                        <div style="font-size:9px;color:#86868b">{slot['end_time'][:5]}</div>
                    </div>
                </div>""", unsafe_allow_html=True)
        else:
            st.info("No classes scheduled for today.")

    with c2:
        # ── Class Performance Overview – ALL students, fixed Y 0-100 ──────
        section("Class Performance Overview")
        if students:
            chart_data = []
            for s in students:
                pcts = db.get_attendance_pct(s['roll_number'])
                avg = round(sum(p['pct'] for p in pcts)/len(pcts), 1) if pcts else 0
                chart_data.append({'Student': s['name'].split()[-1], 'Attendance %': avg})

            if _PLOTLY:
                fig = go.Figure(go.Bar(
                    x=[d['Student'] for d in chart_data],
                    y=[d['Attendance %'] for d in chart_data],
                    marker_color=['#00e5a0' if d['Attendance %'] >= 75
                                  else ('#ff9f43' if d['Attendance %'] >= 60
                                  else '#ff6b6b') for d in chart_data],
                    text=[f"{d['Attendance %']}%" for d in chart_data],
                    textposition='outside',
                ))
                fig.add_hline(y=75, line_dash='dash', line_color='#ff3b30',
                              annotation_text='75% Min', annotation_position='right')
                fig.update_layout(
                    yaxis=dict(range=[0, 105], title='Attendance %',
                               gridcolor='rgba(0,0,0,0.05)', ticksuffix='%'),
                    xaxis=dict(title='', tickfont=dict(size=9)),
                    plot_bgcolor='white', paper_bgcolor='white',
                    margin=dict(t=10, b=30, l=40, r=10),
                    height=260, showlegend=False,
                    font=dict(family='Inter, sans-serif', size=10),
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.bar_chart(pd.DataFrame(chart_data), x='Student', y='Attendance %')
        else:
            st.info("No students found.")

        # ── Student Detail List – ALL students in scrollable container ────
        section("Student Detail List", f"{len(students)} students")
        rows_html = ""
        for s in students:
            pcts = db.get_attendance_pct(s['roll_number'])
            avg  = round(sum(p['pct'] for p in pcts)/len(pcts), 1) if pcts else 0
            color = '#00c875' if avg >= 75 else ('#ff9f43' if avg >= 60 else '#ff6b6b')
            initial = s['name'][0].upper()
            enc_color = '#00e5a0' if s['face_encoding'] else '#c7c7cc'
            rows_html += f"""
            <div style="display:flex;align-items:center;gap:10px;padding:8px 4px;
                        border-bottom:1px solid rgba(0,0,0,0.05)">
                <div style="width:30px;height:30px;border-radius:8px;background:#f5f5f7;
                            display:flex;align-items:center;justify-content:center;
                            font-weight:700;font-size:12px;color:#86868b;flex-shrink:0">{initial}</div>
                <div style="flex:1;min-width:0">
                    <div style="font-size:11px;font-weight:600;color:#1D1D1F;
                                white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{s['name']}</div>
                    <div style="font-size:9px;color:#86868b">{s['roll_number']}</div>
                </div>
                <div style="display:flex;align-items:center;gap:4px">
                    <div style="width:6px;height:6px;border-radius:50%;background:{enc_color}"></div>
                    <div style="font-weight:800;font-size:13px;color:{color};white-space:nowrap">{avg}%</div>
                </div>
            </div>"""
        st.markdown(
            f"<div style='max-height:320px;overflow-y:auto;padding-right:4px'>{rows_html}</div>",
            unsafe_allow_html=True
        )


# ─── Take Attendance ──────────────────────────────────────────────────────────
def page_take_attendance():
    user = st.session_state.user
    dept = user.get('dept_code', '')
    topbar("Take Attendance", "Browser camera · multi-face recognition per snapshot")

    # Init session tracking
    if 'att_counts'    not in st.session_state: st.session_state.att_counts    = {}
    if 'att_names'     not in st.session_state: st.session_state.att_names     = {}
    if 'att_course'    not in st.session_state: st.session_state.att_course    = None
    if 'att_checklist' not in st.session_state: st.session_state.att_checklist = []
    if 'att_phase'     not in st.session_state: st.session_state.att_phase     = 'select'

    c1, c2 = st.columns([1.2, 1])

    with c1:
        # ── Phase 1: Select course ─────────────────────────────────────────
        if st.session_state.att_phase == 'select':
            section("Step 1 — Select Class")
            courses = db.get_courses(staff_id=user['id'])  # ONLY this staff's courses
            if not courses:
                st.warning("No courses assigned to you. Ask admin to assign courses.")
                return

            course_opts = {f"{c['course_code']} — {c['course_name']}": c['id'] for c in courses}
            chosen = st.selectbox("Course", list(course_opts.keys()))
            course_id = course_opts[chosen]

            encodings = db.get_encodings(dept)
            st.markdown(f"""
            <div style="padding:10px 14px;background:rgba(0,113,227,0.07);
                        border:1px solid rgba(0,113,227,0.15);border-radius:8px;
                        font-size:11px;color:#0071e3;margin:12px 0">
                <strong>Ready:</strong> {len(encodings)} face encodings loaded for {dept} dept
            </div>""", unsafe_allow_html=True)

            if st.button("📸 Start Camera Session", type="primary", use_container_width=True):
                st.session_state.att_course    = course_id
                st.session_state.att_counts    = {}
                st.session_state.att_names     = {}
                st.session_state.att_checklist = []
                st.session_state.att_phase     = 'capture'
                st.rerun()

        # ── Phase 2: Browser camera capture ───────────────────────────────
        elif st.session_state.att_phase == 'capture':
            section("Step 2 — Camera Capture")
            st.markdown("""
            <div style="font-size:12px;color:#86868b;margin-bottom:12px;line-height:1.6">
                📷 Point camera at the class. Each snapshot detects <strong>multiple students at once</strong>.
                Take several photos to increase detection confidence. Press <strong>Done</strong> when finished.
            </div>""", unsafe_allow_html=True)

            dept_encodings = db.get_encodings(dept)
            if not dept_encodings:
                st.warning("No face encodings found for your department. Enroll students first.")
            else:
                img_file = st.camera_input(
                    "Take a snapshot of the class",
                    help="Allow camera access in your browser. Each photo is processed instantly."
                )

                if img_file is not None:
                    frame_bytes = img_file.getvalue()
                    detections  = identify_faces_in_frame(frame_bytes, dept_encodings)

                    # Accumulate detection counts across multiple snapshots
                    recognised = 0
                    for d in detections:
                        if d['roll']:
                            st.session_state.att_counts[d['roll']] = (
                                st.session_state.att_counts.get(d['roll'], 0) + 1
                            )
                            st.session_state.att_names[d['roll']] = d['name']
                            recognised += 1

                    if detections:
                        # Show annotated frame
                        annotated = draw_boxes_on_frame(frame_bytes, detections)
                        st.image(annotated, caption=f"Detected {len(detections)} face(s) · {recognised} recognised", use_container_width=True)
                    else:
                        st.info("No faces detected in this frame. Try again with better lighting.")

            col_a, col_b = st.columns(2)
            with col_a:
                if st.button("✅ Done — Review Checklist", type="primary", use_container_width=True):
                    all_students = db.get_students(dept)
                    MIN_DET = 1  # present if detected at least once
                    checklist = []
                    for s in all_students:
                        count  = st.session_state.att_counts.get(s['roll_number'], 0)
                        status = 'present' if count >= MIN_DET else 'absent'
                        checklist.append({'roll': s['roll_number'], 'name': s['name'],
                                          'count': count, 'status': status})
                    st.session_state.att_checklist = checklist
                    st.session_state.att_phase = 'review'
                    st.rerun()
            with col_b:
                if st.button("↩ Cancel", use_container_width=True):
                    st.session_state.att_phase = 'select'
                    st.rerun()

        # ── Phase 3: Review & submit ───────────────────────────────────────
        elif st.session_state.att_phase == 'review':
            section("Step 3 — Review & Submit")
            checklist = st.session_state.att_checklist
            present_count = sum(1 for c in checklist if c['status'] == 'present')
            absent_count  = len(checklist) - present_count

            ca, cb = st.columns(2)
            with ca:
                st.markdown(f"""<div style="text-align:center;padding:12px;background:rgba(52,199,89,0.08);
                    border:1px solid rgba(52,199,89,0.2);border-radius:10px">
                    <div style="font-size:28px;font-weight:800;color:#34c759">{present_count}</div>
                    <div style="font-size:9px;color:#86868b;letter-spacing:1px">PRESENT</div></div>""",
                    unsafe_allow_html=True)
            with cb:
                st.markdown(f"""<div style="text-align:center;padding:12px;background:#fff2f2;
                    border:1px solid rgba(255,59,48,0.2);border-radius:10px">
                    <div style="font-size:28px;font-weight:800;color:#ff3b30">{absent_count}</div>
                    <div style="font-size:9px;color:#86868b;letter-spacing:1px">ABSENT</div></div>""",
                    unsafe_allow_html=True)

            st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
            st.markdown("**Manually correct if needed:**")
            for i, item in enumerate(checklist):
                col_name, col_count, col_toggle = st.columns([3, 1, 1])
                with col_name:
                    color = '#34c759' if item['status'] == 'present' else '#ff3b30'
                    st.markdown(f"""
                    <div style="padding:6px 0;border-bottom:1px solid rgba(0,0,0,0.03)">
                        <div style="font-size:11px;color:#1D1D1F">{item['name']}</div>
                        <div style="font-size:9px;color:#86868b">{item['roll']}</div>
                    </div>""", unsafe_allow_html=True)
                with col_count:
                    st.markdown(f"<div style='font-size:10px;color:#86868b;padding-top:8px'>×{item['count']}</div>",
                                unsafe_allow_html=True)
                with col_toggle:
                    label = '✓ P' if item['status'] == 'present' else '✗ A'
                    if st.button(label, key=f"toggle_{i}"):
                        new_status = 'absent' if item['status'] == 'present' else 'present'
                        st.session_state.att_checklist[i]['status'] = new_status
                        st.rerun()

            st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
            col_sub, col_notify, col_back = st.columns(3)
            with col_sub:
                if st.button("💾 Submit to Database", type="primary", use_container_width=True):
                    records = [{'roll': c['roll'], 'status': c['status']} for c in checklist]
                    db.mark_attendance(records, st.session_state.att_course,
                                       date.today().isoformat(), user['id'])
                    st.success(f"✅ Attendance submitted! {present_count} present, {absent_count} absent.")
                    st.session_state.att_phase = 'select'
                    st.balloons()
                    st.rerun()
            with col_notify:
                if st.button("📧 Notify Parents", use_container_width=True):
                    absentees = [c['roll'] for c in checklist if c['status'] == 'absent']
                    if absentees:
                        st.success(f"Mock: Notified parents of {len(absentees)} absent students.")
                    else:
                        st.info("No absentees to notify!")
            with col_back:
                if st.button("↩ Back to Camera", use_container_width=True):
                    st.session_state.att_phase = 'capture'
                    st.rerun()

    # Right column: cumulative detection summary
    with c2:
        if st.session_state.att_phase == 'capture':
            section("Recognition Summary")
            counts = st.session_state.att_counts
            if counts:
                st.caption(f"{len(counts)} student(s) detected across all snapshots")
                for roll, count in sorted(counts.items(), key=lambda x: -x[1]):
                    name  = st.session_state.att_names.get(roll, roll)
                    color = '#34c759' if count >= 1 else '#ff9f43'
                    st.markdown(f"""
                    <div style="display:flex;align-items:center;gap:10px;padding:8px 12px;
                                background:#ffffff;border-radius:8px;margin-bottom:6px;
                                border-left:3px solid {color}">
                        <div style="font-size:11px;color:#1D1D1F;flex:1">{name}</div>
                        <div style="font-size:9px;color:#86868b">{roll}</div>
                        <div style="font-weight:700;font-size:14px;color:{color}">×{count}</div>
                    </div>""", unsafe_allow_html=True)
            else:
                st.markdown("""
                <div style="padding:24px;text-align:center;color:#86868b;font-size:12px;
                            border:1px dashed rgba(0,0,0,0.08);border-radius:12px;margin-top:12px">
                    No faces detected yet.<br>Take a snapshot to begin.
                </div>""", unsafe_allow_html=True)


# ─── History ──────────────────────────────────────────────────────────────────
def page_history():
    user = st.session_state.user
    dept = user.get('dept_code', '')
    topbar("Attendance History", "Filter by course and date · export to Excel")

    courses = db.get_courses(staff_id=user['id'])  # ONLY this staff's courses
    if not courses:
        st.info("No courses assigned to you yet.")
        return

    c1, c2 = st.columns([2, 1])
    with c1:
        course_opts = {f"{c['course_code']} — {c['course_name']}": c['id'] for c in courses}
        chosen = st.selectbox("Course", ["All"] + list(course_opts.keys()))
    with c2:
        date_filter = st.date_input("Date", value=date.today())

    course_id = course_opts.get(chosen) if chosen != "All" else None
    records   = db.get_attendance_log(course_id=course_id, date_str=str(date_filter))

    if records:
        df = pd.DataFrame(records)[['student_roll', 'name', 'course_code', 'date', 'time_marked', 'status']]
        df.columns = ['Roll No', 'Name', 'Course', 'Date', 'Time', 'Status']

        # Always render download button — avoid two-pass button issue
        try:
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name='Attendance')
            excel_bytes = output.getvalue()
            st.download_button(
                label="📥 Download Excel",
                data=excel_bytes,
                file_name=f"attendance_{date_filter}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=False,
            )
        except Exception:
            # Fallback to CSV if openpyxl not available
            csv_bytes = df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download CSV",
                data=csv_bytes,
                file_name=f"attendance_{date_filter}.csv",
                mime="text/csv",
            )

        def color_status(val):
            colors = {
                'present': 'background-color:#d1fae5;color:#065f46',
                'absent':  'background-color:#fee2e2;color:#991b1b',
                'excused': 'background-color:#ede9fe;color:#5b21b6'
            }
            return colors.get(val, '')

        st.dataframe(df.style.applymap(color_status, subset=['Status']),
                     use_container_width=True, hide_index=True)
        present_n = sum(1 for r in records if r['status'] == 'present')
        absent_n  = sum(1 for r in records if r['status'] == 'absent')
        st.caption(f"{len(records)} records · {present_n} present · {absent_n} absent")
    else:
        st.info("No attendance records for this selection.")



# ─── Leave Requests ───────────────────────────────────────────────────────────
def page_leaves():
    user = st.session_state.user
    dept = user.get('dept_code', '')
    topbar("Leave Requests", f"Mentee leave management · {dept} Department")

    all_leaves   = db.get_leaves(mentor_id=user['id'])
    pend_leaves  = [l for l in all_leaves if l['status'] == 'pending']
    appr_leaves  = [l for l in all_leaves if l['status'] == 'approved']
    rejt_leaves  = [l for l in all_leaves if l['status'] == 'rejected']

    # ── Stats strip ──────────────────────────────────────────────────────────
    st.markdown("""
    <style>
    .lv-stat {
        background: #ffffff;
        border: 1px solid rgba(0,0,0,0.07);
        border-radius: 14px;
        padding: 16px 20px;
        text-align: center;
    }
    .lv-stat .num  { font-size: 28px; font-weight: 800; font-family:'Inter',sans-serif; line-height:1; }
    .lv-stat .lbl  { font-size: 11px; color: #86868b; margin-top: 4px; letter-spacing: 0.5px; text-transform: uppercase; }
    .lv-card {
        background: #ffffff;
        border: 1px solid rgba(0,0,0,0.07);
        border-radius: 16px;
        padding: 20px 22px;
        margin-bottom: 12px;
        box-shadow: 0 2px 12px rgba(0,0,0,0.04);
        transition: box-shadow 0.2s;
    }
    .lv-badge {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 0.5px;
        text-transform: uppercase;
    }
    .lv-empty {
        background: linear-gradient(135deg, #f0fdf4, #dcfce7);
        border: 1px solid rgba(34,197,94,0.15);
        border-radius: 16px;
        padding: 40px 24px;
        text-align: center;
    }
    </style>
    """, unsafe_allow_html=True)

    s1, s2, s3, s4 = st.columns(4)
    with s1:
        st.markdown(f"""<div class="lv-stat">
            <div class="num" style="color:#ff9f0a">{len(pend_leaves)}</div>
            <div class="lbl">Pending</div></div>""", unsafe_allow_html=True)
    with s2:
        st.markdown(f"""<div class="lv-stat">
            <div class="num" style="color:#34c759">{len(appr_leaves)}</div>
            <div class="lbl">Approved</div></div>""", unsafe_allow_html=True)
    with s3:
        st.markdown(f"""<div class="lv-stat">
            <div class="num" style="color:#ff3b30">{len(rejt_leaves)}</div>
            <div class="lbl">Rejected</div></div>""", unsafe_allow_html=True)
    with s4:
        st.markdown(f"""<div class="lv-stat">
            <div class="num" style="color:#0071e3">{len(all_leaves)}</div>
            <div class="lbl">Total Requests</div></div>""", unsafe_allow_html=True)

    st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["📋  Pending Approvals", "📂  All Requests"])

    # ── Type config ──────────────────────────────────────────────────────────
    TYPE_CFG = {
        'Medical':    {'color': '#ff3b30', 'bg': 'rgba(255,59,48,0.07)',   'icon': '🏥'},
        'Duty Leave': {'color': '#0071e3', 'bg': 'rgba(0,113,227,0.07)',   'icon': '📋'},
        'General':    {'color': '#ff9f0a', 'bg': 'rgba(255,159,10,0.07)', 'icon': '📅'},
        'Other':      {'color': '#86868b', 'bg': 'rgba(134,134,139,0.07)','icon': '📝'},
    }
    default_cfg = {'color': '#86868b', 'bg': 'rgba(134,134,139,0.07)', 'icon': '📝'}

    # ── Pending Tab ──────────────────────────────────────────────────────────
    with tab1:
        if not pend_leaves:
            st.markdown("""
            <div class="lv-empty">
                <div style="font-size:36px;margin-bottom:12px">✅</div>
                <div style="font-size:16px;font-weight:600;color:#166534;margin-bottom:6px">All Clear!</div>
                <div style="font-size:13px;color:#15803d">No pending leave requests from your students.</div>
            </div>""", unsafe_allow_html=True)
        else:
            st.markdown(f"<div style='font-size:12px;color:#86868b;margin-bottom:16px'>{len(pend_leaves)} request(s) awaiting your review</div>", unsafe_allow_html=True)

        for leave in pend_leaves:
            leave_type = leave.get('leave_type', 'General')
            cfg = TYPE_CFG.get(leave_type, default_cfg)

            # Days requested
            try:
                from datetime import datetime as dt
                d1 = dt.strptime(leave['from_date'], '%Y-%m-%d')
                d2 = dt.strptime(leave['to_date'], '%Y-%m-%d')
                num_days = (d2 - d1).days + 1
                days_str = f"{num_days} day{'s' if num_days > 1 else ''}"
            except Exception:
                days_str = "–"

            # Submitted date
            submitted = leave.get('submitted_on', '')[:10] if leave.get('submitted_on') else '—'

            st.markdown(f"""
            <div class="lv-card" style="border-left: 4px solid {cfg['color']}">

                <!-- Header row -->
                <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:14px">
                    <div style="display:flex;align-items:center;gap:12px">
                        <div style="width:44px;height:44px;background:{cfg['bg']};border-radius:12px;
                                    display:flex;align-items:center;justify-content:center;font-size:20px;flex-shrink:0">
                            {cfg['icon']}
                        </div>
                        <div>
                            <div style="font-size:15px;font-weight:700;color:#1D1D1F;line-height:1.2">
                                {leave['name']}
                            </div>
                            <div style="font-size:11px;color:#86868b;margin-top:2px">{leave['student_roll']}</div>
                        </div>
                    </div>
                    <div style="display:flex;flex-direction:column;align-items:flex-end;gap:6px">
                        <span class="lv-badge" style="background:{cfg['bg']};color:{cfg['color']}">{leave_type}</span>
                        <span style="font-size:10px;color:#86868b">Applied: {submitted}</span>
                    </div>
                </div>

                <!-- Date timeline row -->
                <div style="display:flex;align-items:center;gap:8px;margin-bottom:14px;
                            background:#f5f5f7;border-radius:10px;padding:10px 14px">
                    <div style="text-align:center;flex:1">
                        <div style="font-size:9px;color:#86868b;letter-spacing:0.5px;text-transform:uppercase;margin-bottom:2px">From</div>
                        <div style="font-size:13px;font-weight:600;color:#1D1D1F">{leave['from_date']}</div>
                    </div>
                    <div style="color:#86868b;font-size:16px">→</div>
                    <div style="text-align:center;flex:1">
                        <div style="font-size:9px;color:#86868b;letter-spacing:0.5px;text-transform:uppercase;margin-bottom:2px">To</div>
                        <div style="font-size:13px;font-weight:600;color:#1D1D1F">{leave['to_date']}</div>
                    </div>
                    <div style="width:1px;height:30px;background:rgba(0,0,0,0.08)"></div>
                    <div style="text-align:center;padding:0 12px">
                        <div style="font-size:9px;color:#86868b;letter-spacing:0.5px;text-transform:uppercase;margin-bottom:2px">Duration</div>
                        <div style="font-size:13px;font-weight:700;color:{cfg['color']}">{days_str}</div>
                    </div>
                </div>

                <!-- Reason -->
                <div style="font-size:12px;color:#52525b;line-height:1.6;font-style:italic;
                            border-left:2px solid {cfg['color']}30;padding-left:12px">
                    "{leave['reason']}"
                </div>

            </div>""", unsafe_allow_html=True)

            # ── Action row with optional proof download ──────────────────────
            has_proof = leave.get('has_proof', 0)
            if has_proof:
                col_proof, col_approve, col_reject = st.columns([2, 1, 1])
                with col_proof:
                    proof_bytes, proof_fname = db.get_leave_proof(leave['id'])
                    if proof_bytes:
                        # Determine MIME type
                        ext = (proof_fname or '').rsplit('.', 1)[-1].lower()
                        mime_map = {
                            'pdf':  'application/pdf',
                            'png':  'image/png',
                            'jpg':  'image/jpeg',
                            'jpeg': 'image/jpeg',
                            'webp': 'image/webp',
                            'doc':  'application/msword',
                            'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                        }
                        mime = mime_map.get(ext, 'application/octet-stream')
                        st.download_button(
                            label=f"📎 Download Proof ({proof_fname or 'file'})",
                            data=proof_bytes,
                            file_name=proof_fname or 'proof',
                            mime=mime,
                            key=f"dl_proof_{leave['id']}",
                            use_container_width=True,
                        )
            else:
                col_approve, col_reject, col_spacer = st.columns([1, 1, 4])

            with col_approve:
                if st.button("Approve", key=f"ap_{leave['id']}", type="primary", use_container_width=True):
                    db.update_leave(leave['id'], 'approved', user['id'])
                    st.success(f"Approved {leave['name']}'s leave.")
                    st.rerun()
            with col_reject:
                if st.button("Reject", key=f"rj_{leave['id']}", use_container_width=True):
                    db.update_leave(leave['id'], 'rejected', user['id'])
                    st.error("Rejected.")
                    st.rerun()
            st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)

    # ── All Requests Tab ─────────────────────────────────────────────────────
    with tab2:
        if not all_leaves:
            st.info("No leave requests from your assigned students yet.")
        else:
            STATUS_CFG = {
                'pending':  ('⏳', '#ff9f0a', 'rgba(255,159,10,0.08)'),
                'approved': ('✅', '#34c759', 'rgba(52,199,89,0.08)'),
                'rejected': ('❌', '#ff3b30', 'rgba(255,59,48,0.08)'),
            }

            for leave in all_leaves:
                leave_type = leave.get('leave_type', 'General')
                cfg = TYPE_CFG.get(leave_type, default_cfg)
                status = leave.get('status', 'pending')
                s_icon, s_color, s_bg = STATUS_CFG.get(status, ('?', '#86868b', '#f5f5f7'))

                try:
                    d1 = dt.strptime(leave['from_date'], '%Y-%m-%d')
                    d2 = dt.strptime(leave['to_date'], '%Y-%m-%d')
                    num_days = (d2 - d1).days + 1
                    days_str = f"{num_days}d"
                except Exception:
                    days_str = "–"

                st.markdown(f"""
                <div style="background:#ffffff;border:1px solid rgba(0,0,0,0.06);border-radius:12px;
                            padding:14px 18px;margin-bottom:8px;display:flex;align-items:center;gap:14px">
                    <div style="font-size:18px">{cfg['icon']}</div>
                    <div style="flex:1;min-width:0">
                        <div style="font-size:13px;font-weight:600;color:#1D1D1F">{leave['name']}
                            <span style="font-size:10px;color:#86868b;font-weight:400"> · {leave['student_roll']}</span>
                        </div>
                        <div style="font-size:11px;color:#86868b;margin-top:2px">{leave['from_date']} → {leave['to_date']} · {days_str}</div>
                    </div>
                    <span class="lv-badge" style="background:{cfg['bg']};color:{cfg['color']};white-space:nowrap">{leave_type}</span>
                    <div style="display:flex;align-items:center;gap:6px;background:{s_bg};
                                padding:5px 12px;border-radius:20px;white-space:nowrap">
                        <span style="font-size:12px">{s_icon}</span>
                        <span style="font-size:10px;font-weight:700;color:{s_color};text-transform:uppercase;letter-spacing:0.5px">{status}</span>
                    </div>
                </div>""", unsafe_allow_html=True)



# ─── Timetable ────────────────────────────────────────────────────────────────
def page_timetable():
    user = st.session_state.user
    dept = user.get('dept_code', '')
    topbar("My Timetable", f"{dept} — Your Assigned Periods")
    slots = db.get_timetable_for_staff(user['id'])  # ONLY assigned periods
    if slots:
        timetable_grid(slots)
    else:
        st.info("No timetable periods are assigned to you yet. Contact your admin to assign subjects.")


# ─── Students ─────────────────────────────────────────────────────────────────
def page_students():
    user = st.session_state.user
    dept = user.get('dept_code', '')
    topbar("My Students", f"{dept} department · {len(db.get_students(dept))} enrolled")

    students = db.get_students(dept)
    search = st.text_input("Search", placeholder="Name or roll number...")
    if search:
        students = [s for s in students if search.lower() in s['name'].lower()
                    or search.lower() in s['roll_number'].lower()]

    if students:
        for s in students:
            pcts  = db.get_attendance_pct(s['roll_number'])
            avg   = round(sum(p['pct'] for p in pcts)/len(pcts), 1) if pcts else 0
            color = '#34c759' if avg >= 75 else ('#ff9f43' if avg >= 60 else '#ff3b30')
            enc   = "Face Encoded" if s['face_encoding'] else "No Face Data"

            import base64
            b64_img = ""
            raw_photo = s.get('profile_photo')
            if raw_photo:
                if not isinstance(raw_photo, bytes):
                    raw_photo = bytes(raw_photo)
                b64_img = base64.b64encode(raw_photo).decode('utf-8')

            avatar_html = (
                f'<img src="data:image/jpeg;base64,{b64_img}" '
                f'style="width:46px;height:46px;border-radius:14px;object-fit:cover;border:1px solid rgba(0,0,0,0.08);">'
                if b64_img else
                f'<div style="width:46px;height:46px;border-radius:14px;background:#f5f5f7;'
                f'border:1px solid rgba(0,0,0,0.08);display:flex;align-items:center;'
                f'justify-content:center;font-weight:800;color:#86868b;font-size:18px;">{s["name"][0]}</div>'
            )

            with st.container():
                c1, c2 = st.columns([6, 1])
                with c1:
                    st.markdown(f"""
                    <div style="background:#ffffff;border:1px solid rgba(0,0,0,0.06);border-radius:16px;
                                padding:12px 18px;box-shadow:0 4px 12px rgba(0,0,0,0.02);
                                display:flex;align-items:center;gap:16px;margin-bottom:12px">
                        {avatar_html}
                        <div style="flex:1">
                            <div style="font-size:15px;font-weight:600;color:#1D1D1F;margin-bottom:2px">{s['name']}</div>
                            <div style="font-size:12px;color:#86868b">{s['roll_number']} · {enc}</div>
                        </div>
                        <div style="text-align:right;margin-right:12px">
                            <div style="font-weight:800;font-size:20px;color:{color}">{avg}%</div>
                            <div style="font-size:10px;color:#86868b;text-transform:uppercase;letter-spacing:0.5px">Attendance</div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                with c2:
                    st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
                    if st.button("Details", key=f"staff_view_{s['roll_number']}", use_container_width=True):
                        import app
                        app.push_page('student_detail', {'roll': s['roll_number']})
    else:
        st.info("No students found for this department or search query.")


# ─── Announcements ────────────────────────────────────────────────────────────
def page_announcements():
    user = st.session_state.user
    dept = user.get('dept_code', '')
    topbar("Announcements", f"Send messages to the {dept} department")

    with st.form("new_announcement", clear_on_submit=True):
        msg = st.text_area("Write Announcement", placeholder="Type your message here...", height=150)
        c1, c2 = st.columns([3, 1])
        with c2:
            st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
            submitted = st.form_submit_button("Post Message", type="primary", use_container_width=True)
            if submitted:
                if msg.strip():
                    db.push_message(user['id'], dept, msg.strip())
                    st.success("Announcement posted successfully!")
                else:
                    st.error("Message cannot be empty.")

    st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)
    section("Recent Posts")

    msgs = db.get_messages(dept)
    if msgs:
        for m in msgs:
            st.markdown(f"""
            <div style="background:#ffffff;border:1px solid rgba(0,0,0,0.06);border-radius:12px;
                        padding:16px 20px;margin-bottom:12px">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
                    <div style="display:flex;align-items:center;gap:8px">
                        <div style="width:32px;height:32px;border-radius:50%;background:#0071e3;color:#fff;
                                    display:flex;align-items:center;justify-content:center;font-weight:700;font-size:12px">
                            {m['sender_name'][0] if m['sender_name'] else 'S'}
                        </div>
                        <div>
                            <div style="font-size:13px;font-weight:600;color:#1D1D1F">{m['sender_name']}</div>
                            <div style="font-size:10px;color:#86868b">{m['timestamp'][:16]}</div>
                        </div>
                    </div>
                    <div style="font-size:10px;color:#0071e3;background:rgba(0,113,227,0.08);
                                padding:4px 8px;border-radius:4px;font-weight:600">ANNOUNCEMENT</div>
                </div>
                <div style="font-size:14px;color:#1D1D1F;line-height:1.5;margin-top:12px">{m['message']}</div>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("No announcements have been posted yet.")


# ─── Student Detail ───────────────────────────────────────────────────────────
def page_student_detail(props):
    roll = props.get('roll')
    if not roll:
        st.error("No student specified.")
        return

    student = db.get_student(roll)
    name = student['name'] if student else roll
    topbar(f"Student: {name}", f"Roll: {roll}")

    records = db.get_attendance_log(roll=roll)
    if records:
        df = pd.DataFrame(records)[['course_code', 'course_name', 'date', 'time_marked', 'status']]
        df.columns = ['Course', 'Subject', 'Date', 'Time', 'Status']
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No attendance records for this student yet.")
