import os
import sqlite3
import subprocess
import sys
import time
import pandas as pd
import streamlit as st
from auth import init_auth_db, register_user, verify_user

st.set_page_config(
    page_title="CareFlow | Healthcare Data Platform",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = "careflow_warehouse.db"
init_auth_db()

BRAND_LOGO_SVG = (
    '<svg width="36" height="36" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<rect width="40" height="40" rx="10" fill="#162238" stroke="#0EA5E9" stroke-width="1.2"/>'
    '<path d="M8 21H14L17.5 12L22.5 28L26 17L28.5 21H32" stroke="#38BDF8" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>'
    '<circle cx="32" cy="21" r="2.2" fill="#10B981"/>'
    '</svg>'
)

# --- GLOBAL ENTERPRISE CSS (DARK SIDEBAR + MODERN LIGHT WORKSPACE) ---
st.markdown(
    """<style>
    .block-container {
        padding-top: 1.1rem;
        padding-bottom: 2.2rem;
        max-width: 1440px;
    }
    /* Dark Slate-Navy Sidebar */
    section[data-testid="stSidebar"] {
        background-color: #0D1626 !important;
        border-right: 1px solid #1E293B;
    }
    section[data-testid="stSidebar"] * {
        color: #E2E8F0;
    }
    section[data-testid="stSidebar"] hr {
        border-color: rgba(148, 163, 184, 0.2) !important;
    }
    section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
        background-color: #162238 !important;
        border-color: #26354D !important;
        color: #F8FAFC !important;
    }
    section[data-testid="stSidebar"] span[data-baseweb="tag"] {
        background-color: #0369A1 !important;
        color: #FFFFFF !important;
    }
    /* Sidebar Radio -> Clean Nav Pills */
    section[data-testid="stSidebar"] div[role="radiogroup"] > label {
        padding: 0.45rem 0.75rem;
        border-radius: 8px;
        margin-bottom: 0.18rem;
        transition: background 0.15s ease;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {
        background: rgba(56, 189, 248, 0.12);
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] > label[data-checked="true"],
    section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {
        background: linear-gradient(90deg, rgba(14, 165, 233, 0.28) 0%, rgba(14, 165, 233, 0.08) 100%);
        border-left: 3px solid #38BDF8;
    }
    section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] p {
        font-size: 0.88rem;
    }
    /* Sidebar Buttons */
    section[data-testid="stSidebar"] button {
        background-color: #162238 !important;
        border: 1px solid #26354D !important;
        color: #F8FAFC !important;
    }
    section[data-testid="stSidebar"] button[kind="primary"] {
        background: linear-gradient(90deg, #0284C7 0%, #0EA5E9 100%) !important;
        border: none !important;
    }
    /* Top Breadcrumb Bar */
    .topbar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding-bottom: 0.75rem;
        margin-bottom: 1.0rem;
        border-bottom: 1px solid #E2E8F0;
    }
    .breadcrumb {
        font-size: 0.85rem;
        color: #64748B;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    .breadcrumb strong { color: #0F172A; }
    .live-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        background: #ECFDF5;
        color: #047857;
        border: 1px solid #A7F3D0;
        padding: 0.14rem 0.6rem;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 600;
    }
    .user-top {
        font-size: 0.82rem;
        color: #334155;
        background: #F1F5F9;
        border: 1px solid #E2E8F0;
        padding: 0.25rem 0.75rem;
        border-radius: 999px;
        font-weight: 600;
    }
    /* Alert Banner */
    .alert-strip {
        background: #FFFBEB;
        border: 1px solid #FDE68A;
        border-left: 4px solid #F59E0B;
        border-radius: 10px;
        padding: 0.65rem 1rem;
        margin-bottom: 1.1rem;
        font-size: 0.86rem;
        color: #92400E;
    }
    .alert-strip-critical {
        background: #FEF2F2;
        border: 1px solid #FECACA;
        border-left: 4px solid #EF4444;
        border-radius: 10px;
        padding: 0.65rem 1rem;
        margin-bottom: 1.1rem;
        font-size: 0.86rem;
        color: #991B1B;
    }
    /* Page Header */
    .page-head-row {
        margin-bottom: 1.15rem;
    }
    .page-title {
        font-size: 1.7rem;
        font-weight: 700;
        color: #0F172A;
        letter-spacing: -0.02em;
        margin: 0;
        display: inline-block;
    }
    .table-tag {
        display: inline-block;
        background: #F1F5F9;
        color: #475569;
        border: 1px solid #E2E8F0;
        font-size: 0.74rem;
        font-weight: 600;
        padding: 0.14rem 0.55rem;
        border-radius: 6px;
        margin-left: 0.55rem;
        vertical-align: middle;
    }
    .page-subtitle {
        font-size: 0.9rem;
        color: #64748B;
        margin-top: 0.25rem;
    }
    /* Teal-Topped KPI Cards */
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 3px solid #0EA5E9;
        border-radius: 12px;
        padding: 1rem 1.1rem;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
        margin-bottom: 0.85rem;
    }
    .kpi-card-emerald { border-top-color: #10B981; }
    .kpi-label {
        font-size: 0.75rem;
        font-weight: 600;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 0.35rem;
    }
    .kpi-value {
        font-size: 1.55rem;
        font-weight: 700;
        color: #0F172A;
        letter-spacing: -0.02em;
        line-height: 1.2;
        white-space: nowrap;
    }
    .kpi-sub {
        font-size: 0.76rem;
        color: #64748B;
        margin-top: 0.35rem;
    }
    .user-card-sb {
        background: #162238;
        border: 1px solid #26354D;
        border-radius: 10px;
        padding: 0.65rem 0.85rem;
        margin: 0.5rem 0 0.75rem 0;
        font-size: 0.84rem;
    }
    .user-role-sb {
        font-size: 0.7rem;
        color: #38BDF8;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        font-weight: 600;
    }
    /* Chart Card Wrapper */
    .chart-title {
        font-size: 0.96rem;
        font-weight: 700;
        color: #0F172A;
        margin: 0.35rem 0 0.5rem 0;
    }
    #MainMenu, footer { visibility: hidden; }
    </style>""",
    unsafe_allow_html=True,
)



# --- DYNAMIC USER-SELECTABLE THEME ENGINE ---
THEMES = {
    "Midnight Navy (Default)": {
        "sidebar_bg": "#0D1626", "sidebar_border": "#1E293B",
        "accent": "#0EA5E9", "accent_soft": "rgba(14, 165, 233, 0.25)",
        "app_bg": "#F8FAFC", "card_bg": "#FFFFFF", "card_border": "#E2E8F0",
        "text_main": "#0F172A", "text_sub": "#64748B",
    },
    "Dark Mode (Obsidian)": {
        "sidebar_bg": "#090E1A", "sidebar_border": "#1E293B",
        "accent": "#38BDF8", "accent_soft": "rgba(56, 189, 248, 0.22)",
        "app_bg": "#0B1120", "card_bg": "#111827", "card_border": "#1F2937",
        "text_main": "#F8FAFC", "text_sub": "#94A3B8",
    },
    "Emerald Clinical": {
        "sidebar_bg": "#062C2B", "sidebar_border": "#0F4C4A",
        "accent": "#10B981", "accent_soft": "rgba(16, 185, 129, 0.24)",
        "app_bg": "#F4FBF8", "card_bg": "#FFFFFF", "card_border": "#D1FAE5",
        "text_main": "#064E3B", "text_sub": "#475569",
    },
    "Royal Indigo": {
        "sidebar_bg": "#1E1B4B", "sidebar_border": "#312E81",
        "accent": "#6366F1", "accent_soft": "rgba(99, 102, 241, 0.26)",
        "app_bg": "#F5F7FF", "card_bg": "#FFFFFF", "card_border": "#E0E7FF",
        "text_main": "#1E1B4B", "text_sub": "#64748B",
    },
}

active_theme_name = "Midnight Navy (Default)"
if os.path.exists(DB_PATH):
    try:
        _c = sqlite3.connect(DB_PATH)
        _r = _c.execute("SELECT setting_value FROM app_settings WHERE setting_key = 'ui_theme'").fetchone()
        _c.close()
        if _r and _r[0] in THEMES:
            active_theme_name = _r[0]
    except Exception:
        pass

T = THEMES[active_theme_name]
st.markdown(
    f"""<style>
    .stApp {{ background-color: {T['app_bg']} !important; }}
    section[data-testid="stSidebar"] {{
        background-color: {T['sidebar_bg']} !important;
        border-right: 1px solid {T['sidebar_border']} !important;
    }}
    section[data-testid="stSidebar"] div[role="radiogroup"] > label[data-checked="true"],
    section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {{
        background: linear-gradient(90deg, {T['accent_soft']} 0%, transparent 100%) !important;
        border-left: 3px solid {T['accent']} !important;
    }}
    section[data-testid="stSidebar"] button[kind="primary"] {{
        background: {T['accent']} !important;
        border: none !important;
    }}
    .kpi-card {{
        background: {T['card_bg']} !important;
        border-color: {T['card_border']} !important;
        border-top: 3px solid {T['accent']} !important;
    }}
    .kpi-value, .page-title, .chart-title, .breadcrumb strong {{
        color: {T['text_main']} !important;
    }}
    .kpi-label, .kpi-sub, .page-subtitle, .breadcrumb {{
        color: {T['text_sub']} !important;
    }}
    .user-top {{
        background: {T['card_bg']} !important;
        border-color: {T['card_border']} !important;
        color: {T['text_main']} !important;
    }}
    .table-tag {{
        background: {T['card_bg']} !important;
        border-color: {T['card_border']} !important;
        color: {T['accent']} !important;
    }}
    </style>""",
    unsafe_allow_html=True,
)

@st.cache_data(ttl=60, show_spinner=False)


def get_setting(key: str, default: str = "") -> str:
    if not os.path.exists(DB_PATH):
        return default
    conn = sqlite3.connect(DB_PATH)
    try:
        row = conn.execute("SELECT setting_value FROM app_settings WHERE setting_key = ?", (key,)).fetchone()
        return row[0] if row else default
    except Exception:
        return default
    finally:
        conn.close()


def save_setting(key: str, value: str, updated_by: str) -> None:
    if not os.path.exists(DB_PATH):
        return
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            "INSERT OR REPLACE INTO app_settings (setting_key, setting_value, updated_by, updated_at) VALUES (?, ?, ?, CURRENT_TIMESTAMP)",
            (key, str(value), updated_by),
        )
        conn.commit()
    finally:
        conn.close()

