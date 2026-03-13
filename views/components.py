"""
ATTENDR — Shared UI Components
"""
import streamlit as st
from datetime import date

DEPT_COLORS = {
    'BAD': '#00e5a0', 'BAE': '#4f8eff', 'BCE': '#ff9f43',
    'BCS': '#7c5cfc', 'BEE': '#ff6b6b', 'BMC': '#54a0ff',
}
DEPT_ICONS = {
    'BAD': '', 'BAE': '', 'BCE': '',
    'BCS': '', 'BEE': '', 'BMC': '',
}

def topbar(title: str, subtitle: str = ""):
    user = st.session_state.user
    role_colors = {'admin': '#7c5cfc', 'staff': '#4f8eff', 'student': '#00e5a0'}
    color = role_colors.get(user['role'], '#4f8eff')
    
    avatar_b64 = None
    if user['role'] == 'student':
        from core import database as db
        import base64
        student = db.get_student(user['username'])
        if student and student.get('profile_photo'):
            raw_photo = student.get('profile_photo')
            if not isinstance(raw_photo, bytes):
                raw_photo = bytes(raw_photo)
            avatar_b64 = base64.b64encode(raw_photo).decode('utf-8')

    col1, col2 = st.columns([5, 1])
    with col1:
        st.markdown(f"""
        <div style="padding:24px 28px 16px;border-bottom:1px solid rgba(0,0,0,0.06);margin-bottom:24px">
            <div style="display:flex;align-items:center;gap:10px;margin-bottom:4px">
                <div style="width:6px;height:6px;border-radius:50%;background:{color};
                            box-shadow:0 0 8px {color}"></div>
                <div style="font-size:9px;color:#86868B;letter-spacing:2px;text-transform:uppercase">
                    {user['role'].upper()} PORTAL
                </div>
            </div>
            <h1 style="font-family:'Syne',sans-serif;font-weight:800;font-size:32px;letter-spacing:-1px;color:#1D1D1F;margin:0">{title}</h1>
            {"<div style='font-size:13px;color:#86868B;margin-top:6px'>" + subtitle + "</div>" if subtitle else ""}
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        # We align the popover to the right using CSS targeting Streamlit's layout
        st.markdown("""
            <style>
            [data-testid="stPopover"] {
                display: flex;
                justify-content: flex-end;
            }
            [data-testid="stPopover"] > button {
                padding: 0;
                background: transparent;
                border: none;
                box-shadow: none;
                width: 44px;
                height: 44px;
            }
            [data-testid="stPopover"] > button:hover {
                background: transparent;
                border: none;
            }
            </style>
        """, unsafe_allow_html=True)
        
        # Render the correct avatar HTML depending on whether they have a profile photo
        if avatar_b64:
            avatar_html = f"""
            <div style="width:40px;height:40px;border-radius:12px;background:rgba(0,0,0,0.03);
                        border:1px solid rgba(0,0,0,0.1);display:flex;align-items:center;justify-content:center;
                        box-shadow: 0 2px 4px rgba(0,0,0,0.02);overflow:hidden">
                <img src="data:image/jpeg;base64,{avatar_b64}" style="width:100%;height:100%;object-fit:cover" />
            </div>
            """
        else:
            avatar_html = f"""
            <div style="width:40px;height:40px;border-radius:12px;background:#ffffff;
                        border:1px solid rgba(0,0,0,0.1);display:flex;align-items:center;justify-content:center;
                        font-family:'Syne',sans-serif;font-weight:800;font-size:16px;color:#1D1D1F;box-shadow: 0 2px 8px rgba(0,0,0,0.04)">
                {(user.get('display_name') or user['username'])[0].upper()}
            </div>
            """

        with st.popover("👤"):
            st.markdown(f"""
<div style="display:flex;flex-direction:column;align-items:center;padding:8px 12px;">
    <div style="margin-bottom:12px">
        {avatar_html.strip()}
    </div>
    <div style="font-family:'Inter',sans-serif;font-weight:700;font-size:16px;color:#1d1d1f;text-align:center;">
        {user.get('display_name') or user['username']}
    </div>
    <div style="font-family:'Inter',sans-serif;font-weight:600;font-size:10px;color:#86868b;text-align:center;text-transform:uppercase;letter-spacing:1px;margin-top:6px;">
        {user['role']} &nbsp;·&nbsp; {user.get('dept_code', 'SYSTEM')}
    </div>
</div>
""", unsafe_allow_html=True)
            
            st.markdown("<hr style='margin: 12px 0; border: none; border-top: 1px solid rgba(0,0,0,0.06);'>", unsafe_allow_html=True)

            # ── Change Password Section ──────────────────────────────────────
            if 'show_pw_form' not in st.session_state:
                st.session_state.show_pw_form = False

            if st.button("🔑 Change Password", use_container_width=True):
                st.session_state.show_pw_form = not st.session_state.show_pw_form
                st.rerun()

            if st.session_state.get('show_pw_form', False):
                st.markdown("<div style='margin-top:8px'>", unsafe_allow_html=True)
                with st.form("change_pw_form", clear_on_submit=True):
                    old_pw   = st.text_input("Current Password", type="password", placeholder="Enter current password")
                    new_pw   = st.text_input("New Password",     type="password", placeholder="Enter new password")
                    conf_pw  = st.text_input("Confirm Password", type="password", placeholder="Re-enter new password")
                    if st.form_submit_button("Update Password", type="primary", use_container_width=True):
                        if not old_pw or not new_pw or not conf_pw:
                            st.error("All fields are required.")
                        elif new_pw != conf_pw:
                            st.error("New passwords do not match.")
                        elif len(new_pw) < 4:
                            st.error("Password must be at least 4 characters.")
                        else:
                            from core import database as _db
                            ok = _db.change_password(user['id'], old_pw, new_pw)
                            if ok:
                                st.success("Password updated! Please log in again.")
                                st.session_state.show_pw_form = False
                                import time as _time; _time.sleep(1.2)
                                st.session_state.logged_in = False
                                st.session_state.user = None
                                st.session_state.nav_stack = [{'page': 'dashboard', 'props': {}}]
                                st.rerun()
                            else:
                                st.error("Current password is incorrect.")
                st.markdown("</div>", unsafe_allow_html=True)

            st.markdown("<hr style='margin: 12px 0; border: none; border-top: 1px solid rgba(0,0,0,0.06);'>", unsafe_allow_html=True)
            if st.button("Log Out →", use_container_width=True):
                import time
                st.session_state.logged_in = False
                st.session_state.user = None
                st.session_state.nav_stack = [{'page': 'dashboard', 'props': {}}]
                st.rerun()


def sidebar_nav(items):
    # (Left intact just in case legacy pages still refer to it during hot reload, though unused)
    selected = st.radio("Nav", [i[1] for i in items], label_visibility="collapsed")
    for emoji, title, key in items:
        if title == selected: return key
    return items[0][2]


def stat_card(title, value, subtext="", color="#0071e3"):
    st.markdown(f"""
    <div style="background:#ffffff; border:1px solid rgba(0,0,0,0.06); border-radius:18px; padding:24px; margin-bottom:16px; box-shadow:0 4px 16px rgba(0,0,0,0.03);">
        <div style="font-size:13px; font-weight:600; color:#86868b; text-transform:uppercase; letter-spacing:0.5px; margin-bottom:8px">{title}</div>
        <div style="font-family:'Inter', sans-serif; font-weight:700; font-size:36px; color:{color}; line-height:1.2">{value}</div>
        <div style="font-size:12px; color:#86868b; margin-top:6px">{subtext}</div>
    </div>
    """, unsafe_allow_html=True)


def status_badge(text, status='info'):
    colors = {
        'success': ('#34c759', '#e8fce8'),
        'warning': ('#ff9f0a', '#fff4e5'),
        'danger':  ('#ff3b30', '#ffeceb'),
        'info':    ('#0071e3', '#e5f0fa')
    }
    fg, bg = colors.get(status, colors['info'])
    return f'<span style="background:{bg}; color:{fg}; padding:4px 10px; border-radius:6px; font-size:11px; font-weight:600; letter-spacing:0.5px">{text.upper()}</span>'


def section(title: str, subtitle: str = ""):
    st.markdown(f"""
    <div style="margin:32px 0 16px 0; padding-bottom:12px; border-bottom:1px solid rgba(0,0,0,0.05)">
        <h3 style="font-family:'Inter', sans-serif; font-weight:600; font-size:22px; color:#1D1D1F; margin:0">{title}</h3>
        {"<div style='font-size:13px;color:#86868B;margin-top:4px'>" + subtitle + "</div>" if subtitle else ""}
    </div>
    """, unsafe_allow_html=True)


def card_header(title: str, subtitle: str = ""):
    st.markdown(f"""
    <div style="margin-bottom:14px">
        <div style="font-family:'Syne',sans-serif;font-weight:700;font-size:11px;
                    text-transform:uppercase;letter-spacing:1.5px;color:#1D1D1F">{title}</div>
        {"<div style='font-size:10px;color:#86868B;margin-top:2px'>" + subtitle + "</div>" if subtitle else ""}
    </div>
    """, unsafe_allow_html=True)


def progress_row(label: str, value: float, color: str = None):
    if color is None:
        color = '#00e5a0' if value >= 75 else ('#ff9f43' if value >= 60 else '#ff6b6b')
    st.markdown(f"""
    <div style="margin-bottom:12px; font-family:'Inter', sans-serif;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px">
            <span style="font-size:13px; font-weight:600; color:#86868b">{label}</span>
            <span style="font-size:13px; font-weight:700; color:#1D1D1F">{value}%</span>
        </div>
        <div style="height:6px; background:rgba(0,0,0,0.05); border-radius:3px; overflow:hidden">
            <div style="height:100%; width:{value}%; background:{color}; border-radius:3px;
                        transition:width 0.8s ease-out"></div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def info_row(label: str, value: str, icon: str = "•"):
    st.markdown(f"""
    <div style="display:flex; align-items:flex-start; margin-bottom:12px; font-family:'Inter', sans-serif;">
        <div style="font-size:14px; color:#86868b; margin-right:12px; margin-top:2px">{icon}</div>
        <div>
            <div style="font-size:11px; font-weight:600; color:#86868b; text-transform:uppercase; letter-spacing:0.5px; margin-bottom:2px">{label}</div>
            <div style="font-size:14px; color:#1D1D1F">{value}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def Render_visual(timetable, grid, days):
    """(Render block untouched but note: its hardcoded inline styles might also need syntax updates)"""
    st.markdown("""
    <style>
    .tt-grid { 
        display:grid; grid-template-columns: 80px repeat(4, 1fr); gap:1px; 
        background: rgba(0,0,0,0.05); border:1px solid rgba(0,0,0,0.05); 
        border-radius:12px; overflow:hidden;
    }
    .tt-header { padding:12px; background:#ffffff; font-size:10px; font-weight:600; color:#86868b; text-align:center; text-transform:uppercase; letter-spacing:0.5px; }
    .tt-day { padding:16px 12px; background:#ffffff; font-size:12px; font-weight:600; color:#1D1D1F; display:flex; align-items:center; }
    .tt-slot { padding:16px 12px; background:#ffffff; font-size:12px; color:#86868b; text-align:center; border-left:1px solid rgba(0,0,0,0.05); border-top:1px solid rgba(0,0,0,0.05); }
    .tt-slot-active { background:rgba(0,113,227,0.1); color:#0071e3; font-weight:600; }
    </style>
    """, unsafe_allow_html=True)
    
    html = '<div class="tt-grid">'
    html += '<div class="tt-header">Day</div>'
    for slot in grid:
        html += f'<div class="tt-header">{slot}</div>'
        
    for day in days:
        html += f'<div class="tt-day">{day}</div>'
        for slot in grid:
            match = next((item for item in timetable if item['day_of_week'] == day and item['time_slot'] == slot), None)
            if match:
                html += f'<div class="tt-slot tt-slot-active">{match["course_id"]}<br><span style="font-size:10px;opacity:0.7">{match["department_code"]}</span></div>'
            else:
                html += '<div class="tt-slot">-</div>'
    html += '</div>'
    st.markdown(html, unsafe_allow_html=True)


def timetable_grid(slots: list):
    """Render a professional visual timetable grid using CSS Grid."""
    if not slots:
        return
        
    days = ['Monday','Tuesday','Wednesday','Thursday','Friday']
    periods = sorted(list(set(s['period'] for s in slots)))
    
    st.markdown("""
    <style>
    .tt-wrapper {
        display: grid;
        grid-template-columns: 80px repeat(5, 1fr);
        gap: 1px;
        background: rgba(0,0,0,0.06);
        border: 1px solid rgba(0,0,0,0.06);
        border-radius: 16px;
        overflow: hidden;
    }
    .tt-head, .tt-cell {
        background: #ffffff;
        padding: 12px 8px;
        font-family: 'Inter', sans-serif;
    }
    .tt-head {
        font-size: 11px;
        font-weight: 600;
        color: #86868b;
        text-align: center;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        background: #fdfdfd;
    }
    .tt-time {
        font-size: 10px;
        font-weight: 600;
        color: #1D1D1F;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        text-align: center;
        background: #f9f9fb;
    }
    .tt-slot {
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        border-radius: 10px;
        padding: 8px;
        height: 100%;
        text-align: center;
        transition: transform 0.2s;
    }
    .tt-slot:hover {
        transform: scale(1.02);
    }
    </style>
    """, unsafe_allow_html=True)
    
    html = '<div class="tt-wrapper">'
    html += '<div class="tt-head" style="background:#f9f9fb; border-top-left-radius:16px;">TIME</div>'
    for d in days:
        html += f'<div class="tt-head">{d}</div>'
        
    for p in periods:
        time_info = next((s for s in slots if s['period'] == p), None)
        t_str = f"{time_info['start_time'][:5]}<br><span style='color:#86868b;font-size:8px;font-weight:500'>to</span><br>{time_info['end_time'][:5]}" if time_info else f"P{p}"
        html += f'<div class="tt-cell tt-time">{t_str}</div>'
        
        for d in days:
            slot = next((s for s in slots if s['period'] == p and s['day'] == d), None)
            if slot:
                course_code = slot.get('course_code')
                if not course_code:
                    # It's a designated break/lunch
                    label = "BREAK MENU"
                    color = "#ff9f43"
                    if "13:40" in slot["end_time"]:
                        label = "LUNCH BREAK"
                        color = "#ff6b6b"
                    elif "10:45" in slot["end_time"]:
                        label = "SHORT BREAK"
                        
                    html += f'<div class="tt-cell"><div class="tt-slot" style="background:{color}15; border:1px dashed {color}50;">'
                    html += f'<div style="font-size:11px; font-weight:800; color:{color}; letter-spacing:1px">{label}</div>'
                    html += f'</div></div>'
                else:
                    dept = slot.get('dept_code','')
                    color = DEPT_COLORS.get(dept, '#0071e3')
                    html += f'<div class="tt-cell"><div class="tt-slot" style="background:{color}15; border:1px solid {color}30;">'
                    html += f'<div style="font-size:11px; font-weight:700; color:{color}">{slot["course_code"]}</div>'
                    html += f'<div style="font-size:9px; color:#1D1D1F; margin-top:3px; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden;">{slot.get("course_name","")}</div>'
                    html += f'<div style="font-size:9px; color:#86868b; margin-top:5px">{slot.get("staff_name") or ""}</div>'
                    html += f'</div></div>'
            else:
                html += '<div class="tt-cell" style="display:flex;align-items:center;justify-content:center;color:#e5e5ea;font-size:16px">-</div>'

    html += '</div>'
    st.markdown(html, unsafe_allow_html=True)

