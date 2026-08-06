import streamlit as st

import database as db


def fmt_date(d):
    """Display format for dates: dd-mmm-yy, e.g. 05-Aug-26."""
    if d is None:
        return ""
    return d.strftime("%d-%b-%y")


def _inject_css():
    st.markdown("""
    <style>
    /* Fixed px units throughout (not rem) — Plotly injects its own global
       html{font-size} reset for its internal layout math, which otherwise
       shrinks every rem-based size elsewhere on the page, including the
       sidebar, the moment a chart renders (e.g. on the Analytics page). */
    html, body, .stApp { font-size: 18px; }
    p, span, div, label, li { font-size: 16px !important; }
    h1 { font-size: 34px !important; }
    h2 { font-size: 27px !important; }
    h3 { font-size: 22px !important; }
    .stButton > button { font-size: 16px !important; }
    .stMetric [data-testid="stMetricValue"] { font-size: 26px !important; }
    .stMetric [data-testid="stMetricLabel"] { font-size: 16px !important; }
    input[type="number"] { text-align: center !important; }
    .stDataFrame div[data-testid="stDataFrameResizable"] { font-size: 16px !important; }

    /* Explicit sidebar pin, high specificity, so it can't be overridden by
       anything injected later in the DOM (e.g. by chart libraries). */
    section[data-testid="stSidebar"] * {
        font-size: 16px !important;
    }
    section[data-testid="stSidebar"] h1 {
        font-size: 22px !important;
    }
    </style>
    """, unsafe_allow_html=True)


def plan_banner(plan):
    """Shown at the top of Functions 1-4 so it's always clear which
    Workforce Plan the screen is currently operating against."""
    if plan and plan.plan_name:
        status = "🔒 Locked" if plan.locked else "🟢 Active"
        st.info(f"**Workforce Plan:** {plan.plan_name}  ·  {status}")
    else:
        st.warning("**Workforce Plan:** none selected — set one up in Application Configuration.")


def bootstrap(page_title):
    """Called at the top of every page. Sets page config, ensures the DB
    is initialized, loads System Config, the active Plan (may be None if no
    plan has been created yet), and column labels; injects shared styling;
    renders the shared sidebar status. Returns (sys_cfg, plan, labels)."""
    st.set_page_config(page_title=page_title, layout="wide")
    _inject_css()
    db.init_db()

    sys_cfg = db.get_system_config()
    plan = db.get_active_plan()
    labels = db.get_column_labels()

    st.sidebar.title("Strategic Workforce Planning")
    if plan and plan.plan_name:
        st.sidebar.caption(f"Active plan: **{plan.plan_name}**")
        if plan.start_date and plan.end_date:
            st.sidebar.caption(f"Window: {fmt_date(plan.start_date)} to {fmt_date(plan.end_date)}")
    else:
        st.sidebar.caption("No active plan — visit Application Configuration.")

    if sys_cfg.locked:
        # System Configuration values are intentionally not surfaced here
        # once locked — see Home for the "locked, not displayed" notice.
        st.sidebar.caption("System configuration locked.")
    else:
        st.sidebar.caption("System configuration not yet set — visit System Configuration first.")

    return sys_cfg, plan, labels