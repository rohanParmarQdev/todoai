"""
Task Intelligence — Redesigned Dashboard
Run with: streamlit run dashboard/app.py
"""

import sys
from pathlib import Path
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).parent))

import streamlit as st
import api_client as api

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Task Intelligence",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ══════════════════════════════════════════════════════════════════════════════
# CSS DESIGN SYSTEM
# ══════════════════════════════════════════════════════════════════════════════
def inject_css():
    st.markdown("""
<style>
/* ── Design tokens ─────────────────────────────────────────────────────────── */
:root {
  --bg-base:       #0d0f14;
  --bg-surface-1:  #13161e;
  --bg-surface-2:  #1a1e2a;
  --bg-surface-3:  #212638;
  --border-subtle:  rgba(255,255,255,0.06);
  --border-default: rgba(255,255,255,0.10);
  --border-strong:  rgba(255,255,255,0.18);
  --accent-primary:   #4f8ef7;
  --accent-secondary: #2c5fe0;
  --accent-glow:      rgba(79,142,247,0.15);
  --color-success:     #34d399;
  --color-success-bg:  rgba(52,211,153,0.12);
  --color-warning:     #fbbf24;
  --color-warning-bg:  rgba(251,191,36,0.12);
  --color-danger:      #f87171;
  --color-danger-bg:   rgba(248,113,113,0.12);
  --color-info:        #60a5fa;
  --color-info-bg:     rgba(96,165,250,0.12);
  --priority-high:   #f87171;
  --priority-medium: #fb923c;
  --priority-low:    #6b7280;
  --badge-slack-bg:  #2d0f35; --badge-slack-fg:  #d8a4ff;
  --badge-gmail-bg:  #3b0d0d; --badge-gmail-fg:  #fca5a5;
  --badge-audio-bg:  #0d1f3b; --badge-audio-fg:  #93c5fd;
  --text-primary:   #e8eaf0;
  --text-secondary: #8b92a8;
  --text-muted:     #545c74;
  --shadow-card:  0 1px 3px rgba(0,0,0,0.5), 0 4px 12px rgba(0,0,0,0.3);
  --shadow-hover: 0 6px 20px rgba(0,0,0,0.6), 0 0 0 1px rgba(79,142,247,0.25);
  --radius-sm: 6px; --radius-md: 10px; --radius-lg: 14px;
  --transition: 200ms ease;
}

/* ── App shell ────────────────────────────────────────────────────────────── */
.stApp, [data-testid="stAppViewContainer"] { background-color: var(--bg-base) !important; }
[data-testid="stHeader"] { background-color: var(--bg-base) !important; border-bottom: 1px solid var(--border-subtle); }
[data-testid="collapsedControl"] { display: none !important; }
html, body, [class*="css"], p, span, div, label { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
hr { border-color: var(--border-subtle) !important; }

/* ── Metric cards ─────────────────────────────────────────────────────────── */
[data-testid="metric-container"] {
  background: var(--bg-surface-1) !important;
  border: 1px solid var(--border-default) !important;
  border-left: 3px solid var(--accent-primary) !important;
  border-radius: var(--radius-lg) !important;
  padding: 20px 24px !important;
  box-shadow: var(--shadow-card) !important;
  transition: box-shadow var(--transition), border-color var(--transition);
}
[data-testid="metric-container"]:hover { box-shadow: var(--shadow-hover) !important; }
[data-testid="metric-container"] label {
  font-size: 11px !important; font-weight: 700 !important;
  letter-spacing: 0.08em !important; text-transform: uppercase !important;
  color: var(--text-secondary) !important;
}
[data-testid="metric-container"] [data-testid="stMetricValue"] {
  font-size: 32px !important; font-weight: 800 !important; color: #ffffff !important;
}

/* ── Tabs ─────────────────────────────────────────────────────────────────── */
[data-baseweb="tab-list"] {
  gap: 4px; background: transparent !important;
  border-bottom: 1px solid var(--border-subtle) !important;
}
[data-baseweb="tab"] {
  font-size: 13px !important; font-weight: 600 !important;
  padding: 10px 18px !important;
  border-radius: var(--radius-md) var(--radius-md) 0 0 !important;
  color: var(--text-secondary) !important; background: transparent !important;
  border: none !important; transition: color var(--transition), background var(--transition);
}
[data-baseweb="tab"]:hover { background: var(--bg-surface-2) !important; color: var(--text-primary) !important; }
[aria-selected="true"][data-baseweb="tab"] {
  color: var(--accent-primary) !important;
  border-bottom: 2px solid var(--accent-primary) !important;
  background: var(--bg-surface-1) !important;
}

/* ── Native containers ────────────────────────────────────────────────────── */
[data-testid="stVerticalBlockBorderWrapper"] > div {
  background: var(--bg-surface-1) !important;
  border: 1px solid var(--border-default) !important;
  border-radius: var(--radius-lg) !important;
  box-shadow: var(--shadow-card) !important;
}

/* ── Expanders ────────────────────────────────────────────────────────────── */
[data-testid="stExpander"] {
  background: var(--bg-surface-2) !important;
  border: 1px solid var(--border-subtle) !important;
  border-radius: var(--radius-md) !important;
}
[data-testid="stExpander"] summary { color: var(--text-secondary) !important; font-size: 13px !important; font-weight: 600 !important; }

/* ── Buttons ──────────────────────────────────────────────────────────────── */
[data-testid="stButton"] > button {
  background: var(--bg-surface-2) !important; border: 1px solid var(--border-default) !important;
  color: var(--text-primary) !important; border-radius: var(--radius-md) !important;
  font-weight: 600 !important; font-size: 13px !important; transition: all var(--transition);
}
[data-testid="stButton"] > button:hover {
  background: var(--bg-surface-3) !important; border-color: var(--accent-primary) !important; color: var(--accent-primary) !important;
}

/* ── Inputs ───────────────────────────────────────────────────────────────── */
[data-testid="stSelectbox"] > div > div {
  background: var(--bg-surface-2) !important; border-color: var(--border-default) !important;
  color: var(--text-primary) !important; border-radius: var(--radius-md) !important;
}
[data-testid="stFileUploader"] {
  background: var(--bg-surface-2) !important; border: 2px dashed var(--border-default) !important;
  border-radius: var(--radius-lg) !important;
}

/* ── Progress bar ─────────────────────────────────────────────────────────── */
[data-testid="stProgress"] > div > div { background: var(--accent-primary) !important; }
[data-testid="stProgress"] > div { background: var(--bg-surface-3) !important; }

/* ── Alerts ───────────────────────────────────────────────────────────────── */
[data-testid="stAlert"] { border-radius: var(--radius-md) !important; border: 1px solid var(--border-default) !important; }

/* ══════════════════════════════════════════════════════════════════════════ */
/* COMPONENT CLASSES                                                          */
/* ══════════════════════════════════════════════════════════════════════════ */

/* App header */
.app-title { font-size: 28px; font-weight: 900; color: #ffffff; margin: 0; letter-spacing: -0.02em; }
.app-title .accent { color: var(--accent-primary); }
.app-subtitle { font-size: 14px; color: var(--text-secondary); margin: 4px 0 0; line-height: 1.6; }

/* Section label */
.section-label {
  font-size: 10px; font-weight: 800; letter-spacing: 0.12em; text-transform: uppercase;
  color: var(--text-muted); margin: 0 0 14px;
  display: flex; align-items: center; gap: 10px;
}
.section-label::after { content: ""; flex: 1; height: 1px; background: var(--border-subtle); }

/* Badges */
.badge {
  display: inline-flex; align-items: center; gap: 4px;
  border-radius: 20px; padding: 3px 10px;
  font-size: 10px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase;
}
.badge-slack  { background: var(--badge-slack-bg);  color: var(--badge-slack-fg); }
.badge-gmail  { background: var(--badge-gmail-bg);  color: var(--badge-gmail-fg); }
.badge-audio  { background: var(--badge-audio-bg);  color: var(--badge-audio-fg); }
.badge-verbal { background: var(--badge-audio-bg);  color: var(--badge-audio-fg); }

/* Pills */
.pill { display: inline-flex; align-items: center; gap: 5px; border-radius: 20px; padding: 3px 12px; font-size: 11px; font-weight: 700; }
.pill-todo      { background: var(--color-warning-bg); color: var(--color-warning); }
.pill-done      { background: var(--color-success-bg); color: var(--color-success); }
.pill-connected { background: var(--color-success-bg); color: var(--color-success); }
.pill-setup     { background: var(--color-warning-bg); color: var(--color-warning); }
.pill-ready     { background: var(--color-info-bg);    color: var(--color-info); }

/* Priority dot */
.pdot { display: inline-block; width: 9px; height: 9px; border-radius: 50%; flex-shrink: 0; vertical-align: middle; }
.pdot-high   { background: var(--priority-high);   box-shadow: 0 0 8px var(--priority-high); }
.pdot-medium { background: var(--priority-medium); }
.pdot-low    { background: var(--priority-low); }

/* Confidence bar */
.conf-wrap { display: inline-flex; align-items: center; gap: 6px; }
.conf-track { width: 52px; height: 4px; background: var(--bg-surface-3); border-radius: 2px; overflow: hidden; display: inline-block; vertical-align: middle; }
.conf-fill  { height: 100%; background: var(--accent-primary); border-radius: 2px; }
.conf-pct   { font-size: 11px; color: var(--text-muted); }

/* Task card */
.task-card {
  background: var(--bg-surface-1); border: 1px solid var(--border-default);
  border-left: 3px solid var(--priority-low);
  border-radius: var(--radius-lg); padding: 16px 20px; margin-bottom: 10px;
  box-shadow: var(--shadow-card); transition: box-shadow var(--transition), background var(--transition);
}
.task-card:hover { background: var(--bg-surface-2); box-shadow: var(--shadow-hover); }
.task-card.p-high   { border-left-color: var(--priority-high); }
.task-card.p-medium { border-left-color: var(--priority-medium); }
.task-card.p-low    { border-left-color: var(--priority-low); }
.tc-header { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 10px; }
.tc-left   { display: flex; align-items: center; gap: 10px; flex: 1; min-width: 0; }
.tc-title  { font-size: 15px; font-weight: 700; color: var(--text-primary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tc-meta   { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }
.meta-item { display: inline-flex; align-items: center; gap: 5px; font-size: 12px; color: var(--text-secondary); }

/* Conversation card */
.conv-card {
  background: var(--bg-surface-1); border: 1px solid var(--border-default);
  border-radius: var(--radius-lg); padding: 14px 18px; margin-bottom: 8px;
  box-shadow: var(--shadow-card); transition: background var(--transition), box-shadow var(--transition);
}
.conv-card:hover { background: var(--bg-surface-2); box-shadow: var(--shadow-hover); }
.cc-header { display: flex; align-items: center; justify-content: space-between; gap: 16px; }
.cc-left   { display: flex; align-items: center; gap: 10px; flex: 1; min-width: 0; }
.cc-preview { font-size: 14px; color: var(--text-secondary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cc-right  { display: flex; flex-direction: column; align-items: flex-end; gap: 2px; flex-shrink: 0; }
.cc-count  { font-size: 12px; font-weight: 600; color: var(--text-muted); }
.cc-time   { font-size: 11px; color: var(--text-muted); }

/* Chat bubbles */
.chat-bubble { border-radius: 0 var(--radius-md) var(--radius-md) 0; padding: 10px 16px; margin: 6px 0; border-left: 3px solid var(--border-default); background: var(--bg-surface-2); }
.chat-bubble.named { border-left-color: var(--accent-primary); background: rgba(79,142,247,0.07); }
.cb-sender { display: block; font-size: 11px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; color: var(--accent-primary); margin-bottom: 4px; }
.cb-sender.unknown { color: var(--text-muted); }
.cb-text   { margin: 0; font-size: 14px; color: var(--text-primary); line-height: 1.6; }

/* AI insight card */
.insight-card {
  display: flex; align-items: flex-start; gap: 14px;
  background: linear-gradient(135deg, rgba(79,142,247,0.08), rgba(44,95,224,0.04));
  border: 1px solid rgba(79,142,247,0.25); border-radius: var(--radius-lg);
  padding: 16px 20px; margin-bottom: 16px;
}
.ic-icon  { font-size: 22px; flex-shrink: 0; margin-top: 2px; }
.ic-label { font-size: 10px; font-weight: 800; letter-spacing: 0.1em; text-transform: uppercase; color: var(--accent-primary); margin-bottom: 4px; }
.ic-text  { margin: 0; font-size: 14px; color: var(--text-secondary); line-height: 1.6; }

/* Activity row */
.activity-row { display: flex; align-items: center; gap: 12px; padding: 11px 0; border-bottom: 1px solid var(--border-subtle); }
.activity-row:last-child { border-bottom: none; }
.ar-text  { flex: 1; font-size: 13px; color: var(--text-secondary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; }
.ar-count { font-size: 11px; color: var(--text-muted); white-space: nowrap; font-weight: 600; }
.ar-time  { font-size: 11px; color: var(--text-muted); white-space: nowrap; }

/* Integration card header */
.int-card-top { padding: 20px 20px 0; }
.int-card-header { display: flex; align-items: center; gap: 14px; margin-bottom: 10px; }
.int-icon  { font-size: 28px; line-height: 1; }
.int-name-wrap { display: flex; flex-direction: column; gap: 5px; }
.int-name  { font-size: 17px; font-weight: 700; color: var(--text-primary); }
.int-desc  { font-size: 13px; color: var(--text-secondary); line-height: 1.6; margin: 0 0 16px; }

/* Empty state */
.empty-state { text-align: center; padding: 80px 32px; }
.es-icon  { font-size: 52px; margin-bottom: 20px; display: block; opacity: 0.5; }
.es-title { font-size: 18px; font-weight: 700; color: var(--text-secondary); margin: 0 0 10px; }
.es-body  { font-size: 14px; line-height: 1.8; max-width: 460px; margin: 0 auto; color: var(--text-muted); }

/* Skeleton pulse */
@keyframes pulse { 0%,100%{opacity:.4} 50%{opacity:.8} }
.skeleton { border-radius: var(--radius-md); background: var(--bg-surface-2); animation: pulse 1.8s ease-in-out infinite; }
.sk-line { height: 14px; margin-bottom: 10px; }
.sk-title { width: 65%; } .sk-meta { width: 45%; height: 10px; }

/* Page title */
.page-title { font-size: 22px; font-weight: 800; color: #ffffff; margin: 0 0 4px; letter-spacing: -0.01em; }
.page-sub   { font-size: 14px; color: var(--text-secondary); margin: 0 0 24px; }
</style>
""", unsafe_allow_html=True)


