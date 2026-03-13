"""
ATTENDR — Main Streamlit App
Entry point: handles login and routes to correct portal.

Run:  streamlit run app.py
"""
import streamlit as st
import sys, os
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.database import init_db, verify_user

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="ATTENDR",
    page_icon="👁",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ── Global CSS (Apple-like Theme) ─────────────────────────────────────────────
st.markdown("""
<style>
/* Apple typography: Inter/SF Pro */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"]:not(i):not(svg):not(.material-symbols-rounded):not([data-testid="stIconMaterial"]):not(.material-icons) { 
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif !important; 
    letter-spacing: -0.015em;
    color: #1d1d1f;
}

/* Hide default streamlit chrome */
#MainMenu, footer { display: none !important; }
header { background: rgba(0,0,0,0) !important; }

/* Main app background */
.stApp {
    background: url("https://images.unsplash.com/photo-1541339907198-e08756dedf3f?auto=format&fit=crop&q=80&w=2070") no-repeat center center fixed !important;
    background-size: cover !important;
}

/* Semi-transparent overlay to keep content readable */
.stApp::before {
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0; bottom: 0;
    background: rgba(245, 245, 247, 0.85); /* Light semi-transparent overlay */
    z-index: 0;
}

.block-container { 
    position: relative;
    z-index: 1;
    padding: 2rem 3rem !important; 
    max-width: 1200px !important;
}

/* Sidebar styling (Frosted Glass) */
[data-testid="stSidebar"] {
    background: rgba(255, 255, 255, 0.7) !important;
    backdrop-filter: blur(20px) !important;
    -webkit-backdrop-filter: blur(20px) !important;
    border-right: 1px solid rgba(0,0,0,0.05) !important;
}
[data-testid="stSidebar"] *:not(i):not(svg):not(.material-symbols-rounded):not([data-testid="stIconMaterial"]):not(.material-icons) { font-family: 'Inter', sans-serif !important; }

/* Deep Blur Cards (Glassmorphism) */
div[data-testid="stVerticalBlock"] > div > div > div > div > div > div.element-container,
.apple-card {
    background: rgba(255, 255, 255, 0.8) !important;
    backdrop-filter: blur(20px) saturate(180%) !important;
    -webkit-backdrop-filter: blur(20px) saturate(180%) !important;
    border: 1px solid rgba(0,0,0,0.06) !important;
    border-radius: 20px !important;
    box-shadow: 0 4px 24px rgba(0, 0, 0, 0.04) !important;
    transition: transform 0.2s cubic-bezier(0.2, 0.8, 0.2, 1);
}

/* Buttons */
.stButton > button {
    font-family: 'Inter', sans-serif !important;
    font-size: 14px !important;
    font-weight: 500 !important;
    border-radius: 12px !important;
    border: 1px solid rgba(0,0,0,0.1) !important;
    background: #ffffff !important;
    color: #1d1d1f !important;
    transition: all 0.2s ease !important;
    padding: 6px 14px !important;
    box-shadow: 0 1px 2px rgba(0,0,0,0.05) !important;
}
.stButton > button:hover {
    background: #fdfdfd !important;
    transform: scale(1.02);
    box-shadow: 0 2px 6px rgba(0,0,0,0.08) !important;
}

/* Primary button (Apple Blue) */
.stButton > button[kind="primary"] {
    background: #0071e3 !important;
    border: none !important;
    color: white !important;
    box-shadow: 0 4px 14px 0 rgba(0, 113, 227, 0.39) !important;
}
.stButton > button[kind="primary"]:hover {
    background: #0077ED !important;
}

/* Back Button styling target */
button.back-btn {
    background: transparent !important;
    border: none !important;
    color: #0071e3 !important;
    font-size: 16px !important;
    padding: 0 !important;
    box-shadow: none !important;
}
button.back-btn:hover {
    text-decoration: underline !important;
    transform: none !important;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background: rgba(0, 0, 0, 0.04);
    border-radius: 14px;
    padding: 4px;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 10px !important;
    font-weight: 500 !important;
    font-size: 13px !important;
    color: #86868b !important;
}
.stTabs [aria-selected="true"] {
    background: #ffffff !important;
    color: #1d1d1f !important;
    box-shadow: 0 2px 8px rgba(0,0,0,0.08) !important;
}

/* Inputs */
.stTextInput > div > div > input,
.stSelectbox > div > div,
.stTextArea > div > div > textarea {
    background: #ffffff !important;
    border: 1px solid rgba(0,0,0,0.1) !important;
    border-radius: 12px !important;
    font-size: 14px !important;
    color: #1d1d1f !important;
    caret-color: #0071e3 !important;
    box-shadow: inset 0 1px 2px rgba(0,0,0,0.02) !important;
}
.stTextInput > div > div > input:focus,
.stSelectbox > div > div:focus-within,
.stTextArea > div > div > textarea:focus {
    border-color: #0071e3 !important;
    box-shadow: 0 0 0 1px #0071e3 !important;
}

/* Colors specifically matching Apple metrics */
.success-text { color: #34c759; }
.danger-text  { color: #ff3b30; }
.warning-text { color: #ff9f0a; }

/* Camera UI */
[data-testid="stCameraInput"] { border-radius: 20px; overflow: hidden; position: relative; }
[data-testid="stCameraInput"] video { border-radius: 20px; }

/* Scanner Overlay */
@keyframes scanline {
    0% { top: 0; opacity: 0; }
    10% { opacity: 1; }
    90% { opacity: 1; }
    100% { top: 100%; opacity: 0; }
}
[data-testid="stCameraInput"]::after {
    content: '';
    position: absolute;
    top: 0; left: 0; width: 100%; height: 3px;
    background: linear-gradient(to right, transparent, #34c759, transparent);
    box-shadow: 0 0 10px rgba(52, 199, 89, 0.6);
    animation: scanline 2.5s linear infinite;
    pointer-events: none;
    z-index: 10;
}

::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-thumb { background: rgba(0,0,0,0.2); border-radius: 10px; }
</style>
""", unsafe_allow_html=True)