def log_audit_event(username: str, role: str, action: str, details: str = "") -> None:
    if not os.path.exists(DB_PATH):
        return
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            "INSERT INTO app_audit_log (username, role, action, details) VALUES (?, ?, ?, ?)",
            (username, role, action, details),
        )
        conn.commit()
    finally:
        conn.close()


def change_user_password(username: str, new_password: str) -> tuple[bool, str]:
    import hashlib
    if len(new_password) < 6:
        return False, "Password must be at least 6 characters."
    salt = os.urandom(16).hex()
    pwd_hash = hashlib.sha256((salt + new_password).encode("utf-8")).hexdigest()
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            "UPDATE app_users SET password_hash = ?, salt = ? WHERE username = ?",
            (pwd_hash, salt, username),
        )
        conn.commit()
        return True, "Password updated successfully."
    except Exception as e:
        return False, f"Update failed: {e}"
    finally:
        conn.close()

@st.cache_data(ttl=60, show_spinner=False)
def load_table(query: str) -> pd.DataFrame:
    if not os.path.exists(DB_PATH):
        return pd.DataFrame()
    conn = sqlite3.connect(DB_PATH)
    try:
        return pd.read_sql(query, conn)
    except Exception:
        return pd.DataFrame()
    finally:
        conn.close()


def format_inr(amount: float) -> str:
    """Formats numbers concisely so KPI cards never truncate with '...'."""
    if amount >= 10_000_000:
        return f"₹{amount / 10_000_000:.2f} Cr"
    if amount >= 100_000:
        return f"₹{amount / 100_000:.2f} L"
    return f"₹{amount:,.0f}"