inject_css()

# ══════════════════════════════════════════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def time_ago(ts_str: str) -> str:
    try:
        dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        diff = datetime.now(timezone.utc) - dt
        s = int(diff.total_seconds())
        if s < 60:   return "just now"
        if s < 3600: return f"{s//60}m ago"
        if s < 86400: return f"{s//3600}h ago"
        return f"{s//86400}d ago"
    except Exception:
        return ""

def truncate(text: str, n: int = 72) -> str:
    return text[:n] + "\u2026" if len(text) > n else text

def channel_badge(ch: str) -> str:
    icons = {"slack": "\U0001f4ac", "gmail": "\U0001f4e7", "verbal": "\U0001f3a4", "audio": "\U0001f3a4"}
    labels = {"slack": "Slack", "gmail": "Gmail", "verbal": "Audio", "audio": "Audio"}
    c = ch.lower()
    return f'<span class="badge badge-{c}">{icons.get(c,"")}&nbsp;{labels.get(c, ch.capitalize())}</span>'

def status_pill(status: str) -> str:
    if status == "DONE":
        return '<span class="pill pill-done">&#10003; Completed</span>'
    return '<span class="pill pill-todo">&#9679; To Do</span>'

def priority_dot(p: str | None) -> str:
    if not p: return ""
    cls = f"pdot-{p.lower()}"
    return f'<span class="pdot {cls}"></span>'