# ── Session state init ────────────────────────────────────────────────────────
def init_session():
    defaults = {
        'logged_in': False,
        'user': None,
        'attendance_session': {},
        'checklist': [],
        'session_course_id': None,
        # Stack Navigation Defaults
        'nav_stack': [{'page': 'dashboard', 'props': {}}]
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

# Navigation Helper Functions (Available globally via components/imports)
def push_page(page_name, props=None):
    if props is None: props = {}
    st.session_state.nav_stack.append({'page': page_name, 'props': props})
    st.rerun()

def pop_page():
    if len(st.session_state.nav_stack) > 1:
        st.session_state.nav_stack.pop()
        st.rerun()

def clear_stack(root_page='dashboard'):
    st.session_state.nav_stack = [{'page': root_page, 'props': {}}]
    st.rerun()


# ── Login Page ────────────────────────────────────────────────────────────────
def show_login():
    # Hero section (Light theme background without 100vh locking)
    st.markdown("""
    <div style="display:flex;align-items:center;justify-content:center;
                position:relative;overflow:hidden;padding: 40px 0;">
        <div style="position:absolute;width:600px;height:600px;background:#EAF2FF;
                    border-radius:50%;filter:blur(100px);opacity:0.8;top:-150px;right:-200px;pointer-events:none;z-index:0"></div>
        <div style="position:absolute;width:500px;height:500px;background:#E8FCE8;
                    border-radius:50%;filter:blur(100px);opacity:0.8;bottom:-100px;left:-150px;pointer-events:none;z-index:0"></div>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        st.markdown("""
        <div style="text-align:center;padding:40px 0 20px">
            <div style="width:64px;height:64px;background:#ffffff;
                        border:1px solid rgba(0,0,0,0.05);
                        border-radius:20px;display:inline-flex;align-items:center;justify-content:center;
                        font-family:'Syne',sans-serif;font-weight:800;font-size:32px;color:#1D1D1F;
                        box-shadow:0 8px 32px rgba(0,0,0,0.06);margin-bottom:20px">A</div>
            <div style="font-family:'Inter',sans-serif;font-weight:700;font-size:36px;
                        letter-spacing:-0.03em;color:#1D1D1F">Attendr</div>
            <div style="font-size:13px;color:#86868b;font-weight:500;
                        margin-top:8px">Face Recognition Architecture</div>
        </div>
        """, unsafe_allow_html=True)

        with st.container():
            with st.form("login_form", border=False):
                username = st.text_input("ID / Roll Number",
                    placeholder="ADMIN001  ·  BAD01  ·  24BAD079",
                    key="login_user")
                password = st.text_input("Password", type="password",
                    placeholder="Enter your password", key="login_pw")

                submit = st.form_submit_button("Sign In →", type="primary", use_container_width=True)
                
                if submit:
                    if not username or not password:
                        st.error("Please enter both fields.")
                    else:
                        user = verify_user(username.strip().upper(), password)
                        if user:
                            # Safely fetch display name or fallback
                            display_name = user.get('display_name')
                            if not display_name: display_name = user['username']
                            st.success(f"Welcome back, {display_name}!")
                            time.sleep(1) # small delay for UX
                            st.session_state.logged_in = True
                            st.session_state.user = user
                            st.rerun()
                        else:
                            st.error("Invalid credentials. Check username and password.")

        st.markdown("""
        <div style="text-align:center;margin-top:20px;font-size:11px;color:#86868b;line-height:2">
            <b>Hint:</b> Your password is the exact same as your username.<br>
        </div>
        """, unsafe_allow_html=True)


# ── Main Router ───────────────────────────────────────────────────────────────
def main():
    init_db()
    init_session()

    if not st.session_state.logged_in:
        show_login()
        return

    user = st.session_state.user
    role = user['role']

    with st.sidebar:
        st.markdown(f"""
        <div style="padding:10px 0 20px 0;border-bottom:1px solid rgba(0,0,0,0.05);margin-bottom:20px">
            <div style="font-size:24px;margin-bottom:8px;font-family:'Syne',sans-serif;font-weight:700">Attendr</div>
            <div style="font-size:12px;color:#86868b">Welcome,</div>
            <div style="font-size:14px;font-weight:600;color:#1d1d1f">{user.get('display_name', user['username'])}</div>
            <div style="font-size:10px;color:#0071e3;margin-top:4px">{user['role'].upper()}</div>
        </div>
        """, unsafe_allow_html=True)

        # Sidebar sets the core functionality context (clears the stack to the new root)
        pages_dict = {}
        if user['role'] == 'admin':
            pages_dict = {'dashboard': 'Dashboard', 'onboard': 'Bulk Onboard', 'departments': 'Departments', 'users': 'Manage Users', 'timetable': 'Timetable Manager'}
        elif user['role'] == 'staff':
            pages_dict = {'dashboard': 'Dashboard', 'attendance': 'Take Attendance', 'history': 'History', 'students': 'My Students', 'timetable': 'Timetable', 'leave': 'Leave/Excuses', 'announcements': 'Announcements'}
        elif user['role'] == 'student':
            pages_dict = {'dashboard': 'Dashboard', 'calendar': 'My Calendar', 'leave': 'Apply Leave', 'status': 'Leave Status', 'timetable': 'My Timetable', 'announcements': 'Announcements'}

        for route_key, display_name in pages_dict.items():
            # Highlight if current root matches
            is_active = (st.session_state.nav_stack[0]['page'] == route_key)
            btn_type = "primary" if is_active else "secondary"
            if st.button(display_name, key=f"nav_{route_key}", use_container_width=True, type=btn_type):
                clear_stack(route_key)

        # Sign-out logic is now handled exclusively by the Topbar Profile Popover
    # ── Custom Stack Router ──────────────────────────────
    top_view = st.session_state.nav_stack[-1]
    page = top_view['page']
    props = top_view['props']

    # Render a Global Back Button if not at root
    if len(st.session_state.nav_stack) > 1:
        if st.button("← Back", key="global_back_btn"):
            pop_page()
        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    if user['role'] == 'admin':
        import views.admin_portal as admin
        if page == 'dashboard': admin.page_dashboard()
        elif page == 'onboard': admin.page_onboard()
        elif page == 'departments': admin.page_departments()
        elif page == 'users': admin.page_add_user()
        elif page == 'timetable': admin.page_timetable()
        elif page == 'student_detail': admin.page_student_detail(props)
        else: st.error("Page not found in stack.")

    elif user['role'] == 'staff':
        import views.staff_portal as staff
        if page == 'dashboard': staff.page_dashboard()
        elif page == 'attendance': staff.page_take_attendance()
        elif page == 'history': staff.page_history()
        elif page == 'students': staff.page_students()
        elif page == 'timetable': staff.page_timetable()
        elif page == 'leave': staff.page_leaves()
        elif page == 'announcements': staff.page_announcements()
        elif page == 'student_detail': staff.page_student_detail(props)
        else: st.error("Page not found in stack.")

    elif user['role'] == 'student':
        import views.student_portal as student
        if page == 'dashboard': student.page_dashboard()
        elif page == 'calendar': student.page_calendar()
        elif page == 'leave': student.page_apply_leave()
        elif page == 'status': student.page_leave_status()
        elif page == 'timetable': student.page_timetable()
        elif page == 'announcements': student.page_announcements()
        else: st.error("Page not found in stack.")


if __name__ == '__main__':
    main()