def kpi_card(label: str, value: str, sub: str, emerald: bool = False) -> None:
    cls = "kpi-card kpi-card-emerald" if emerald else "kpi-card"
    st.markdown(
        f'<div class="{cls}">'
        f'<div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div>'
        f'<div class="kpi-sub">{sub}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str, tag: str | None = None) -> None:
    tag_html = f'<span class="table-tag">{tag}</span>' if tag else ""
    st.markdown(
        f'<div class="page-head-row">'
        f'<div class="page-title">{title}</div>{tag_html}'
        f'<div class="page-subtitle">{subtitle}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


# --- SESSION STATE ---
if "user" not in st.session_state:
    st.session_state.user = None


# --- APP SPLASH SCREEN (LOGO ONLY -> AUTO-TRANSITION TO LOGIN) ---
if "splash_done" not in st.session_state:
    st.session_state.splash_done = False

if st.session_state.user is None and not st.session_state.splash_done:
    st.markdown(
        """<style>
        header[data-testid="stHeader"], section[data-testid="stSidebar"] { display: none !important; }
        .stApp { background: linear-gradient(160deg, #0D1626 0%, #0C4A6E 100%) !important; }
        .splash-wrap {
            height: 82vh;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            gap: 1rem;
        }
        .splash-logo {
            transform: scale(2.1);
            margin-bottom: 1.4rem;
            animation: careflowPulse 1.4s ease-in-out infinite;
        }
        .splash-name {
            font-size: 2.2rem;
            font-weight: 700;
            color: #FFFFFF;
            letter-spacing: -0.02em;
            line-height: 1.1;
        }
        .splash-tag {
            font-size: 0.78rem;
            color: #7DD3FC;
            text-transform: uppercase;
            letter-spacing: 0.16em;
            font-weight: 600;
        }
        .splash-bar {
            width: 140px;
            height: 3px;
            background: rgba(255, 255, 255, 0.18);
            border-radius: 999px;
            overflow: hidden;
            margin-top: 0.75rem;
        }
        .splash-bar-fill {
            width: 100%;
            height: 100%;
            background: linear-gradient(90deg, #38BDF8, #10B981);
            animation: careflowLoad 1.8s ease-in-out forwards;
            transform-origin: left;
        }
        @keyframes careflowPulse {
            0%, 100% { transform: scale(2.1); opacity: 1; }
            50% { transform: scale(2.24); opacity: 0.88; }
        }
        @keyframes careflowLoad {
            0% { transform: scaleX(0); }
            100% { transform: scaleX(1); }
        }
        </style>""",
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="splash-wrap">'
        f'<div class="splash-logo">{BRAND_LOGO_SVG}</div>'
        f'<div class="splash-name">CareFlow</div>'
        f'<div class="splash-tag">Healthcare Data Platform</div>'
        f'<div class="splash-bar"><div class="splash-bar-fill"></div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )
    time.sleep(2.0)
    st.session_state.splash_done = True
    st.rerun()

# --- SPLIT-SCREEN LOGIN / REGISTER ---
if st.session_state.user is None:
    st.markdown(
        """<style>
        .login-split-left {
            background: linear-gradient(160deg, #0D1626 0%, #0C4A6E 100%);
            border-radius: 16px;
            padding: 2.6rem 2.4rem;
            color: #F8FAFC;
            min-height: 440px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            box-shadow: 0 18px 40px rgba(15, 23, 42, 0.16);
        }
        .login-hero-heading {
            font-size: 2rem;
            font-weight: 700;
            line-height: 1.18;
            letter-spacing: -0.025em;
            margin: 1.6rem 0 0.85rem 0;
            color: #FFFFFF;
        }
        .login-hero-copy {
            font-size: 0.95rem;
            color: #CBD5E1;
            line-height: 1.55;
            margin-bottom: 1.6rem;
        }
        .login-feature-list {
            border-top: 1px solid rgba(255, 255, 255, 0.14);
            padding-top: 1.1rem;
            font-size: 0.86rem;
            color: #E2E8F0;
            line-height: 1.9;
        }
        .login-feature-dot { color: #38BDF8; font-weight: 700; margin-right: 0.45rem; }
        .login-right-head { margin: 0.6rem 0 0.25rem 0; font-size: 1.45rem; font-weight: 700; color: #0F172A; }
        .login-right-sub { font-size: 0.88rem; color: #64748B; margin-bottom: 1.1rem; }
        .demo-box {
            background: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-radius: 10px;
            padding: 0.65rem 0.85rem;
            margin-top: 0.8rem;
            font-size: 0.8rem;
            color: #475569;
        }
        </style>""",
        unsafe_allow_html=True,
    )
    _, outer_col, _ = st.columns([0.15, 2.7, 0.15])
    with outer_col:
        left_col, _, right_col = st.columns([1.15, 0.12, 1.0])
        with left_col:
            left_html = (
                '<div class="login-split-left">'
                '<div>'
                '<div style="display:flex;align-items:center;gap:0.7rem;">'
                f'{BRAND_LOGO_SVG}'
                '<div>'
                '<div style="font-size:1.3rem;font-weight:700;color:#FFFFFF;line-height:1.1;">CareFlow</div>'
                '<div style="font-size:0.7rem;color:#7DD3FC;text-transform:uppercase;letter-spacing:0.08em;font-weight:600;">Healthcare Data Platform</div>'
                '</div></div>'
                '<div class="login-hero-heading">Clinical data governance, built for scale.</div>'
                '<div class="login-hero-copy">Unified Medallion ETL pipeline, automated PII protection, zero-variance billing reconciliation, and real-time operational analytics.</div>'
                '</div>'
                '<div class="login-feature-list">'
                '<div><span class="login-feature-dot">&#9679;</span>Bronze &rarr; Silver &rarr; Gold Medallion Architecture</div>'
                '<div><span class="login-feature-dot">&#9679;</span>Automated Data Quality &amp; IQR Anomaly Detection</div>'
                '<div><span class="login-feature-dot">&#9679;</span>Salted SHA-256 Auth &amp; Role-Based Access Control</div>'
                '</div></div>'
            )
            st.markdown(left_html, unsafe_allow_html=True)

        with right_col:
            st.markdown(
                '<div class="login-right-head">Welcome back</div>'
                '<div class="login-right-sub">Sign in with your CareFlow workspace credentials.</div>',
                unsafe_allow_html=True,
            )
            auth_t1, auth_t2 = st.tabs(["Sign In", "Create Account"])
            with auth_t1:
                with st.form("login_form"):
                    username = st.text_input("Username", placeholder="admin")
                    password = st.text_input("Password", type="password", placeholder="Enter password")
                    if st.form_submit_button("Sign In", type="primary", width="stretch"):
                        user = verify_user(username, password)
                        if user:
                            st.session_state.user = user
                            st.rerun()
                        else:
                            st.error("Invalid username or password.")
                st.markdown(
                    '<div class="demo-box">'
                    '<strong>Demo Accounts</strong><br>'
                    'Admin: <code>admin</code> / <code>admin123</code> &nbsp;|&nbsp; '
                    'Engineer: <code>engineer</code> / <code>eng123</code> &nbsp;|&nbsp; '
                    'Analyst: <code>analyst</code> / <code>analyst123</code>'
                    '</div>',
                    unsafe_allow_html=True,
                )
            with auth_t2:
                with st.form("register_form"):
                    reg_name = st.text_input("Full Name")
                    reg_user = st.text_input("Username")
                    reg_role = st.selectbox("Role", ["analyst", "data_engineer"])
                    reg_pwd = st.text_input("Password (min 6 characters)", type="password")
                    if st.form_submit_button("Create Account", width="stretch"):
                        ok, msg = register_user(reg_user, reg_name, reg_pwd, reg_role)
                        if ok:
                            st.success(msg)
                        else:
                            st.error(msg)
    st.stop()


# --- AUTHENTICATED SIDEBAR ---
current_user = st.session_state.user
can_run_etl = current_user["role"] in ("admin", "data_engineer")
is_admin = current_user["role"] == "admin"

with st.sidebar:
    brand_html = (
        '<div style="display:flex;align-items:center;gap:0.7rem;margin-bottom:1.1rem;">'
        f'{BRAND_LOGO_SVG}'
        '<div>'
        '<div style="font-size:1.25rem;font-weight:700;color:#FFFFFF;line-height:1.1;">CareFlow</div>'
        '<div style="font-size:0.66rem;color:#7DD3FC;text-transform:uppercase;letter-spacing:0.08em;font-weight:600;">Healthcare Data Platform</div>'
        '</div></div>'
    )
    st.markdown(brand_html, unsafe_allow_html=True)

    page = st.radio(
        "Navigation",
        [
            "Executive Overview",
            "Clinical Operations",
            "Workforce & Payroll",
            "Treatments & Tariffs",
            "Quality & Anomalies",
            "Privacy & PII",
            "Pipeline Runs & SQL",
            "Architecture",
            "Settings & Audit",
        ],
        label_visibility="collapsed",
    )

    st.divider()
    st.markdown('<div style="font-size:0.72rem;font-weight:700;color:#94A3B8;text-transform:uppercase;letter-spacing:0.08em;margin-bottom:0.4rem;">Global Filters</div>', unsafe_allow_html=True)
    branch_df = load_table("SELECT DISTINCT hospital_branch FROM fact_billing ORDER BY hospital_branch")
    branch_options = branch_df["hospital_branch"].tolist() if not branch_df.empty else []
    selected_branches = st.multiselect("Hospital Branch", options=branch_options, default=branch_options)
    depts_df = load_table("SELECT DISTINCT department FROM fact_billing ORDER BY department")
    dept_options = depts_df["department"].tolist() if not depts_df.empty else []
    selected_depts = st.multiselect("Department", options=dept_options, default=dept_options)
    status_options = ["PAID", "PENDING", "INSURANCE_REVIEW"]
    selected_statuses = st.multiselect("Payment Status", options=status_options, default=status_options)

    if can_run_etl:
        st.divider()
        st.markdown('<div style="font-size:0.72rem;font-weight:700;color:#94A3B8;text-transform:uppercase;letter-spacing:0.08em;margin-bottom:0.4rem;">Pipeline Actions</div>', unsafe_allow_html=True)
        if is_admin and st.button("Generate Raw Data", width="stretch"):
            with st.spinner("Generating synthetic hospital CSVs..."):
                res = subprocess.run([sys.executable, "src/generate_data.py"], capture_output=True, text=True)
                if res.returncode == 0:
                    st.success("Raw data generated.")
                else:
                    st.error(res.stderr or "Generation failed.")
        if st.button("Run ETL Pipeline", type="primary", width="stretch"):
            with st.spinner("Running Medallion ETL..."):
                res = subprocess.run([sys.executable, "src/etl_pipeline.py"], capture_output=True, text=True)
                if res.returncode == 0:
                    st.cache_data.clear()
                    st.success("Pipeline completed.")
                    st.rerun()
                else:
                    st.error(res.stderr or "ETL run failed.")

    st.divider()
    st.markdown(
        f'<div class="user-card-sb">'
        f'<strong style="color:#FFFFFF;">{current_user["full_name"]}</strong><br>'
        f'<span class="user-role-sb">{current_user["role"]}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )
    if st.button("Sign Out", width="stretch"):
        st.session_state.user = None
        st.rerun()


# --- LOAD DATA ---
runs_df = load_table("SELECT * FROM etl_run_logs ORDER BY start_time DESC")
if runs_df.empty:
    render_page_header("CareFlow Platform", "Warehouse awaiting initial load.")
    st.warning("No ETL runs found yet. Use the left sidebar to generate raw data and run the pipeline.")
    st.stop()

latest = runs_df.iloc[0]

# --- TOP BREADCRUMB BAR ---
st.markdown(
    f'<div class="topbar">'
    f'<div class="breadcrumb">Platform &nbsp;/&nbsp; <strong>{page}</strong> &nbsp; '
    f'<span class="live-pill">&#9679; Live &middot; Warehouse Ready</span></div>'
    f'<div class="user-top">{current_user["full_name"]} ({current_user["role"]})</div>'
    f'</div>',
    unsafe_allow_html=True,
)

# --- COMPACT ALERT STRIP ---
latest_alerts = load_table(
    f"SELECT severity, alert_type, message FROM etl_alerts WHERE run_id = '{latest['run_id']}'"
)
if not latest_alerts.empty:
    for _, al in latest_alerts.iterrows():
        cls = "alert-strip-critical" if al["severity"] == "CRITICAL" else "alert-strip"
        st.markdown(
            f'<div class="{cls}"><strong>{al["alert_type"]}</strong> &middot; {al["message"]}</div>',
            unsafe_allow_html=True,
        )


billing_df = load_table(
    """
    SELECT f.*, d.specialty_group, p.masked_name, p.age_group, p.city
    FROM fact_billing f
    LEFT JOIN dim_department d ON f.department = d.department_name
    LEFT JOIN dim_patient p ON f.patient_id = p.patient_id
    """
)
if not billing_df.empty and selected_branches:
    billing_df = billing_df[billing_df["hospital_branch"].isin(selected_branches)]
if not billing_df.empty and selected_depts:
    billing_df = billing_df[billing_df["department"].isin(selected_depts)]
if not billing_df.empty and selected_statuses:
    billing_df = billing_df[billing_df["payment_status"].isin(selected_statuses)]

# --- NOTIFICATION CENTER (BELL POPOVER) ---
notif_col1, notif_col2 = st.columns([5.2, 1.0])
with notif_col2:
    with st.popover("Notifications"):
        st.markdown("**Active Alerts & Anomalies**")
        if latest_alerts.empty:
            st.success("No active pipeline alerts.")
        else:
            for _, al in latest_alerts.iterrows():
                st.warning(f"**{al['alert_type']}**: {al['message']}")
        if not billing_df.empty:
            q1_n = billing_df.groupby("department")["bill_amount"].transform(lambda s: s.quantile(0.25))
            q3_n = billing_df.groupby("department")["bill_amount"].transform(lambda s: s.quantile(0.75))
            iqr_cnt = int((billing_df["bill_amount"] > (q3_n + 1.5 * (q3_n - q1_n))).sum())
            st.info(f"IQR High-Bill Outliers: **{iqr_cnt}** claims flagged for review.")



# ==============================================================================
# PAGE 1: EXECUTIVE OVERVIEW
# ==============================================================================
if page == "Executive Overview":
    render_page_header(
        "Executive Overview",
        "Medallion pipeline health, zero-variance billing reconciliation, and department revenue.",
        tag="fact_billing",
    )
    # 1. Role-Specific Demo Tour Banner
    role_tips = {
        "admin": "Role: <strong>admin</strong> — Full access: Generate raw data, run ETL pipelines, execute read-only SQL, and export audit CSVs.",
        "data_engineer": "Role: <strong>data_engineer</strong> — Pipeline access: Run incremental ETL, inspect logs, execute read-only SQL, and view all analytics.",
        "analyst": "Role: <strong>analyst</strong> — Read-only access: Explore dashboards, filter departments, and download clean CSV reports. ETL triggers & SQL console are restricted.",
    }
    st.markdown(
        f'<div style="background:#EFF6FF;border:1px solid #BFDBFE;border-left:4px solid #2563EB;border-radius:8px;padding:0.55rem 0.9rem;margin-bottom:0.9rem;font-size:0.84rem;color:#1E3A8A;">'
        f'{role_tips.get(current_user["role"], role_tips["analyst"])}'
        f'</div>',
        unsafe_allow_html=True,
    )

    # 2. Interactive Global Search Bar (Patient / Claim)
    search_exec = st.text_input(
        "Search Claims / Patients",
        placeholder="Type claim_id (e.g., CLM-5042), patient_id (e.g., P-1012), or department...",
        key="exec_search",
    ).strip().lower()
    exec_df = billing_df.copy()
    if search_exec and not exec_df.empty:
        exec_df = exec_df[
            exec_df["claim_id"].astype(str).str.lower().str.contains(search_exec, na=False)
            | exec_df["patient_id"].astype(str).str.lower().str.contains(search_exec, na=False)
            | exec_df["department"].astype(str).str.lower().str.contains(search_exec, na=False)
            | exec_df["masked_name"].astype(str).str.lower().str.contains(search_exec, na=False)
        ]
        st.caption(f"Showing **{len(exec_df):,}** matching records for `{search_exec}`")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card("Raw Rows (Bronze)", f"{int(latest['rows_read']):,}", "Ingested from CSV")
    with c2:
        kpi_card("Clean Rows (Gold)", f"{int(latest['rows_loaded']):,}", "Loaded to SQLite", emerald=True)
    with c3:
        kpi_card("Quarantined", f"{int(latest['rows_rejected']):,}", "Flagged for audit")
    with c4:
        kpi_card("Billing Variance", f"₹{latest['variance']:,.2f}", f"Status: {latest['status']}", emerald=(latest["variance"] == 0))

    if not exec_df.empty:
        dept_summary = (
            exec_df.groupby(["department", "specialty_group"], as_index=False)
            .agg(
                encounters=("claim_id", "count"),
                avg_stay_days=("length_of_stay_days", "mean"),
                total_billing=("bill_amount", "sum"),
            )
            .sort_values("total_billing", ascending=False)
        )
        dept_summary["avg_stay_days"] = dept_summary["avg_stay_days"].round(1)
        dept_summary["total_billing"] = dept_summary["total_billing"].round(2)

        col1, col2 = st.columns(2)
        with col1:
            st.markdown('<div class="chart-title">Total Billing by Department (INR)</div>', unsafe_allow_html=True)
            st.bar_chart(dept_summary.set_index("department")["total_billing"], color="#0EA5E9")
        with col2:
            st.markdown('<div class="chart-title">Average Length of Stay (Days)</div>', unsafe_allow_html=True)
            st.bar_chart(dept_summary.set_index("department")["avg_stay_days"], color="#0284C7")

        # 3. Insurance Claims Aging & Pending Payment Tracker
        st.divider()
        st.markdown('<div class="chart-title">Insurance Claims Aging & Pending Payment Tracker</div>', unsafe_allow_html=True)
        unpaid_df = exec_df[exec_df["payment_status"].isin(["PENDING", "INSURANCE_REVIEW"])].copy()
        if unpaid_df.empty:
            st.success("All filtered claims are paid.")
        else:
            ref_date = pd.to_datetime(exec_df["discharge_date"]).max()
            unpaid_df["days_pending"] = (ref_date - pd.to_datetime(unpaid_df["discharge_date"])).dt.days.clip(lower=0)
            unpaid_df["aging_bucket"] = pd.cut(
                unpaid_df["days_pending"],
                bins=[-1, 30, 60, 10000],
                labels=["0-30 Days", "31-60 Days", "60+ Days"],
            )
            aging_summary = (
                unpaid_df.groupby("aging_bucket", observed=False, as_index=False)
                .agg(unpaid_claims=("claim_id", "count"), pending_amount=("bill_amount", "sum"))
            )
            aging_summary["pending_amount"] = aging_summary["pending_amount"].round(2)
            ag1, ag2 = st.columns([1.2, 1.0])
            with ag1:
                st.bar_chart(aging_summary.set_index("aging_bucket")["pending_amount"], color="#F59E0B")
            with ag2:
                st.dataframe(aging_summary, width="stretch", hide_index=True)

        st.divider()
        st.markdown('<div class="chart-title">Department Summary</div>', unsafe_allow_html=True)
        st.dataframe(dept_summary, width="stretch", hide_index=True)

        st.markdown('<div class="chart-title">Encounter Explorer (Top 100)</div>', unsafe_allow_html=True)
        st.dataframe(
            exec_df[["claim_id", "patient_id", "masked_name", "department", "admission_date", "discharge_date", "length_of_stay_days", "bill_amount", "payment_status"]].head(100),
            width="stretch",
            hide_index=True,
        )

        st.download_button(
            "Download Clean Billing CSV",
            data=exec_df.to_csv(index=False).encode("utf-8"),
            file_name="careflow_clean_billing.csv",
            mime="text/csv",
        )

# ==============================================================================
# PAGE 2: CLINICAL OPERATIONS
# ==============================================================================
elif page == "Clinical Operations":
    render_page_header(
        "Clinical Operations",
        "30-day readmissions (SQL LAG), monthly trends, bed occupancy, and billing per doctor.",
        tag="dim_ward_capacity",
    )
    wm_df = load_table("SELECT * FROM pipeline_watermarks WHERE pipeline_name = 'billing_claims'")
    if not wm_df.empty:
        st.caption(f"Incremental Watermark (`last_processed_date`): **{wm_df.iloc[0]['last_processed_date']}** (updated {wm_df.iloc[0]['updated_at']})")

    readm_sql = """
    WITH ordered_visits AS (
        SELECT patient_id, claim_id, department, admission_date,
               LAG(discharge_date) OVER (PARTITION BY patient_id ORDER BY admission_date) AS prev_discharge_date
        FROM fact_billing
    ),
    flagged AS (
        SELECT department,
               CASE WHEN prev_discharge_date IS NOT NULL AND (julianday(admission_date) - julianday(prev_discharge_date)) BETWEEN 0 AND 30 THEN 1 ELSE 0 END AS is_readmission_30d
        FROM ordered_visits
    )
    SELECT department, COUNT(*) AS total_encounters, SUM(is_readmission_30d) AS readmissions_30d,
           ROUND(100.0 * SUM(is_readmission_30d) / COUNT(*), 1) AS readmission_rate_pct
    FROM flagged GROUP BY department ORDER BY readmission_rate_pct DESC
    """
    readm_df = load_table(readm_sql)
    if not readm_df.empty:
        if selected_depts:
            readm_df = readm_df[readm_df["department"].isin(selected_depts)]
        st.markdown('<div class="chart-title">30-Day Readmission Rate by Department (%)</div>', unsafe_allow_html=True)
        st.bar_chart(readm_df.set_index("department")["readmission_rate_pct"], color="#0EA5E9")
        st.dataframe(readm_df, width="stretch", hide_index=True)

    trend_df = load_table("SELECT SUBSTR(admission_date, 1, 7) AS month, COUNT(claim_id) AS encounters, ROUND(SUM(bill_amount), 2) AS total_revenue FROM fact_billing GROUP BY SUBSTR(admission_date, 1, 7) ORDER BY month")
    if not trend_df.empty:
        tc1, tc2 = st.columns(2)
        with tc1:
            st.markdown('<div class="chart-title">Monthly Revenue Trend (INR)</div>', unsafe_allow_html=True)
            st.line_chart(trend_df.set_index("month")["total_revenue"], color="#0EA5E9")
        with tc2:
            st.markdown('<div class="chart-title">Monthly Encounter Volume</div>', unsafe_allow_html=True)
            st.line_chart(trend_df.set_index("month")["encounters"], color="#10B981")

    bed_df = load_table("SELECT * FROM dim_ward_capacity ORDER BY occupancy_pct DESC")
    if not bed_df.empty:
        if selected_depts:
            bed_df = bed_df[bed_df["department"].isin(selected_depts)]
        st.markdown('<div class="chart-title">Bed Occupancy & ICU Utilization</div>', unsafe_allow_html=True)
        b1, b2, b3, b4 = st.columns(4)
        with b1: kpi_card("Total Beds", f"{int(bed_df['total_beds'].sum()):,}", "Hospital capacity")
        with b2: kpi_card("Occupied", f"{int(bed_df['occupied_beds'].sum()):,}", "Active inpatients")
        with b3: kpi_card("Available", f"{int(bed_df['available_beds'].sum()):,}", "Ready for admit", emerald=True)
        with b4: kpi_card("Avg Occupancy", f"{bed_df['occupancy_pct'].mean():.1f}%", "Across selected wards")
        st.dataframe(bed_df, width="stretch", hide_index=True)


# ==============================================================================
# PAGE 3: WORKFORCE & PAYROLL
# ==============================================================================
elif page == "Workforce & Payroll":
    render_page_header(
        "Workforce & Payroll",
        "Doctor directory, staff compensation breakdown, and department payroll vs. billing.",
        tag="dim_staff & fact_payroll",
    )
    staff_df = load_table(
        """
        SELECT s.*, p.base_salary, p.allowances, p.bonus, p.total_monthly_pay, p.annual_cost_est, p.pay_month
        FROM dim_staff s
        LEFT JOIN fact_payroll p ON s.emp_id = p.emp_id
        """
    )
    if staff_df.empty:
        st.warning("No workforce data found. Run `python src/load_staff_payroll.py`.")
    else:
        if selected_depts:
            staff_df = staff_df[staff_df["department"].isin(selected_depts)]

        search_wf = st.text_input(
            "Search Doctors / Staff",
            placeholder="Type doctor name, emp_id (e.g., EMP-1005), designation, or department...",
            key="workforce_search",
        ).strip().lower()
        if search_wf:
            staff_df = staff_df[
                staff_df["full_name"].astype(str).str.lower().str.contains(search_wf, na=False)
                | staff_df["emp_id"].astype(str).str.lower().str.contains(search_wf, na=False)
                | staff_df["designation"].astype(str).str.lower().str.contains(search_wf, na=False)
                | staff_df["department"].astype(str).str.lower().str.contains(search_wf, na=False)
            ]
            st.caption(f"Showing **{len(staff_df):,}** matching staff records for `{search_wf}`")

        docs_df = staff_df[staff_df["category"] == "Doctor"]
        monthly_total = float(staff_df["total_monthly_pay"].sum())
        annual_total = float(staff_df["annual_cost_est"].sum())

        m1, m2, m3, m4 = st.columns(4)
        with m1: kpi_card("Total Staff", f"{len(staff_df):,}", "Active workforce")
        with m2: kpi_card("Doctors", f"{len(docs_df):,}", "Full-time physicians", emerald=True)
        with m3: kpi_card("Monthly Payroll", format_inr(monthly_total), f"Exact: ₹{monthly_total:,.0f}")
        with m4: kpi_card("Est. Annual Payroll", format_inr(annual_total), "Projected annual cost", emerald=True)

        sc1, sc2 = st.columns(2)
        with sc1:
            st.markdown('<div class="chart-title">Monthly Salary Spend by Role (INR)</div>', unsafe_allow_html=True)
            role_pay = staff_df.groupby("category", as_index=False)["total_monthly_pay"].sum().sort_values("total_monthly_pay", ascending=False)
            st.bar_chart(role_pay.set_index("category")["total_monthly_pay"], color="#0EA5E9", horizontal=True)
        with sc2:
            st.markdown('<div class="chart-title">Monthly Salary Spend by Department (INR)</div>', unsafe_allow_html=True)
            dept_pay = staff_df.groupby("department", as_index=False)["total_monthly_pay"].sum().sort_values("total_monthly_pay", ascending=False)
            st.bar_chart(dept_pay.set_index("department")["total_monthly_pay"], color="#0284C7")

        sub1, sub2, sub3 = st.tabs(["Doctors Directory", "All Staff & Salaries", "Payroll vs. Billing"])
        with sub1:
            st.dataframe(
                docs_df[["emp_id", "full_name", "designation", "department", "experience_yrs", "shift", "total_monthly_pay", "status"]].sort_values("total_monthly_pay", ascending=False),
                width="stretch", hide_index=True,
            )
        with sub2:
            role_filter = st.selectbox("Staff Category", options=["All"] + sorted(staff_df["category"].unique().tolist()))
            view_staff = staff_df if role_filter == "All" else staff_df[staff_df["category"] == role_filter]
            st.dataframe(
                view_staff[["emp_id", "full_name", "category", "designation", "department", "shift", "base_salary", "allowances", "bonus", "total_monthly_pay", "status"]],
                width="stretch", hide_index=True,
            )
            st.download_button(
                "Download Staff & Payroll CSV",
                data=view_staff.to_csv(index=False).encode("utf-8"),
                file_name="careflow_staff_payroll.csv",
                mime="text/csv",
            )
        with sub3:
            bill_by_dept = billing_df.groupby("department", as_index=False)["bill_amount"].sum().rename(columns={"bill_amount": "valid_billing"}) if not billing_df.empty else pd.DataFrame(columns=["department", "valid_billing"])
            pay_by_dept = staff_df.groupby("department", as_index=False).agg(headcount=("emp_id", "count"), monthly_payroll=("total_monthly_pay", "sum"))
            comp_df = pd.merge(pay_by_dept, bill_by_dept, on="department", how="left").fillna(0)
            comp_df["net_after_monthly_payroll"] = comp_df["valid_billing"] - comp_df["monthly_payroll"]
            st.dataframe(comp_df.sort_values("monthly_payroll", ascending=False), width="stretch", hide_index=True)


# ==============================================================================
# PAGE: HOSPITAL PHOTOS, TREATMENTS & RATE CARD
# ==============================================================================
elif page == "Treatments & Tariffs":
    render_page_header(
        "Hospital Facilities, Treatments & Rate Card",
        "Clinical infrastructure showcase, department treatment packages, and standard tariff schedule (INR).",
        tag="dim_treatment_tariffs",
    )

    # --- SECTION 1: HOSPITAL FACILITIES & CLINICAL GALLERY ---
    st.markdown('<div class="chart-title">Hospital Infrastructure &amp; Clinical Centers</div>', unsafe_allow_html=True)

    facility_cards = [
        {
            "title": "Cardiac Cath Lab & Heart Institute",
            "dept": "Cardiology",
            "meta": "24x7 Primary Angioplasty ? Hybrid OT ? 40-Bed Cardiac ICU",
            "svg": (
                '<svg width="100%" height="130" viewBox="0 0 360 130" xmlns="http://www.w3.org/2000/svg">'
                '<defs><linearGradient id="g1" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#0D1626"/><stop offset="100%" stop-color="#0369A1"/></linearGradient></defs>'
                '<rect width="360" height="130" rx="10" fill="url(#g1)"/>'
                '<path d="M24 72 H95 L112 36 L132 102 L150 54 L164 72 H225" stroke="#38BDF8" stroke-width="3.2" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
                '<path d="M285 45 C277 35 260 37 260 52 C260 68 285 83 285 83 C285 83 310 68 310 52 C310 37 293 35 285 45 Z" fill="#10B981" opacity="0.9"/>'
                '<text x="24" y="114" fill="#BAE6FD" font-size="11" font-weight="600">CARDIAC SCIENCES ? CATH LAB SUITE 01</text>'
                '</svg>'
            ),
        },
        {
            "title": "Robotic Orthopedics & Joint Center",
            "dept": "Orthopedics",
            "meta": "Computer-Navigated Arthroplasty ? Sports Rehab Unit",
            "svg": (
                '<svg width="100%" height="130" viewBox="0 0 360 130" xmlns="http://www.w3.org/2000/svg">'
                '<defs><linearGradient id="g2" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#0F172A"/><stop offset="100%" stop-color="#0F766E"/></linearGradient></defs>'
                '<rect width="360" height="130" rx="10" fill="url(#g2)"/>'
                '<circle cx="280" cy="62" r="34" stroke="#5EEAD4" stroke-width="2.5" fill="none" stroke-dasharray="6 4"/>'
                '<circle cx="280" cy="62" r="16" fill="#14B8A6" opacity="0.85"/>'
                '<rect x="26" y="34" width="145" height="10" rx="5" fill="#99F6E4" opacity="0.85"/>'
                '<rect x="26" y="54" width="110" height="10" rx="5" fill="#5EEAD4" opacity="0.65"/>'
                '<rect x="26" y="74" width="130" height="10" rx="5" fill="#2DD4BF" opacity="0.45"/>'
                '<text x="24" y="114" fill="#CCFBF1" font-size="11" font-weight="600">ORTHOPEDICS ? JOINT &amp; SPINE WING</text>'
                '</svg>'
            ),
        },
        {
            "title": "Precision Oncology & Neuro Critical Care",
            "dept": "Oncology / Neurology",
            "meta": "3T MRI ? Linear Accelerator ? Neuro-Monitoring ICU",
            "svg": (
                '<svg width="100%" height="130" viewBox="0 0 360 130" xmlns="http://www.w3.org/2000/svg">'
                '<defs><linearGradient id="g3" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#1E1B4B"/><stop offset="100%" stop-color="#1D4ED8"/></linearGradient></defs>'
                '<rect width="360" height="130" rx="10" fill="url(#g3)"/>'
                '<circle cx="282" cy="62" r="32" stroke="#93C5FD" stroke-width="2.5" fill="none"/>'
                '<path d="M266 62 H298 M282 46 V78" stroke="#38BDF8" stroke-width="3" stroke-linecap="round"/>'
                '<rect x="26" y="36" width="165" height="44" rx="8" fill="rgba(255,255,255,0.1)" stroke="#60A5FA" stroke-width="1.2"/>'
                '<text x="40" y="62" fill="#FFFFFF" font-size="13" font-weight="700">3T MRI &amp; LINAC</text>'
                '<text x="24" y="114" fill="#DBEAFE" font-size="11" font-weight="600">ONCOLOGY &amp; NEURO DIAGNOSTICS</text>'
                '</svg>'
            ),
        },
    ]

    fc1, fc2, fc3 = st.columns(3)
    for col, card in zip([fc1, fc2, fc3], facility_cards):
        with col:
            st.markdown(
                f'<div style="background:#FFFFFF;border:1px solid #E2E8F0;border-radius:12px;padding:0.85rem;box-shadow:0 2px 6px rgba(15,23,42,0.04);margin-bottom:0.8rem;">'
                f'{card["svg"]}'
                f'<div style="font-size:1.0rem;font-weight:700;color:#0F172A;margin-top:0.65rem;">{card["title"]}</div>'
                f'<div style="font-size:0.78rem;color:#0284C7;font-weight:600;margin-top:0.15rem;">{card["dept"]}</div>'
                f'<div style="font-size:0.8rem;color:#64748B;margin-top:0.25rem;">{card["meta"]}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    # Optional Real Hospital Photo Gallery & Uploader (assets/treatments/)
    os.makedirs("assets/treatments", exist_ok=True)
    uploaded_photos = sorted(
        [f for f in os.listdir("assets/treatments") if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
    )
    if uploaded_photos:
        st.markdown('<div class="chart-title">Uploaded Facility &amp; Treatment Photos</div>', unsafe_allow_html=True)
        p_cols = st.columns(min(len(uploaded_photos), 4))
        for idx, fname in enumerate(uploaded_photos):
            with p_cols[idx % 4]:
                st.image(os.path.join("assets/treatments", fname), caption=os.path.splitext(fname)[0].replace("_", " ").title(), width="stretch")

    if can_run_etl:
        with st.expander("Upload Hospital / Treatment Photo"):
            photo_file = st.file_uploader("Upload JPG/PNG photo of ward, equipment, or treatment room", type=["png", "jpg", "jpeg", "webp"], key="trt_photo_up")
            if photo_file is not None:
                save_path = os.path.join("assets/treatments", photo_file.name)
                with open(save_path, "wb") as pf:
                    pf.write(photo_file.getbuffer())
                log_audit_event(current_user["username"], current_user["role"], "PHOTO_UPLOAD", f"Uploaded {photo_file.name}")
                st.success(f"Saved `{photo_file.name}` to gallery.")
                st.rerun()

    st.divider()

    # --- SECTION 2: TREATMENT PACKAGES & RATE CARD (TARIFFS) ---
    st.markdown('<div class="chart-title">Treatment Packages &amp; Standard Tariff Rate Card (INR)</div>', unsafe_allow_html=True)
    tariff_df = load_table("SELECT * FROM dim_treatment_tariffs ORDER BY department, general_ward_inr DESC")

    if tariff_df.empty:
        st.warning("No treatment tariff records found in `dim_treatment_tariffs`.")
    else:
        if selected_depts:
            filtered_tariffs = tariff_df[tariff_df["department"].isin(selected_depts)]
            if not filtered_tariffs.empty:
                tariff_df = filtered_tariffs

        t_search = st.text_input(
            "Search Treatment or Code",
            placeholder="Type treatment name (e.g., CABG, Knee, Angioplasty, MRI) or code (TRT-101)...",
            key="tariff_search",
        ).strip().lower()
        if t_search:
            tariff_df = tariff_df[
                tariff_df["treatment_name"].str.lower().str.contains(t_search, na=False)
                | tariff_df["treatment_code"].str.lower().str.contains(t_search, na=False)
                | tariff_df["category"].str.lower().str.contains(t_search, na=False)
                | tariff_df["department"].str.lower().str.contains(t_search, na=False)
            ]

        tk1, tk2, tk3, tk4 = st.columns(4)
        with tk1:
            kpi_card("Listed Packages", f"{len(tariff_df):,}", "Standardized tariffs")
        with tk2:
            kpi_card("Avg General Ward", format_inr(float(tariff_df["general_ward_inr"].mean())) if not tariff_df.empty else "?0", "Base package rate")
        with tk3:
            kpi_card("Avg Private Room", format_inr(float(tariff_df["private_room_inr"].mean())) if not tariff_df.empty else "?0", "Single room package", emerald=True)
        with tk4:
            cashless_cnt = int((tariff_df["cashless_eligible"] == "Yes").sum()) if not tariff_df.empty else 0
            kpi_card("Cashless Eligible", f"{cashless_cnt} / {len(tariff_df)}", "TPA & insurance approved", emerald=True)

        if not tariff_df.empty:
            st.markdown('<div class="chart-title">Package Rate Comparison by Treatment (General vs. Private vs. ICU)</div>', unsafe_allow_html=True)
            chart_df = tariff_df.set_index("treatment_name")[["general_ward_inr", "private_room_inr", "icu_package_inr"]]
            chart_df.columns = ["General Ward (?)", "Private Room (?)", "ICU Package (?)"]
            st.bar_chart(chart_df)

            st.markdown('<div class="chart-title">Detailed Treatment Rate Schedule</div>', unsafe_allow_html=True)
            display_tariffs = tariff_df.rename(
                columns={
                    "treatment_code": "Code",
                    "treatment_name": "Treatment / Procedure",
                    "department": "Department",
                    "category": "Specialty",
                    "general_ward_inr": "General Ward (?)",
                    "private_room_inr": "Private Room (?)",
                    "icu_package_inr": "ICU Package (?)",
                    "avg_stay_days": "Avg Stay (Days)",
                    "cashless_eligible": "Cashless",
                    "description": "Clinical Inclusions",
                }
            )
            st.dataframe(display_tariffs, width="stretch", hide_index=True)

            st.download_button(
                "Download Hospital Tariff Rate Card (CSV)",
                data=display_tariffs.to_csv(index=False).encode("utf-8"),
                file_name="careflow_treatment_tariffs.csv",
                mime="text/csv",
            )


# ==============================================================================
# PAGE 4: QUALITY & ANOMALIES
# ==============================================================================
elif page == "Quality & Anomalies":
    render_page_header(
        "Quality & Anomalies",
        "Quarantined ETL records, rejection reasons, and IQR statistical billing outlier detection.",
        tag="etl_rejected_records",
    )
    rej_df = load_table("SELECT * FROM etl_rejected_records ORDER BY record_id DESC")
    if rej_df.empty:
        st.success("No quarantined records.")
    else:
        reason_counts = rej_df["rejection_reason"].value_counts().reset_index()
        reason_counts.columns = ["rejection_reason", "count"]
        st.markdown('<div class="chart-title">Rejection Reasons Breakdown</div>', unsafe_allow_html=True)
        st.bar_chart(reason_counts.set_index("rejection_reason")["count"], color="#0EA5E9")
        st.dataframe(rej_df.head(100), width="stretch", hide_index=True)
        st.download_button("Download Rejected Audit CSV", data=rej_df.to_csv(index=False).encode("utf-8"), file_name="careflow_rejected_audit.csv", mime="text/csv")

    st.divider()
    st.markdown('<div class="chart-title">Billing Anomaly Detection (IQR Outliers)</div>', unsafe_allow_html=True)
    if not billing_df.empty:
        q1 = billing_df.groupby("department")["bill_amount"].transform(lambda s: s.quantile(0.25))
        q3 = billing_df.groupby("department")["bill_amount"].transform(lambda s: s.quantile(0.75))
        iqr = q3 - q1
        anomalies = billing_df[billing_df["bill_amount"] > (q3 + 1.5 * iqr)].copy()
        anomalies["upper_threshold"] = (q3 + 1.5 * iqr).loc[anomalies.index].round(2)
        a1, a2, a3 = st.columns(3)
        with a1: kpi_card("Flagged Claims", f"{len(anomalies):,}", "Above Q3 + 1.5×IQR")
        with a2: kpi_card("Anomaly Rate", f"{(len(anomalies) / len(billing_df) * 100):.1f}%", "Of active claims")
        with a3: kpi_card("Flagged Value", format_inr(float(anomalies["bill_amount"].sum())), "Pending audit")
        if anomalies.empty:
            st.success("No billing anomalies detected under current filters.")
        else:
            st.dataframe(anomalies[["claim_id", "patient_id", "masked_name", "department", "length_of_stay_days", "bill_amount", "upper_threshold", "payment_status"]].sort_values("bill_amount", ascending=False), width="stretch", hide_index=True)


# ==============================================================================
# PAGE 5: PRIVACY & PII
# ==============================================================================
elif page == "Privacy & PII":
    render_page_header(
        "Privacy & PII",
        "De-identified patient dimension with masked names and SHA-256 hashed phone numbers.",
        tag="dim_patient",
    )
    patients_df = load_table("SELECT * FROM dim_patient ORDER BY patient_id")
    if not patients_df.empty:
        city_filter = st.selectbox("Filter by City", options=["All"] + sorted(patients_df["city"].dropna().unique().tolist()))
        if city_filter != "All":
            patients_df = patients_df[patients_df["city"] == city_filter]
        st.dataframe(patients_df, width="stretch", hide_index=True)


# ==============================================================================
# PAGE 6: PIPELINE RUNS & SQL
# ==============================================================================
elif page == "Pipeline Runs & SQL":
    render_page_header(
        "Pipeline Runs & SQL",
        "Execution audit history, read-only SQL console, and live pipeline logs.",
        tag="etl_run_logs",
    )
    st.dataframe(runs_df, width="stretch", hide_index=True)
    if can_run_etl:
        st.divider()
        st.markdown('<div class="chart-title">Read-Only SQL Console</div>', unsafe_allow_html=True)
        default_sql = "SELECT department, COUNT(*) AS encounters, ROUND(AVG(length_of_stay_days), 1) AS avg_los, ROUND(SUM(bill_amount), 2) AS total_billing\nFROM fact_billing\nGROUP BY department\nORDER BY total_billing DESC;"
        query = st.text_area("SQL Query", value=default_sql, height=110)
        if st.button("Execute Query", type="primary"):
            clean_q = query.strip().upper()
            if clean_q.startswith("SELECT") or clean_q.startswith("WITH"):
                try:
                    st.dataframe(load_table(query), width="stretch", hide_index=True)
                except Exception as e:
                    st.error(f"SQL Error: {e}")
            else:
                st.warning("Only SELECT / WITH queries are permitted.")
    st.divider()
    st.markdown('<div class="chart-title">Live Pipeline Logs (Last 30 Lines)</div>', unsafe_allow_html=True)
    for log_name, log_path in [("etl_pipeline.log", "logs/etl_pipeline.log"), ("alerts.log", "logs/alerts.log")]:
        if os.path.exists(log_path):
            with st.expander(f"View {log_name}"):
                with open(log_path, "r", encoding="utf-8", errors="ignore") as lf:
                    st.code("".join(lf.readlines()[-30:]) or "(empty)", language="text")


# ==============================================================================
# PAGE 7: ARCHITECTURE
# ==============================================================================
elif page == "Architecture":
    render_page_header(
        "System Architecture",
        "Overview of the CareFlow Medallion data platform, security, and observability stack.",
        tag="docs",
    )
    st.markdown('<div class="chart-title">Data Lineage & Pipeline Flow</div>', unsafe_allow_html=True)
    lineage_svg = (
        '<div style="background:#FFFFFF;border:1px solid #E2E8F0;border-radius:12px;padding:1.1rem;margin-bottom:1rem;overflow-x:auto;">'
        '<svg width="960" height="120" viewBox="0 0 960 120" xmlns="http://www.w3.org/2000/svg">'
        '<rect x="10" y="24" width="135" height="72" rx="10" fill="#F8FAFC" stroke="#94A3B8" stroke-width="1.5"/>'
        '<text x="77" y="54" text-anchor="middle" font-size="11" font-weight="700" fill="#0F172A">BRONZE (CSV)</text>'
        '<text x="77" y="72" text-anchor="middle" font-size="10" fill="#475569">billing_claims.csv</text>'
        '<line x1="145" y1="60" x2="173" y2="60" stroke="#0EA5E9" stroke-width="2"/>'
        '<polygon points="173,55 182,60 173,65" fill="#0EA5E9"/>'
        '<rect x="182" y="24" width="135" height="72" rx="10" fill="#F0F9FF" stroke="#0EA5E9" stroke-width="1.5"/>'
        '<text x="249" y="54" text-anchor="middle" font-size="11" font-weight="700" fill="#0369A1">WATERMARK</text>'
        '<text x="249" y="72" text-anchor="middle" font-size="10" fill="#475569">last_processed_date</text>'
        '<line x1="317" y1="60" x2="345" y2="60" stroke="#0EA5E9" stroke-width="2"/>'
        '<polygon points="345,55 354,60 345,65" fill="#0EA5E9"/>'
        '<rect x="354" y="24" width="150" height="72" rx="10" fill="#F0F9FF" stroke="#0284C7" stroke-width="1.5"/>'
        '<text x="429" y="50" text-anchor="middle" font-size="11" font-weight="700" fill="#0369A1">SILVER TRANSFORM</text>'
        '<text x="429" y="67" text-anchor="middle" font-size="9.5" fill="#475569">dedupe + DEPT_MAP</text>'
        '<text x="429" y="81" text-anchor="middle" font-size="9.5" fill="#475569">date parse + PII mask</text>'
        '<line x1="504" y1="60" x2="532" y2="60" stroke="#0EA5E9" stroke-width="2"/>'
        '<polygon points="532,55 541,60 532,65" fill="#0EA5E9"/>'
        '<rect x="541" y="24" width="125" height="72" rx="10" fill="#F8FAFC" stroke="#64748B" stroke-width="1.5"/>'
        '<text x="603" y="54" text-anchor="middle" font-size="11" font-weight="700" fill="#0F172A">PARQUET</text>'
        '<text x="603" y="72" text-anchor="middle" font-size="10" fill="#475569">data/staging/*.parquet</text>'
        '<line x1="666" y1="60" x2="694" y2="60" stroke="#10B981" stroke-width="2"/>'
        '<polygon points="694,55 703,60 694,65" fill="#10B981"/>'
        '<rect x="703" y="24" width="115" height="72" rx="10" fill="#ECFDF5" stroke="#10B981" stroke-width="1.5"/>'
        '<text x="760" y="54" text-anchor="middle" font-size="11" font-weight="700" fill="#047857">GOLD (SQLite)</text>'
        '<text x="760" y="72" text-anchor="middle" font-size="10" fill="#475569">fact_billing</text>'
        '<line x1="818" y1="60" x2="842" y2="60" stroke="#F59E0B" stroke-width="2"/>'
        '<polygon points="842,55 851,60 842,65" fill="#F59E0B"/>'
        '<rect x="851" y="24" width="99" height="72" rx="10" fill="#FFFBEB" stroke="#F59E0B" stroke-width="1.5"/>'
        '<text x="900" y="54" text-anchor="middle" font-size="10.5" font-weight="700" fill="#92400E">OBSERVE</text>'
        '<text x="900" y="72" text-anchor="middle" font-size="9.5" fill="#475569">alerts + recon</text>'
        '</svg></div>'
    )
    st.markdown(lineage_svg, unsafe_allow_html=True)
    st.markdown(
        """
        **1. Authentication & RBAC (`dashboard/auth.py`)**
        - Salted SHA-256 password hashing stored in SQLite (`app_users`).
        - Role-based access across `admin`, `data_engineer`, and `analyst`.

        **2. Bronze Layer (`data/raw/`)**
        - Ingests raw hospital CSV exports (`patients.csv`, `billing_claims.csv`) with required-column validation.

        **3. Silver Layer (`data/staging/` & `data/rejected/`)**
        - Incremental watermark filtering (`pipeline_watermarks`), deduplication, and vectorized department standardization.
        - Explicit ISO / `DD/MM/YYYY` date parsing, PII name masking, and SHA-256 phone hashing.
        - Columnar **Parquet** staging and quarantine exports with explicit rejection reasons.

        **4. Gold Layer (`careflow_warehouse.db`)**
        - Idempotent `INSERT OR REPLACE` (`UPSERT`) into Star Schema tables (`dim_patient`, `dim_department`, `fact_billing`, `dim_staff`, `fact_payroll`, `dim_ward_capacity`).
        - B-Tree indexes on `(patient_id, admission_date)` and `department` for fast `LAG()` readmission analytics.
        - Zero-variance financial reconciliation, automated alerts (`src/alerts.py`), and `pytest` unit test coverage (`tests/test_etl.py`).
        """
    )

# ==============================================================================
# PAGE 8: SETTINGS, PROFILE, THRESHOLDS, MAINTENANCE, USERS & AUDIT LOG
# ==============================================================================
elif page == "Settings & Audit":
    render_page_header(
        "Settings & Audit",
        "Workspace configuration, alert thresholds, notifications, user management, database maintenance, and audit trail.",
        tag="app_settings & app_audit_log",
    )

    tab_prof, tab_thresh, tab_disp, tab_maint, tab_users, tab_audit = st.tabs([
        "Profile & Security",
        "Alerts & Thresholds",
        "Display & Notifications",
        "Database & Cache",
        "User Management",
        "Audit Log",
    ])

    # --- TAB 1: PROFILE & PASSWORD ---
    with tab_prof:
        p1, p2 = st.columns(2)
        with p1:
            st.markdown('<div class="chart-title">Account Profile</div>', unsafe_allow_html=True)
            st.write(f"**Full Name:** {current_user['full_name']}")
            st.write(f"**Username:** `{current_user['username']}`")
            st.write(f"**Role:** `{current_user['role']}`")
        with p2:
            st.markdown('<div class="chart-title">Change Password</div>', unsafe_allow_html=True)
            with st.form("change_pwd_form"):
                new_pwd = st.text_input("New Password (min 6 characters)", type="password")
                confirm_pwd = st.text_input("Confirm New Password", type="password")
                if st.form_submit_button("Update Password", type="primary"):
                    if new_pwd != confirm_pwd:
                        st.error("Passwords do not match.")
                    else:
                        ok, msg = change_user_password(current_user["username"], new_pwd)
                        if ok:
                            log_audit_event(current_user["username"], current_user["role"], "PASSWORD_CHANGE", "Updated account password")
                            st.success(msg)
                        else:
                            st.error(msg)

    # --- TAB 2: PIPELINE THRESHOLDS & SCHEDULE ---
    with tab_thresh:
        st.markdown('<div class="chart-title">Data Quality &amp; Anomaly Thresholds</div>', unsafe_allow_html=True)
        if is_admin or current_user["role"] == "data_engineer":
            with st.form("thresholds_form"):
                tc1, tc2, tc3 = st.columns(3)
                with tc1:
                    rej_pct = st.number_input("Rejection Rate Alert (%)", min_value=0.5, max_value=50.0, value=float(get_setting("rejection_alert_pct", "5.0")), step=0.5)
                with tc2:
                    iqr_mult = st.number_input("IQR Anomaly Multiplier", min_value=1.0, max_value=5.0, value=float(get_setting("iqr_multiplier", "1.5")), step=0.1)
                with tc3:
                    readm_days = st.number_input("Readmission Window (Days)", min_value=7, max_value=90, value=int(get_setting("readmission_window_days", "30")), step=1)
                sched_opts = ["Manual Only", "Every 5 Minutes", "Every 1 Hour", "Daily at 02:00 IST"]
                cur_sched = get_setting("auto_run_schedule", "Manual Only")
                schedule = st.selectbox("Scheduled Incremental Auto-Run", sched_opts, index=sched_opts.index(cur_sched) if cur_sched in sched_opts else 0)
                if st.form_submit_button("Save Thresholds & Schedule", type="primary"):
                    save_setting("rejection_alert_pct", str(rej_pct), current_user["username"])
                    save_setting("iqr_multiplier", str(iqr_mult), current_user["username"])
                    save_setting("readmission_window_days", str(readm_days), current_user["username"])
                    save_setting("auto_run_schedule", schedule, current_user["username"])
                    log_audit_event(current_user["username"], current_user["role"], "THRESHOLDS_UPDATE", f"rej={rej_pct}%, iqr={iqr_mult}, readm={readm_days}d, sched={schedule}")
                    st.success("Thresholds and schedule saved.")
        else:
            st.info("Threshold and schedule changes are restricted to `admin` and `data_engineer` roles.")

    # --- TAB 3: DISPLAY & NOTIFICATIONS ---
    with tab_disp:
        st.markdown('<div class="chart-title">Display, Localization &amp; Notification Channels</div>', unsafe_allow_html=True)
        with st.form("display_form"):
            d1, d2 = st.columns(2)
            with d1:
                theme_opts = list(THEMES.keys())
                cur_theme = get_setting("ui_theme", "Midnight Navy (Default)")
                selected_theme = st.selectbox("App Theme", theme_opts, index=theme_opts.index(cur_theme) if cur_theme in theme_opts else 0)
                org_name = st.text_input("Organization / Hospital Name", value=get_setting("org_name", "CareFlow Health Network"))
                date_fmt = st.selectbox("Date Format", ["YYYY-MM-DD", "DD/MM/YYYY", "DD-MMM-YYYY"], index=["YYYY-MM-DD", "DD/MM/YYYY", "DD-MMM-YYYY"].index(get_setting("date_format", "YYYY-MM-DD")) if get_setting("date_format", "YYYY-MM-DD") in ["YYYY-MM-DD", "DD/MM/YYYY", "DD-MMM-YYYY"] else 0)
                page_size = st.selectbox("Default Table Preview Rows", ["50", "100", "250", "500"], index=["50", "100", "250", "500"].index(get_setting("table_page_size", "100")) if get_setting("table_page_size", "100") in ["50", "100", "250", "500"] else 1)
            with d2:
                en_banner = st.checkbox("Show In-App Alert Banner", value=(get_setting("enable_alert_banner", "true") == "true"))
                en_email = st.checkbox("Enable Daily Email Digest (requires SMTP)", value=(get_setting("enable_email_digest", "false") == "true"))
                en_hook = st.checkbox("Enable Slack / Teams Webhook Alerts", value=(get_setting("enable_webhook_alerts", "false") == "true"))
            if st.form_submit_button("Save Display & Notification Settings", type="primary"):
                save_setting("ui_theme", selected_theme, current_user["username"])
                save_setting("org_name", org_name, current_user["username"])
                save_setting("date_format", date_fmt, current_user["username"])
                save_setting("table_page_size", page_size, current_user["username"])
                save_setting("enable_alert_banner", str(en_banner).lower(), current_user["username"])
                save_setting("enable_email_digest", str(en_email).lower(), current_user["username"])
                save_setting("enable_webhook_alerts", str(en_hook).lower(), current_user["username"])
                log_audit_event(current_user["username"], current_user["role"], "DISPLAY_UPDATE", f"org={org_name}, date={date_fmt}, rows={page_size}")
                st.success(f"Saved! Theme switched to {selected_theme}.")
                st.rerun()

    # --- TAB 4: DATABASE & CACHE MAINTENANCE ---
    with tab_maint:
        st.markdown('<div class="chart-title">Database &amp; Cache Maintenance</div>', unsafe_allow_html=True)
        db_size_mb = os.path.getsize(DB_PATH) / (1024 * 1024) if os.path.exists(DB_PATH) else 0.0
        mc1, mc2, mc3 = st.columns(3)
        with mc1:
            kpi_card("Warehouse DB", f"{db_size_mb:.2f} MB", DB_PATH)
        with mc2:
            if st.button("Clear App Cache", width="stretch"):
                st.cache_data.clear()
                log_audit_event(current_user["username"], current_user["role"], "CACHE_CLEAR", "Cleared Streamlit data cache")
                st.success("Cache cleared.")
        with mc3:
            if is_admin and st.button("Run VACUUM & ANALYZE", width="stretch"):
                conn = sqlite3.connect(DB_PATH)
                conn.execute("VACUUM")
                conn.execute("ANALYZE")
                conn.close()
                log_audit_event(current_user["username"], current_user["role"], "DB_OPTIMIZE", "Ran VACUUM and ANALYZE")
                st.success("Database optimized.")
        if is_admin and os.path.exists(DB_PATH):
            with open(DB_PATH, "rb") as dbf:
                st.download_button(
                    "Download SQLite Backup (.db)",
                    data=dbf.read(),
                    file_name="careflow_warehouse_backup.db",
                    mime="application/octet-stream",
                )

    # --- TAB 5: USER MANAGEMENT (ADMIN ONLY) ---
    with tab_users:
        st.markdown('<div class="chart-title">Registered Users &amp; Roles</div>', unsafe_allow_html=True)
        if is_admin:
            users_df = load_table("SELECT username, full_name, role FROM app_users ORDER BY username")
            st.dataframe(users_df, width="stretch", hide_index=True)
            if not users_df.empty:
                with st.form("role_update_form"):
                    target_u = st.selectbox("Select User", users_df["username"].tolist())
                    new_role = st.selectbox("New Role", ["analyst", "data_engineer", "admin"])
                    if st.form_submit_button("Update Role"):
                        conn = sqlite3.connect(DB_PATH)
                        conn.execute("UPDATE app_users SET role = ? WHERE username = ?", (new_role, target_u))
                        conn.commit()
                        conn.close()
                        st.cache_data.clear()
                        log_audit_event(current_user["username"], current_user["role"], "ROLE_UPDATE", f"Set {target_u} -> {new_role}")
                        st.success(f"Updated `{target_u}` to `{new_role}`.")
                        st.rerun()
        else:
            st.info("User role management is restricted to `admin` accounts.")

    # --- TAB 6: AUDIT LOG ---
    with tab_audit:
        st.markdown('<div class="chart-title">Persistent User Action Audit Log</div>', unsafe_allow_html=True)
        audit_df = load_table("SELECT audit_id, username, role, action, details, created_at FROM app_audit_log ORDER BY audit_id DESC LIMIT 100")
        if audit_df.empty:
            st.info("No user actions logged yet. Save a setting or update a password to see entries here.")
        else:
            st.dataframe(audit_df, width="stretch", hide_index=True)
            st.download_button(
                "Download Audit Log CSV",
                data=audit_df.to_csv(index=False).encode("utf-8"),
                file_name="careflow_user_audit_log.csv",
                mime="text/csv",
            )