def conf_bar(score: float | None) -> str:
    if score is None: return ""
    pct = int(score * 100)
    return (f'<span class="conf-wrap">'
            f'<span class="conf-track"><span class="conf-fill" style="width:{pct}%"></span></span>'
            f'<span class="conf-pct">{pct}%</span></span>')

def render_empty_state(icon: str, title: str, body: str):
    st.markdown(f'<div class="empty-state"><span class="es-icon">{icon}</span>'
                f'<div class="es-title">{title}</div>'
                f'<div class="es-body">{body}</div></div>', unsafe_allow_html=True)

def render_skeleton(rows: int = 3):
    for _ in range(rows):
        st.markdown(f'<div class="skeleton sk-line sk-title"></div>'
                    f'<div class="skeleton sk-line sk-meta"></div><br>', unsafe_allow_html=True)

def insight_card(text: str, icon: str = "\U0001f916"):
    st.markdown(f'<div class="insight-card"><span class="ic-icon">{icon}</span>'
                f'<div><div class="ic-label">AI Insight</div>'
                f'<p class="ic-text">{text}</p></div></div>', unsafe_allow_html=True)

def section_label(text: str):
    st.markdown(f'<p class="section-label">{text}</p>', unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# CACHED DATA
# ══════════════════════════════════════════════════════════════════════════════
@st.cache_data(ttl=8)
def fetch_stats():         return api.get_stats()

@st.cache_data(ttl=8)
def fetch_convs(ch=None, limit=20): return api.get_conversations(channel=ch, limit=limit)

@st.cache_data(ttl=8)
def fetch_tasks(ch=None, status=None): return api.get_tasks(channel=ch, status=status)

@st.cache_data(ttl=30)
def fetch_integrations():  return api.get_integration_status()


# ── Connection gate ───────────────────────────────────────────────────────────
if not api.health_check():
    st.markdown('<div class="empty-state"><span class="es-icon">\U0001f6ab</span>'
                '<div class="es-title">Cannot reach the backend</div>'
                '<div class="es-body">Start the server: <code>python -m uvicorn app.main:app --reload</code></div>'
                '</div>', unsafe_allow_html=True)
    st.stop()


# ── App header ────────────────────────────────────────────────────────────────
h_col, r_col = st.columns([9, 1])
with h_col:
    st.markdown('<p class="app-title">\U0001f9e0 Task <span class="accent">Intelligence</span></p>', unsafe_allow_html=True)
    st.markdown('<p class="app-subtitle">AI captures your conversations and surfaces what needs action.</p>', unsafe_allow_html=True)
with r_col:
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("\u27f3\u00a0 Refresh", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

st.markdown("---")

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_home, tab_convs, tab_tasks, tab_integ = st.tabs([
    "\U0001f4ca\u00a0\u00a0Overview",
    "\U0001f4ac\u00a0\u00a0Conversations",
    "\u2705\u00a0\u00a0Action Items",
    "\U0001f50c\u00a0\u00a0Integrations",
])


# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — OVERVIEW
# ══════════════════════════════════════════════════════════════════════════════
@st.fragment(run_every=15)
def render_overview():
    stats   = fetch_stats()
    convs5  = fetch_convs(limit=5)
    all_c   = fetch_convs(limit=200)
    integ   = fetch_integrations()
    slack_ok = integ.get("slack", {}).get("configured", False)
    gmail_ok = integ.get("gmail", {}).get("configured", False)

    # Metrics
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Conversations Captured", len(all_c))
    m2.metric("Action Items Found",     stats.get("total", 0))
    m3.metric("To Do",                  stats.get("pending", 0))
    m4.metric("Completed",              stats.get("done", 0))

    st.markdown("<br>", unsafe_allow_html=True)
    left, right = st.columns([3, 2])

    # Recent conversations
    with left:
        section_label("Recent Conversations")
        if not convs5:
            render_empty_state("\U0001f4ed", "No conversations yet",
                               "Messages from Slack, Gmail or audio will appear here once connected.")
        else:
            rows_html = ""
            for c in convs5:
                ch    = c.get("channel", "slack")
                msgs  = c.get("conversation", [])
                text  = msgs[0]["text"] if msgs else ""
                count = f"{len(msgs)} msg{'s' if len(msgs)!=1 else ''}"
                badge = channel_badge(ch)
                rows_html += (
                    f'<div class="activity-row">{badge}'
                    f'<span class="ar-text">{truncate(text, 60)}</span>'
                    f'<span class="ar-count">{count}</span></div>'
                )
            st.markdown(rows_html, unsafe_allow_html=True)

    # Integration health
    with right:
        section_label("Integration Health")

        def health_row(icon, name, ok, service=""):
            pill = (f'<span class="pill pill-connected">\u25cf Connected</span>' if ok
                    else f'<span class="pill pill-setup">\u25cb Setup needed</span>')
            return (f'<div style="display:flex;align-items:center;gap:12px;'
                    f'padding:14px 16px;background:var(--bg-surface-1);'
                    f'border:1px solid var(--border-default);border-radius:var(--radius-md);'
                    f'margin-bottom:8px;">'
                    f'<span style="font-size:22px">{icon}</span>'
                    f'<span style="font-size:14px;font-weight:700;flex:1;color:var(--text-primary)">{name}</span>'
                    f'{pill}</div>')

        st.markdown(
            health_row("\U0001f4ac", "Slack",       slack_ok) +
            health_row("\U0001f4e7", "Gmail",       gmail_ok) +
            health_row("\U0001f3a4", "Audio/Voice", True),
            unsafe_allow_html=True
        )

        if stats.get("pending", 0) > 0:
            insight_card(f"<b>{stats['pending']}</b> action item{'s' if stats['pending']!=1 else ''} still need attention.")
        elif len(all_c) > 0:
            insight_card("All caught up! No pending action items right now.")
        else:
            insight_card("Start by connecting Slack or Gmail to capture your first conversations.")

        if gmail_ok:
            if st.button("\U0001f4e7\u00a0 Sync Gmail", use_container_width=True):
                with st.spinner("Syncing\u2026"):
                    api.trigger_gmail_sync()
                st.success("Gmail sync triggered.")

with tab_home:
    render_overview()


# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — CONVERSATIONS
# ══════════════════════════════════════════════════════════════════════════════
@st.fragment(run_every=15)
def render_conversations():
    st.markdown('<p class="page-title">Conversations</p>', unsafe_allow_html=True)
    st.markdown('<p class="page-sub">Every message captured from Slack, Gmail and audio \u2014 grouped by thread or sender.</p>', unsafe_allow_html=True)

    # Filter bar
    f1, f2, f3 = st.columns([2, 2, 1])
    with f1:
        src = st.selectbox("Source", ["All Sources", "Slack", "Gmail", "Audio"], key="cv_src")
    with f2:
        srt = st.selectbox("Sort", ["Newest first", "Oldest first", "Most messages"], key="cv_srt")
    with f3:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Refresh", use_container_width=True, key="cv_ref"):
            st.cache_data.clear()

    if "cv_limit" not in st.session_state:
        st.session_state["cv_limit"] = 20

    ch_map = {"All Sources": None, "Slack": "slack", "Gmail": "gmail", "Audio": "verbal"}
    convs = fetch_convs(ch=ch_map[src], limit=st.session_state["cv_limit"])

    if srt == "Most messages":
        convs = sorted(convs, key=lambda c: len(c.get("conversation", [])), reverse=True)
    elif srt == "Oldest first":
        convs = list(reversed(convs))

    if convs:
        st.markdown(f'<p style="font-size:13px;color:var(--text-muted);margin-bottom:16px">'
                    f'Showing <b style="color:var(--text-secondary)">{len(convs)}</b> conversation{"s" if len(convs)!=1 else ""}</p>',
                    unsafe_allow_html=True)

    if not convs:
        render_empty_state(
            "\U0001f4ed", "No conversations yet",
            "Once Slack or Gmail is connected and messages arrive,<br>they will be grouped and shown here."
        )
    else:
        for conv in convs:
            ch    = conv.get("channel", "slack")
            msgs  = conv.get("conversation", [])
            key   = conv.get("conversation_key", "")
            first = msgs[0]["text"] if msgs else ""
            count = len(msgs)
            badge = channel_badge(ch)
            preview = truncate(first, 68)

            st.markdown(
                f'<div class="conv-card"><div class="cc-header">'
                f'<div class="cc-left">{badge}'
                f'<span class="cc-preview">{preview}</span></div>'
                f'<div class="cc-right">'
                f'<span class="cc-count">{count} msg{"s" if count!=1 else ""}</span>'
                f'</div></div></div>',
                unsafe_allow_html=True
            )
            with st.expander("View conversation thread", expanded=False):
                for turn in msgs:
                    sender = turn.get("sender", "Unknown")
                    text   = turn.get("text", "")
                    named  = sender not in ("Unknown", "")
                    cls    = "chat-bubble named" if named else "chat-bubble"
                    s_cls  = "cb-sender" if named else "cb-sender unknown"
                    st.markdown(
                        f'<div class="{cls}"><span class="{s_cls}">{sender if named else "Unknown"}</span>'
                        f'<p class="cb-text">{text}</p></div>',
                        unsafe_allow_html=True
                    )
                st.caption(f"Thread key: {key}")

        st.markdown("")
        lc, _ = st.columns([2, 6])
        with lc:
            if st.button("Load more", use_container_width=True):
                st.session_state["cv_limit"] += 20
                st.cache_data.clear()

with tab_convs:
    render_conversations()


# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — ACTION ITEMS
# ══════════════════════════════════════════════════════════════════════════════
@st.fragment(run_every=15)
def render_tasks():
    st.markdown('<p class="page-title">Action Items</p>', unsafe_allow_html=True)
    st.markdown('<p class="page-sub">Tasks the AI has identified in your conversations.</p>', unsafe_allow_html=True)

    stats = fetch_stats()
    total = stats.get("total", 0)

    if total == 0:
        insight_card(
            "The AI is analysing your conversations for action items \u2014 things like "
            "<em>deadlines, requests, commitments and assignments.</em> "
            "Once the AI module is active, extracted tasks will appear here automatically.",
            icon="\U0001f916"
        )

    f1, f2, f3 = st.columns([2, 2, 1])
    with f1: t_status   = st.selectbox("Status",   ["All", "To Do", "Completed"], key="tk_st")
    with f2: t_priority = st.selectbox("Priority", ["All", "High", "Medium", "Low"], key="tk_pr")
    with f3:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Refresh", use_container_width=True, key="tk_ref"):
            st.cache_data.clear()

    status_map = {"All": None, "To Do": "PENDING", "Completed": "DONE"}
    tasks = fetch_tasks(status=status_map[t_status])
    if t_priority != "All":
        tasks = [t for t in tasks if (t.get("priority") or "").upper() == t_priority.upper()]

    if not tasks and total == 0:
        st.markdown('<p style="font-size:12px;color:var(--text-muted);margin:24px 0 12px">Sample preview \u2014 real tasks will replace these</p>', unsafe_allow_html=True)
        render_skeleton(3)
    elif not tasks:
        render_empty_state("\U0001f4cb", "No tasks match this filter", "Try clearing the filters above.")
    else:
        ms1, ms2, ms3, _ = st.columns([1, 1, 1, 4])
        ms1.metric("Total", stats.get("total", 0))
        ms2.metric("To Do", stats.get("pending", 0))
        ms3.metric("Done",  stats.get("done", 0))
        st.markdown("---")

        for task in tasks:
            priority  = (task.get("priority") or "low").lower()
            title     = task.get("title", "Untitled task")
            status    = task.get("status", "PENDING")
            assigned  = task.get("assigned_to") or "Unassigned"
            deadline  = (task.get("deadline") or "")[:10] or "No deadline"
            channel   = task.get("source_channel", "slack")
            conf      = task.get("confidence_score")

            dot  = priority_dot(priority.upper())
            pill = status_pill(status)
            cb   = conf_bar(conf)
            bdg  = channel_badge(channel)

            st.markdown(
                f'<div class="task-card p-{priority}">'
                f'<div class="tc-header">'
                f'<div class="tc-left">{dot}&nbsp;<span class="tc-title">{title}</span></div>'
                f'<div>{pill}</div></div>'
                f'<div class="tc-meta">'
                f'{bdg}'
                f'<span class="meta-item">\U0001f464&nbsp;{assigned}</span>'
                f'<span class="meta-item">\U0001f4c5&nbsp;{deadline}</span>'
                f'{cb}'
                f'</div></div>',
                unsafe_allow_html=True
            )
            with st.expander("Details & actions"):
                if task.get("description"):
                    st.markdown(f"**Notes:** {task['description']}")
                if conf:
                    st.markdown("**AI confidence:**")
                    st.progress(conf, text=f"{int(conf*100)}% confident this is an actionable task")
                st.markdown("")
                bc, _ = st.columns([2, 5])
                with bc:
                    if status == "PENDING":
                        if st.button("\u2705\u00a0 Mark Completed", key=f"d_{task['id']}", use_container_width=True):
                            if api.mark_done(task["id"]):
                                st.cache_data.clear()
                    else:
                        if st.button("\u21a9\ufe0f\u00a0 Mark To Do", key=f"p_{task['id']}", use_container_width=True):
                            if api.mark_pending(task["id"]):
                                st.cache_data.clear()

with tab_tasks:
    render_tasks()


# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — INTEGRATIONS
# ══════════════════════════════════════════════════════════════════════════════
with tab_integ:
    st.markdown('<p class="page-title">Integrations</p>', unsafe_allow_html=True)
    st.markdown('<p class="page-sub">Connect your tools so the AI can listen and extract action items automatically.</p>', unsafe_allow_html=True)

    integ    = fetch_integrations()
    slack_ok = integ.get("slack", {}).get("configured", False)
    gmail_ok = integ.get("gmail", {}).get("configured", False)

    st.markdown("")
    c1, c2, c3 = st.columns(3)

    # ── Slack ─────────────────────────────────────────────────────────────────
    with c1:
        status_cls  = "connected" if slack_ok else "setup"
        pill_html   = ('<span class="pill pill-connected">\u25cf Connected</span>' if slack_ok
                       else '<span class="pill pill-setup">\u25cb Not connected</span>')
        st.markdown(
            f'<div style="background:var(--bg-surface-1);border:1px solid var(--border-default);'
            f'border-top:3px solid {"var(--color-success)" if slack_ok else "var(--color-warning)"};'
            f'border-radius:var(--radius-lg);padding:20px;box-shadow:var(--shadow-card);">'
            f'<div class="int-card-header"><span class="int-icon">\U0001f4ac</span>'
            f'<div class="int-name-wrap"><span class="int-name">Slack</span>{pill_html}</div></div>'
            f'<p class="int-desc">Captures messages from your workspace and extracts tasks in real time.</p>'
            f'</div>',
            unsafe_allow_html=True
        )
        st.markdown("")
        if slack_ok:
            st.success("Listening for new Slack messages.")
            if st.button("\U0001f504\u00a0 Sync Slack History", use_container_width=True):
                with st.spinner("Fetching history\u2026"):
                    api.trigger_slack_sync()
                st.success("Done \u2014 check Conversations tab.")
        else:
            st.warning("Slack is not connected.")
            with st.expander("How to connect"):
                st.markdown("""
**1.** Create a Slack app at api.slack.com/apps

**2.** Enable Event Subscriptions, set Request URL:
```
https://YOUR-NGROK-URL/api/v1/webhooks/slack
```
**3.** Add bot events: `message.channels`, `message.im`

**4.** Add scopes: `channels:history`, `im:history`, `channels:read`, `users:read`

**5.** Copy tokens to `.env`:
```
SLACK_BOT_TOKEN=xoxb-...
SLACK_SIGNING_SECRET=...
```
""")

    # ── Gmail ─────────────────────────────────────────────────────────────────
    with c2:
        pill_html = ('<span class="pill pill-connected">\u25cf Connected</span>' if gmail_ok
                     else '<span class="pill pill-setup">\u25cb Not connected</span>')
        st.markdown(
            f'<div style="background:var(--bg-surface-1);border:1px solid var(--border-default);'
            f'border-top:3px solid {"var(--color-success)" if gmail_ok else "var(--color-warning)"};'
            f'border-radius:var(--radius-lg);padding:20px;box-shadow:var(--shadow-card);">'
            f'<div class="int-card-header"><span class="int-icon">\U0001f4e7</span>'
            f'<div class="int-name-wrap"><span class="int-name">Gmail</span>{pill_html}</div></div>'
            f'<p class="int-desc">Scans your inbox and extracts action items from emails automatically.</p>'
            f'</div>',
            unsafe_allow_html=True
        )
        st.markdown("")
        if gmail_ok:
            st.success("Gmail is connected. Inbox scanned every 5 minutes.")
            if st.button("\U0001f4e7\u00a0 Sync Gmail Now", use_container_width=True):
                with st.spinner("Syncing\u2026"):
                    api.trigger_gmail_sync()
                st.success("Sync triggered.")
        else:
            st.warning("Gmail is not connected.")
            with st.expander("How to connect"):
                st.markdown("""
**1.** Create OAuth credentials in Google Cloud Console

**2.** Add to `.env`:
```
GMAIL_CLIENT_ID=...
GMAIL_CLIENT_SECRET=...
```
**3.** Run in your terminal:
```
python scripts/generate_gmail_token.py
```
**4.** Sign in via browser — `token.json` is saved automatically.
""")

    # ── Audio ─────────────────────────────────────────────────────────────────
    with c3:
        st.markdown(
            f'<div style="background:var(--bg-surface-1);border:1px solid var(--border-default);'
            f'border-top:3px solid var(--color-info);'
            f'border-radius:var(--radius-lg);padding:20px;box-shadow:var(--shadow-card);">'
            f'<div class="int-card-header"><span class="int-icon">\U0001f3a4</span>'
            f'<div class="int-name-wrap"><span class="int-name">Audio / Voice</span>'
            f'<span class="pill pill-ready">\u25cf Ready</span></div></div>'
            f'<p class="int-desc">Upload meeting recordings or voice notes to extract action items from speech.</p>'
            f'</div>',
            unsafe_allow_html=True
        )
        st.markdown("")
        uploaded = st.file_uploader(
            "Upload a recording",
            type=["mp3", "mp4", "m4a", "wav", "webm", "mpeg"],
            help="Max 25 MB \u2022 MP3, MP4, M4A, WAV, WebM",
            key="au_up"
        )
        if uploaded:
            if st.button("\u25b6\ufe0f\u00a0 Process Recording", use_container_width=True):
                with st.spinner("Transcribing\u2026"):
                    result = api.upload_audio(uploaded)
                if result:
                    st.success("Done \u2014 check Conversations tab.")
                else:
                    st.error("Upload failed \u2014 check server logs.")
        else:
            st.caption("Supported: MP3, MP4, M4A, WAV, WebM \u2022 Max 25 MB")
            st.caption("Transcription requires an OpenAI API key in `.env`.")

    st.markdown("---")
    st.caption("Integration status is checked live. Use \u27f3\u00a0Refresh at the top to force an update.")
