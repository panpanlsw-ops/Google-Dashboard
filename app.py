# v2.0
import streamlit as st
from datetime import date, timedelta
import calendar
from data import get_data, get_roi_data, get_regional_data, get_campaign_data, get_campaigns, get_regional_detail, get_bing_regional_data, get_bing_regional_detail

st.set_page_config(page_title="Google Daily Report", page_icon="📊", layout="wide")

# Cache clear - shown in sidebar
with st.sidebar:
    st.markdown("### Settings")
    if st.button("🔄 Refresh Data", help="Clear cache and reload Excel data"):
        st.cache_data.clear()
        st.rerun()
    st.caption("Click after uploading new Excel to GitHub")
    # Show last modified time of Excel
    import os
    excel_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard_data.xlsx")
    if os.path.exists(excel_path):
        import datetime
        mtime = os.path.getmtime(excel_path)
        st.caption(f"Excel last updated: {datetime.datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M')}")

# Load campaigns dynamically from Excel
try:
    CAMPAIGNS = get_campaigns()
except:
    CAMPAIGNS = {"all": "All campaigns"}

# Short display names for charts
CAMP_SHORT = {
    "(TWC) LifeSource Brand":               "Brand",
    "AZ - Tucson Single Form":              "Tucson",
    "Arizona Single Form":                  "Arizona",
    "Bay Area Single Form":                 "Bay Area",
    "Competitors - USA":                    "Competitors",
    "Competitors - USA New":                "Competitors New",
    "Demand Gen -Prospecting and Retargeting": "Demand Gen",
    "Fresno Single Form":                   "Fresno",
    "IE - Palm Springs Single Form":        "Palm Springs",
    "Inland Empire Single Form":            "Inland Empire",
    "Las Vegas Single Form":                "Las Vegas",
    "Orange County Single Form":            "Orange County",
    "PMAX 1 - LA":                          "Pmax1",
    "PMAX 2 - NoCal":                       "Pmax2",
    "Pasadena Single Form":                 "Pasadena",
    "RLSA - All":                           "RLSA",
    "Sacramento Single Form":               "Sacramento",
    "San Antonio Single Form":              "San Antonio",
    "San Diego Single Form":                "San Diego",
    "Ventura County Single Form":           "Ventura",
}
def short(name): return CAMP_SHORT.get(name, name)

# ── Design tokens (LifeSource Dashboard design system) ────────────────────────
T = dict(
    brand="#0F6B3F", brand_strong="#0B4F2E", brand_soft="#E6F2EB", accent="#C41E2A",
    ink="#16231C", muted="#55655C", subtle="#627168",
    canvas="#F4F6F4", surface="#FFFFFF", sunken="#F8FAF8", border="#E2E8E4",
    ty="#0F6B3F", ly="#A9CDB9", pace="#5FAE84", target="#A15C00",
    google="#2B63B0", bing="#E08A1E", bing_text="#9A5508",
    pos="#0F7A47", pos_soft="#E3F3EA", neg="#B3261E", neg_soft="#FCE8E6",
    warn="#A15C00", warn_soft="#FDF1DC",
)
CHART_COLORS = ["#0F6B3F","#2B63B0","#E08A1E","#7A4FB5","#1A9AA0","#C2577F","#8C6D1F","#5FAE84",
                "#B8C2BC","#B8C2BC","#B8C2BC","#B8C2BC","#B8C2BC","#B8C2BC","#B8C2BC","#B8C2BC"]
FONT_LINK = '<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">'

# Base styles for the HTML blocks rendered inside components.html iframes
IFRAME_CSS = FONT_LINK + f"""
<style>
  html,body{{margin:0;padding:0;background:transparent;font-family:'Inter',system-ui,-apple-system,'Segoe UI',sans-serif;color:{T['ink']};
    -webkit-font-smoothing:antialiased;}}
  .num{{font-variant-numeric:tabular-nums;}}
  .panel{{background:{T['surface']};border:1px solid {T['border']};border-radius:12px;padding:20px 22px;
    box-shadow:0 1px 2px rgba(22,35,28,.05),0 1px 3px rgba(22,35,28,.04);}}
  .panel-title{{font-size:14px;font-weight:600;color:{T['muted']};text-transform:uppercase;letter-spacing:.06em;margin-bottom:8px;}}
  .legend{{display:flex;gap:18px;font-size:15px;color:{T['muted']};}}
  .legend i{{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px;}}
  .chip{{display:inline-block;font-size:14px;font-weight:600;padding:3px 10px;border-radius:999px;white-space:nowrap;font-variant-numeric:tabular-nums;}}
  .chip.up{{background:{T['pos_soft']};color:{T['pos']};}}
  .chip.down{{background:{T['neg_soft']};color:{T['neg']};}}
  .chip.flat{{background:{T['sunken']};color:{T['muted']};}}
  table.dt{{width:100%;border-collapse:separate;border-spacing:0;font-size:15px;white-space:nowrap;font-variant-numeric:tabular-nums;}}
  table.dt thead th{{position:sticky;top:0;background:{T['sunken']};color:{T['muted']};font-size:12.5px;font-weight:600;
    text-transform:uppercase;letter-spacing:.05em;text-align:right;padding:12px 12px;border-bottom:1px solid {T['border']};}}
  table.dt thead th:first-child{{text-align:left;}}
  table.dt td{{padding:12px 12px;border-bottom:1px solid {T['border']};text-align:right;color:{T['ink']};}}
  table.dt td:first-child{{text-align:left;font-weight:500;}}
  table.dt tbody tr:hover td{{background:{T['sunken']};}}
  table.dt tr.total td{{background:{T['brand_soft']};font-weight:700;color:{T['brand_strong']};border-bottom:none;}}
</style>
"""
# Chart.js defaults shared by every chart
CHARTJS = f"""<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.js"></script>
<script>
Chart.defaults.font.family="'Inter',system-ui,sans-serif";
Chart.defaults.font.size=13;
Chart.defaults.color="{T['subtle']}";
Chart.defaults.plugins.tooltip.backgroundColor="{T['ink']}";
Chart.defaults.plugins.tooltip.padding=10;
Chart.defaults.plugins.tooltip.cornerRadius=8;
Chart.defaults.plugins.tooltip.titleFont={{weight:'600'}};
</script>"""

def delta_chip(ty, ly, label="vs LY"):
    """▲/▼ % chip comparing ty to ly. Colour plus arrow, never colour alone."""
    try:
        ty, ly = float(ty), float(ly)
    except Exception:
        return ""
    if not ly:
        return ""
    pct = (ty - ly) / ly * 100
    if abs(pct) < 0.5:
        return f'<span class="chip flat">● 0% {label}</span>'
    cls, arrow = ("up", "▲") if pct > 0 else ("down", "▼")
    return f'<span class="chip {cls}">{arrow} {abs(pct):.0f}% {label}</span>'

st.markdown(FONT_LINK + f"""
<style>
    html, body, [class*="css"], .stApp, .stMarkdown, button, input, select, textarea {{
        font-family:'Inter',system-ui,-apple-system,'Segoe UI',sans-serif !important; }}
    .stApp {{ background:{T['canvas']}; }}
    #MainMenu, footer, [data-testid="stDecoration"] {{ visibility:hidden; height:0; }}
    [data-testid="stHeader"] {{ background:transparent; }}
    .block-container {{ padding:3rem 2.5rem 3rem; max-width:100%; }}
    h1, h2, h3 {{ color:{T['ink']}; letter-spacing:-0.01em; }}
    h3 {{ font-size:16px !important; font-weight:600 !important; margin:8px 0 4px !important; }}

    /* Header */
    .ls-header {{ display:flex; align-items:center; justify-content:space-between; gap:16px;
        background:{T['surface']}; border:1px solid {T['border']}; border-radius:12px;
        padding:18px 28px; margin-bottom:10px; box-shadow:0 1px 2px rgba(22,35,28,.05);
        border-bottom:3px solid {T['accent']}; }}
    .ls-header .left {{ display:flex; align-items:center; gap:18px; }}
    .ls-header img {{ height:60px; }}
    .ls-header .divider {{ width:1px; height:48px; background:{T['border']}; }}
    .ls-title {{ font-size:30px; font-weight:700; color:{T['ink']}; line-height:1.15; margin:0; }}
    .ls-sub {{ font-size:15px; color:{T['muted']}; margin-top:2px; }}
    .ls-date {{ font-size:15px; font-weight:600; color:{T['brand_strong']}; background:{T['brand_soft']};
        padding:8px 18px; border-radius:999px; white-space:nowrap; }}

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {{ gap:4px; border-bottom:1px solid {T['border']}; }}
    .stTabs [data-baseweb="tab"] {{ height:54px; padding:0 20px; font-weight:500; color:{T['muted']}; border-bottom:3px solid transparent; }}
    .stTabs [data-baseweb="tab"] p, .stTabs button[role="tab"] p, .stTabs button[role="tab"] div {{ font-size:17px !important; }}
    .stTabs [aria-selected="true"] {{ color:{T['brand']} !important; font-weight:600; border-bottom:3px solid {T['brand']}; }}
    .stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display:none; }}
    /* newer Streamlit tab markup */
    [data-testid="stTab"] {{ height:54px; padding:0 20px; border-bottom:3px solid transparent; }}
    [data-testid="stTab"] p {{ font-size:17px !important; font-weight:500; color:{T['muted']}; }}
    [data-testid="stTab"][aria-selected="true"] {{ border-bottom:3px solid {T['brand']}; }}
    [data-testid="stTab"][aria-selected="true"] p {{ color:{T['brand']}; font-weight:600; }}
    .stTabs .react-aria-SelectionIndicator {{ display:none; }}

    /* Inputs */
    [data-baseweb="select"] > div {{ font-size:16px; border-radius:8px; border-color:{T['border']}; background:{T['surface']}; }}
    [data-testid="stWidgetLabel"] p, .stSelectbox label p, .stCheckbox label p {{ font-size:15px !important; color:{T['muted']} !important; font-weight:500; }}

    /* Section heading */
    .ls-section {{ display:flex; align-items:baseline; justify-content:space-between; margin:20px 0 12px; }}
    .ls-section .t {{ margin:0; font-size:22px !important; font-weight:600; color:{T['ink']}; letter-spacing:-0.01em; }}
    .ls-section span {{ font-size:15px; color:{T['subtle']}; }}

    /* KPI cards */
    .metric-card {{ background:{T['surface']}; border:1px solid {T['border']}; border-radius:12px;
        min-height:282px; padding:20px 22px; margin-bottom:4px; display:flex; flex-direction:column;
        box-shadow:0 1px 2px rgba(22,35,28,.05),0 1px 3px rgba(22,35,28,.04); }}
    .metric-label {{ font-size:14px; font-weight:600; color:{T['muted']}; text-transform:uppercase; letter-spacing:.06em; margin:0 0 6px; }}
    .metric-value {{ font-size:40px; font-weight:700; color:{T['ink']}; margin:0; line-height:1.1; font-variant-numeric:tabular-nums; }}
    .metric-sub {{ font-size:15px; color:{T['subtle']}; margin:4px 0 0; }}
    .metric-delta {{ margin-top:10px; }}
    .metric-foot {{ margin-top:auto; padding-top:12px; border-top:1px solid {T['border']}; display:flex; flex-direction:column; gap:6px; }}
    .foot-row {{ display:flex; justify-content:space-between; gap:8px; white-space:nowrap; font-size:15px; color:{T['muted']}; font-variant-numeric:tabular-nums; }}
    .foot-row b {{ color:{T['ink']}; font-weight:600; }}
    .foot-row.pace b {{ color:{T['brand']}; }}
    .chip {{ display:inline-block; font-size:14px; font-weight:600; padding:3px 10px; border-radius:999px; white-space:nowrap; }}
    .chip.up {{ background:{T['pos_soft']}; color:{T['pos']}; }}
    .chip.down {{ background:{T['neg_soft']}; color:{T['neg']}; }}
    .chip.flat {{ background:{T['sunken']}; color:{T['muted']}; }}
    .budget-track {{ height:8px; background:{T['brand_soft']}; border-radius:999px; overflow:hidden; margin-top:6px; }}
    .budget-fill {{ height:100%; border-radius:999px; }}

    /* Small KPI cards (tab 2) */
    .small-card {{ background:{T['surface']}; border:1px solid {T['border']}; border-radius:12px; padding:18px 22px;
        box-shadow:0 1px 2px rgba(22,35,28,.05); }}
    .small-card .metric-value {{ font-size:34px; }}

    /* Alert lists */
    .alert-card {{ background:{T['surface']}; border:1px solid {T['border']}; border-radius:12px; padding:18px 22px; margin-bottom:12px;
        box-shadow:0 1px 2px rgba(22,35,28,.05); }}
    .alert-head {{ display:flex; align-items:center; gap:8px; font-size:14px; font-weight:600; text-transform:uppercase;
        letter-spacing:.05em; margin-bottom:6px; }}
    .alert-head .dot {{ width:8px; height:8px; border-radius:999px; }}
    .alert-row {{ display:flex; justify-content:space-between; align-items:center; padding:10px 0; border-top:1px solid {T['border']};
        font-size:16px; font-variant-numeric:tabular-nums; }}
    .alert-row .name {{ color:{T['ink']}; font-weight:500; }}
    .alert-row .vals {{ color:{T['muted']}; display:flex; align-items:center; gap:10px; }}
    .alert-row .vals b {{ color:{T['ink']}; }}
    .ok-note {{ background:{T['pos_soft']}; color:{T['pos']}; border-radius:12px; padding:14px 20px; font-size:16px; font-weight:500; }}
</style>
""", unsafe_allow_html=True)


# ── Helpers ───────────────────────────────────────────────────────────────────
def projected(value, day, days_in_month):
    if day == 0: return 0
    return round((value / day) * days_in_month)

def metric_card(label, value, accent="blue", sub=None, pace_val=None,
                days_left=None, ly_mtd=None, ly_full=None, budget=None,
                ty_raw=None, ly_raw=None):
    """KPI card: label, big value, optional breakdown, ▲/▼ vs LY MTD, then a footer of comparisons."""
    sub_html   = f'<div class="metric-sub">{sub}</div>' if sub else ""
    delta_html = f'<div class="metric-delta">{delta_chip(ty_raw, ly_raw, "vs LY MTD")}</div>' if ty_raw is not None and ly_raw else ""
    rows = []
    if pace_val is not None:
        rows.append(f'<div class="foot-row pace"><span title="{days_left} days left">&#8594; Month-end pace</span><b>{pace_val}</b></div>')
    if ly_mtd is not None:
        rows.append(f'<div class="foot-row"><span>LY MTD</span><b>{ly_mtd}</b></div>')
    if ly_full is not None:
        rows.append(f'<div class="foot-row"><span>LY full month</span><b>{ly_full}</b></div>')
    if budget is not None:
        rows.append(f'<div class="foot-row"><span>Budget</span><b>{budget}</b></div>')
    foot = f'<div class="metric-foot">{"".join(rows)}</div>' if rows else ""
    st.markdown(
        f'<div class="metric-card"><div class="metric-label">{label}</div>'
        f'<div class="metric-value">{value}</div>{sub_html}{delta_html}{foot}</div>',
        unsafe_allow_html=True
    )


def section(title, note=""):
    st.markdown(f'<div class="ls-section"><div class="t">{title}</div><span>{note}</span></div>', unsafe_allow_html=True)


def alert_card(title, items, kind):
    """List of campaigns above (kind='up') or below (kind='down') last year."""
    dot = T["pos"] if kind == "up" else T["neg"]
    color = T["pos"] if kind == "up" else T["neg"]
    rows = "".join(
        f'<div class="alert-row"><span class="name">{short(name)}</span>'
        f'<span class="vals"><span><b>{ty:,}</b> vs {ly:,}</span>'
        f'<span class="chip {kind}">{"▲" if kind == "up" else "▼"} {pct}%</span></span></div>'
        for name, ty, ly, diff, pct in items
    )
    st.markdown(
        f'<div class="alert-card"><div class="alert-head" style="color:{color};">'
        f'<span class="dot" style="background:{dot};"></span>{title}'
        f'<span style="margin-left:auto;color:{T["subtle"]};font-weight:500;">{len(items)}</span></div>{rows}</div>',
        unsafe_allow_html=True)


# ── Dates ─────────────────────────────────────────────────────────────────────
today         = date.today()
yesterday     = today - timedelta(days=1)
# Pace based on yesterday's date since data is as of yesterday
day_of_month  = yesterday.day
days_in_month = calendar.monthrange(yesterday.year, yesterday.month)[1]
days_left     = days_in_month - yesterday.day
# The data runs through yesterday, so every "this month" label follows yesterday's month
month_name    = yesterday.strftime("%b")
year          = yesterday.year
last_year     = year - 1
roi_start     = yesterday.replace(day=1)
roi_end       = yesterday


# ── Header ────────────────────────────────────────────────────────────────────
LOGO_SRC = "data:image/jpeg;base64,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"
st.markdown(
    f'''<div class="ls-header">
      <div class="left">
        <img src="{LOGO_SRC}" alt="LifeSource">
        <div class="divider"></div>
        <div><div class="ls-title">Google Daily Report</div>
             <div class="ls-sub">Performance overview</div></div>
      </div>
      <div class="ls-date">Data through {yesterday.strftime('%a, %b %d %Y')}</div>
    </div>''',
    unsafe_allow_html=True,
)


# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(["Today", "Regional Offices", "Campaign Performance", "Territory Comparison"])


# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — Daily KPIs + ROI Charts
# ══════════════════════════════════════════════════════════════════════════════
with tab1:
    camp_options = list(CAMPAIGNS.values())
    sel_col, _sp = st.columns([2, 5])
    with sel_col:
        selected_camp = st.selectbox("Campaign", options=camp_options)
    campaign = selected_camp  # use full name directly

    try:
        d = get_data(campaign)

    except Exception as e:
        import traceback
        st.error(f"Could not load data: {e}")
        st.code(traceback.format_exc())
        empty_ly = dict(conversions=0,cost=0,leads=0,appointments=0,customers=0,
                        cost_per_lead=0,cost_per_apt=0,roi=0)
        d = dict(conversions=0,invoca=0,form=0,cost=0,budget=0,
                 leads=0,crm_invoca=0,crm_form=0,appointments=0,customers=0,
                 cost_per_lead=0,cost_per_apt=0,roi=0,
                 ly_mtd=empty_ly, ly_full=empty_ly)

    ly  = d.get("ly_mtd",  {})
    lyf = d.get("ly_full", {})

    section(f"Month to date · {month_name} 1–{yesterday.day}, {year}", f"Compared with {month_name} 1–{yesterday.day}, {last_year}")

    # Row 1: Conversions, Cost, CRM Leads, Appointments, Customers
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        metric_card("Conversions", f"{d['conversions']:,}", "blue",
            f"Invoca {d['invoca']:,} · Form {d['form']:,}",
            f"{projected(d['conversions'], day_of_month, days_in_month):,}", days_left,
            ly_mtd=f"{ly.get('conversions',0):,}", ly_full=f"{lyf.get('conversions',0):,}",
            ty_raw=d['conversions'], ly_raw=ly.get('conversions',0))
    with c2:
        cost_val   = d.get("cost", 0)
        budget_val = d.get("budget", 0)
        pct_used   = round(cost_val / budget_val * 100) if budget_val > 0 else 0
        pace_cost  = projected(cost_val, day_of_month, days_in_month)
        pct_pace   = round(pace_cost / budget_val * 100) if budget_val > 0 else 0
        if pct_pace > 100:  pace_cls, bar_color, pace_txt = "down", T["neg"],  f"▲ Pace {pct_pace}% of budget"
        elif pct_pace > 85: pace_cls, bar_color, pace_txt = "flat", T["warn"], f"● Pace {pct_pace}% of budget"
        else:               pace_cls, bar_color, pace_txt = "up",   T["pos"],  f"● Pace {pct_pace}% of budget"
        pace_chip = (f'<span class="chip" style="background:{T["warn_soft"]};color:{T["warn"]};">{pace_txt}</span>'
                     if pace_cls == "flat" else f'<span class="chip {pace_cls}">{pace_txt}</span>')
        budget_html = (
            f'<div class="metric-delta">{pace_chip}</div>'
            f'<div class="metric-foot">'
            f'<div class="foot-row pace"><span title="{days_left} days left">&#8594; Month-end pace</span><b>${pace_cost:,.0f}</b></div>'
            f'<div class="foot-row"><span>Budget · {pct_used}% spent</span><b>${budget_val:,.0f}</b></div>'
            f'<div class="budget-track"><div class="budget-fill" style="width:{min(pct_used,100)}%;background:{bar_color};"></div></div>'
            f'</div>'
        ) if budget_val > 0 else (
            f'<div class="metric-foot"><div class="foot-row pace"><span title="{days_left} days left">&#8594; Month-end pace</span>'
            f'<b>${pace_cost:,.0f}</b></div></div>'
        )
        st.markdown(
            f'<div class="metric-card"><div class="metric-label">Cost</div>'
            f'<div class="metric-value">${cost_val:,.0f}</div>'
            + budget_html + '</div>',
            unsafe_allow_html=True
        )
    with c3:
        metric_card("CRM Leads", f"{d['leads']:,}", "teal",
            f"Invoca {d['crm_invoca']:,} · Form {d['crm_form']:,}",
            f"{projected(d['leads'], day_of_month, days_in_month):,}", days_left,
            ly_mtd=f"{ly.get('leads',0):,}", ly_full=f"{lyf.get('leads',0):,}",
            ty_raw=d['leads'], ly_raw=ly.get('leads',0))
    with c4:
        metric_card("Appointments", f"{d['appointments']:,}", "teal", None,
            f"{projected(d['appointments'], day_of_month, days_in_month):,}", days_left,
            ly_mtd=f"{ly.get('appointments',0):,}", ly_full=None,
            ty_raw=d['appointments'], ly_raw=ly.get('appointments',0))
    with c5:
        metric_card("Customers", f"{d['customers']:,}", "teal", None, None, None,
            ly_mtd=f"{ly.get('customers',0):,}", ly_full=None,
            ty_raw=d['customers'], ly_raw=ly.get('customers',0))

    section("Monthly pace vs last month", "Projected month-end against last month's full total")
    # ── Gauge data for Leads and Appointments ────────────────────────────────
    g_leads_ty   = d.get("leads", 0)
    g_apt_ty     = d.get("appointments", 0)
    lm_d         = d.get("lm_full", {})
    g_leads_lm   = int(lm_d.get("leads", 0))        # Last month full
    g_apt_lm     = int(lm_d.get("appointments", 0)) # Last month full
    ly_d         = d.get("ly_mtd", {})
    g_leads_ly   = int(ly_d.get("leads", 0))         # Last year MTD
    g_apt_ly     = int(ly_d.get("appointments", 0))  # Last year MTD
    g_leads_pace = projected(g_leads_ty, day_of_month, days_in_month)
    g_apt_pace   = projected(g_apt_ty,   day_of_month, days_in_month)
    # Use LM Full as gauge target
    g_leads_lyf  = g_leads_lm
    g_apt_lyf    = g_apt_lm

    # Gauge arc calculation (semicircle = 251.3 total length)
    ARC = 251.3
    def arc_offset(val, total):
        if total == 0: return ARC
        pct = min(val / total, 1.0)
        return round(ARC - pct * ARC, 1)

    # Leads gauge
    l_total   = max(g_leads_lyf, g_leads_pace, 1)
    l_ty_off  = arc_offset(g_leads_ty,   l_total)
    l_pace_off= arc_offset(g_leads_pace, l_total)
    l_ly_off  = arc_offset(g_leads_ly,   l_total)
    l_pct     = round(g_leads_ty / g_leads_lyf * 100) if g_leads_lyf else 0
    l_pace_pct= round(g_leads_pace / g_leads_lyf * 100) if g_leads_lyf else 0

    # Appointments gauge
    a_total   = max(g_apt_lyf, g_apt_pace, 1)
    a_ty_off  = arc_offset(g_apt_ty,   a_total)
    a_pace_off= arc_offset(g_apt_pace, a_total)
    a_ly_off  = arc_offset(g_apt_ly,   a_total)
    a_pct     = round(g_apt_ty / g_apt_lyf * 100) if g_apt_lyf else 0
    a_pace_pct= round(g_apt_pace / g_apt_lyf * 100) if g_apt_lyf else 0

    def gauge(title, ty, pace, lm, ty_off, pace_off, pct, pace_pct):
        pace_cls = "up" if pace_pct >= 100 else "down"
        pace_arrow = "▲" if pace_pct >= 100 else "▼"
        return f"""
      <div class="panel">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <div class="panel-title" style="margin:0;">{title}</div>
          <span class="chip {pace_cls}">{pace_arrow} Pace {pace_pct}% of last month</span>
        </div>
        <svg viewBox="0 0 200 118" xmlns="http://www.w3.org/2000/svg" style="width:100%;max-width:380px;display:block;margin:8px auto 0;">
          <path d="M 20 100 A 80 80 0 0 1 180 100" fill="none" stroke="{T['brand_soft']}" stroke-width="16" stroke-linecap="round"/>
          <path d="M 20 100 A 80 80 0 0 1 180 100" fill="none" stroke="{T['pace']}" stroke-width="16" stroke-linecap="round" stroke-dasharray="{ARC}" stroke-dashoffset="{pace_off}" opacity="0.55"/>
          <path d="M 20 100 A 80 80 0 0 1 180 100" fill="none" stroke="{T['ty']}" stroke-width="16" stroke-linecap="round" stroke-dasharray="{ARC}" stroke-dashoffset="{ty_off}"/>
          <text x="100" y="84" text-anchor="middle" font-size="24" font-weight="700" fill="{T['ink']}" font-family="Inter,sans-serif">{pct}%</text>
          <text x="100" y="99" text-anchor="middle" font-size="9" fill="{T['subtle']}" font-family="Inter,sans-serif">of last month so far</text>
          <text x="20" y="116" text-anchor="middle" font-size="9" fill="{T['subtle']}" font-family="Inter,sans-serif">0</text>
          <text x="180" y="116" text-anchor="middle" font-size="9" fill="{T['target']}" font-family="Inter,sans-serif">{lm:,}</text>
        </svg>
        <div class="num" style="display:grid;grid-template-columns:repeat(3,1fr);margin-top:12px;padding-top:10px;border-top:1px solid {T['border']};text-align:center;">
          <div><div style="font-size:28px;font-weight:700;color:{T['ty']};">{ty:,}</div><div style="font-size:14px;color:{T['subtle']};margin-top:2px;">This month MTD</div></div>
          <div><div style="font-size:28px;font-weight:700;color:{T['ink']};">{pace:,}</div><div style="font-size:14px;color:{T['subtle']};margin-top:2px;">Month-end pace</div></div>
          <div><div style="font-size:28px;font-weight:700;color:{T['target']};">{lm:,}</div><div style="font-size:14px;color:{T['subtle']};margin-top:2px;">Last month full</div></div>
        </div>
      </div>"""

    gauge_html = IFRAME_CSS + f"""
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">
      {gauge("Leads", g_leads_ty, g_leads_pace, g_leads_lm, l_ty_off, l_pace_off, l_pct, l_pace_pct)}
      {gauge("Appointments", g_apt_ty, g_apt_pace, g_apt_lm, a_ty_off, a_pace_off, a_pct, a_pace_pct)}
    </div>
    <div class="legend" style="justify-content:center;margin-top:10px;">
      <span><i style="background:{T['ty']}"></i>This month MTD</span>
      <span><i style="background:{T['pace']};opacity:.6"></i>Projected month-end</span>
      <span><i style="background:{T['target']}"></i>Last month full (target)</span>
    </div>
    """
    st.components.v1.html(gauge_html, height=395, scrolling=False)

    section("Campaigns vs last year MTD", "Active campaigns only, sorted by size of change")
    # ── Alert Lists: campaigns with fewer leads or appointments than LY ─────
    all_camps = get_campaigns()
    leads_down = []
    leads_up   = []
    apts_down  = []
    apts_up    = []
    for camp_name in all_camps.values():
        try:
            cd = get_data(camp_name)
            if cd.get("cost", 0) == 0:
                continue  # skip inactive campaigns
            ty_leads = cd.get("leads", 0)
            ly_leads = cd.get("ly_mtd", {}).get("leads", 0)
            ty_apt   = cd.get("appointments", 0)
            ly_apt   = cd.get("ly_mtd", {}).get("appointments", 0)
            if camp_name == "All campaigns":
                continue
            if ly_leads > 0:
                diff = abs(ty_leads - ly_leads)
                pct  = round(diff / ly_leads * 100)
                if ty_leads < ly_leads:
                    leads_down.append((camp_name, ty_leads, ly_leads, diff, pct))
                elif ty_leads > ly_leads:
                    leads_up.append((camp_name, ty_leads, ly_leads, diff, pct))
            if ly_apt > 0:
                diff = abs(ty_apt - ly_apt)
                pct  = round(diff / ly_apt * 100)
                if ty_apt < ly_apt:
                    apts_down.append((camp_name, ty_apt, ly_apt, diff, pct))
                elif ty_apt > ly_apt:
                    apts_up.append((camp_name, ty_apt, ly_apt, diff, pct))
        except:
            continue

    leads_down.sort(key=lambda x: x[4], reverse=True)
    leads_up.sort(key=lambda x: x[4], reverse=True)
    apts_down.sort(key=lambda x: x[4], reverse=True)
    apts_up.sort(key=lambda x: x[4], reverse=True)

    if leads_down or apts_down or leads_up or apts_up:
        al1, al2 = st.columns(2)
        with al1:
            if leads_down:
                alert_card("Leads below last year", leads_down, "down")
            if leads_up:
                alert_card("Leads above last year", leads_up, "up")
            if not leads_down:
                st.markdown('<div class="ok-note">▲ Every active campaign has more leads than last year</div>', unsafe_allow_html=True)
        with al2:
            if apts_down:
                alert_card("Appointments below last year", apts_down, "down")
            if apts_up:
                alert_card("Appointments above last year", apts_up, "up")
            if not apts_down:
                st.markdown('<div class="ok-note">▲ Every active campaign has more appointments than last year</div>', unsafe_allow_html=True)

    # ── MTD & Comparison Charts ─────────────────────────────────────────────
    is_all = (campaign == "All campaigns")
    section("This year vs last year, MTD",
            "All campaigns — pick one campaign above to focus on it" if is_all else campaign)

    all_camp_names = list(CAMPAIGNS.values())
    if is_all:
        def get_series(field_ty, field_ly):
            ty_vals, ly_vals = [], []
            for name in all_camp_names:
                r = get_roi_data(name, roi_start, roi_end)
                ty_vals.append(r["ty"].get(field_ty, 0))
                ly_vals.append(r["ly"].get(field_ly, 0))
            return ty_vals, ly_vals
        labels = [short(n) for n in all_camp_names]
    else:
        def get_series(field_ty, field_ly):
            r = get_roi_data(campaign, roi_start, roi_end)
            return [r["ty"].get(field_ty, 0)], [r["ly"].get(field_ly, 0)]
        labels = [short(campaign)]

    conv_ty,  conv_ly  = get_series("conversions",         "conversions")
    cost_ty,  cost_ly  = get_series("cost",                "cost")
    leads_ty, leads_ly = get_series("leads",               "leads")
    apt_ty,   apt_ly   = get_series("appointments",        "appointments")
    cust_ty,  cust_ly  = get_series("customers",           "customers")
    cpl_ty,   cpl_ly   = get_series("cost_per_lead",       "cost_per_lead")
    cpa_ty,   cpa_ly   = get_series("cost_per_appointment","cost_per_appointment")

    chart_specs = [  # (title, canvas id, ty, ly, is money, full width)
        ("Conversions", "c1", conv_ty, conv_ly, False, False),
        ("Cost", "c2", cost_ty, cost_ly, True, False),
        ("CRM Leads", "c3", leads_ty, leads_ly, False, False),
        ("Appointments", "c4", apt_ty, apt_ly, False, False),
        ("Customers", "c5", cust_ty, cust_ly, False, False),
        ("Cost per Lead", "c6", cpl_ty, cpl_ly, True, False),
        ("Cost per Appointment", "c7", cpa_ty, cpa_ly, True, True),
    ]
    import json as _json
    panels = "".join(
        f'<div class="panel" style="{"grid-column:span 2;" if full else ""}">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">'
        f'<div class="panel-title" style="margin:0;">{title}</div>'
        f'{delta_chip(sum(ty), sum(ly)) if not money else ""}</div>'
        f'<div style="position:relative;height:280px;"><canvas id="{cid}"></canvas></div></div>'
        for title, cid, ty, ly, money, full in chart_specs
    )
    chart_js = _json.dumps([[cid, ty, ly, money] for _, cid, ty, ly, money, _f in chart_specs])
    chart_html = IFRAME_CSS + f"""
    <div class="legend" style="margin:0 0 10px 2px;">
      <span><i style="background:{T['ty']}"></i>This year MTD</span>
      <span><i style="background:{T['ly']}"></i>Last year MTD</span>
    </div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">{panels}</div>
    {CHARTJS}
    <script>
    const LABELS={_json.dumps(labels)};
    {chart_js}.forEach(([cid,tyD,lyD,money])=>{{
      const fmt=v=>(money?'$':'')+Number(v).toLocaleString(undefined,{{maximumFractionDigits:0}});
      new Chart(document.getElementById(cid),{{type:'bar',
        data:{{labels:LABELS,datasets:[
          {{label:'This year',data:tyD,backgroundColor:'{T['ty']}',borderRadius:4,maxBarThickness:28}},
          {{label:'Last year',data:lyD,backgroundColor:'{T['ly']}',borderRadius:4,maxBarThickness:28}}]}},
        options:{{responsive:true,maintainAspectRatio:false,
          plugins:{{legend:{{display:false}},tooltip:{{callbacks:{{label:c=>' '+c.dataset.label+': '+fmt(c.parsed.y)}}}}}},
          scales:{{x:{{ticks:{{autoSkip:false,maxRotation:40,minRotation:0}},grid:{{display:false}},border:{{color:'{T['border']}'}}}},
                   y:{{min:0,ticks:{{callback:fmt,maxTicksLimit:5}},grid:{{color:'#EEF2EF'}},border:{{display:false}}}}}}}}}});
    }});
    </script>
    """
    st.components.v1.html(chart_html, height=1480, scrolling=False)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — Regional Offices
# ══════════════════════════════════════════════════════════════════════════════
with tab2:
    MONTHS_T2 = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
    MONTH_NUM = {m:i+1 for i,m in enumerate(MONTHS_T2)}

    # Date range selectors
    t2ca, t2cb = st.columns([3,1])
    with t2cb:
        st.markdown("<div style='padding-top:32px;'></div>", unsafe_allow_html=True)
        t2_nobrand = st.checkbox("Exclude Brand leads", value=False, key="t2_nobrand")
    with t2ca:
        t2c1,t2c2,t2c3,t2c4,t2c5 = st.columns([1,1,0.3,1,1])
        with t2c1: t2_fm = st.selectbox("From Month", MONTHS_T2, index=MONTHS_T2.index(yesterday.strftime("%b")), key="t2fm")
        with t2c2: t2_fy = st.selectbox("From Year", [2025,2026], index=[2025,2026].index(yesterday.year), key="t2fy")
        with t2c3: st.markdown(f"<div style='padding-top:34px;text-align:center;color:{T['subtle']};font-size:13px;'>to</div>", unsafe_allow_html=True)
        with t2c4: t2_tm = st.selectbox("To Month", MONTHS_T2, index=MONTHS_T2.index(yesterday.strftime("%b")), key="t2tm")
        with t2c5: t2_ty = st.selectbox("To Year", [2025,2026], index=[2025,2026].index(yesterday.year), key="t2ty")


    import data as _data_mod
    try:
        offices = get_regional_data(t2_fy, MONTH_NUM[t2_fm], t2_ty, MONTH_NUM[t2_tm], exclude_brand=t2_nobrand)
        _brand_ok = True
    except TypeError:
        _brand_ok = False
        st.warning("The Exclude Brand checkbox needs the newest data.py. Streamlit is loading an older one "
                   f"({getattr(_data_mod, '__file__', 'unknown path')}). Replace it, then reboot the app.")
        offices = get_regional_data(t2_fy, MONTH_NUM[t2_fm], t2_ty, MONTH_NUM[t2_tm])
    total_ul    = sum(o["ul"]    for o in offices)
    total_nl    = sum(o["nl"]    for o in offices)
    total_apt   = sum(o["apt"]   for o in offices)
    total_quote = sum(o["quote"] for o in offices)
    total_cust  = sum(o["cust"]  for o in offices)
    total_sales = sum(o["sales"] for o in offices)
    total_nlc   = sum(o["nlc"]   for o in offices)
    total_nls   = sum(o["nl_sales"] for o in offices)

    section(f"Regional offices · {t2_fm} {t2_fy} – {t2_tm} {t2_ty}", "Brand leads excluded" if t2_nobrand else "All campaigns")
    r1, r2, r3, r4, r5 = st.columns(5)
    def small_card(label, value, accent=None):
        st.markdown(
            f'<div class="small-card"><div class="metric-label">{label}</div>'
            f'<div class="metric-value">{value}</div></div>',
            unsafe_allow_html=True
        )
    with r1: small_card("Unique Leads", f"{total_ul:,}")
    with r2: small_card("Appointments", f"{total_apt:,}")
    with r3: small_card("Customers",    f"{total_cust:,}")
    with r4: small_card("Total Sales",  f"${float(total_sales or 0):,.0f}")
    with r5: small_card("Apt / Leads",  f"{total_apt/total_ul*100:.1f}%" if total_ul else "0%")


    def money(n):
        try:
            v = float(n)
            return f"${v:,.0f}" if v == v else "$0"
        except:
            return "$0"

    COLORS = CHART_COLORS

    try:
        detail_data = get_regional_detail(t2_fy, MONTH_NUM[t2_fm], t2_ty, MONTH_NUM[t2_tm], exclude_brand=t2_nobrand and _brand_ok)
    except TypeError:
        detail_data = get_regional_detail(t2_fy, MONTH_NUM[t2_fm], t2_ty, MONTH_NUM[t2_tm])
    rows_html = ""
    pie_names = []
    pie_leads = []
    pie_sales = []

    # Calculate avg apt/leads and order/leads for color coding
    def to_float(s):
        try: return float(str(s).replace("%","").strip())
        except: return 0.0

    valid_al = [to_float(o.get("apt_leads","0")) for o in offices if to_float(o.get("apt_leads","0")) > 0]
    valid_ol = [to_float(o.get("order_leads","0")) for o in offices if to_float(o.get("order_leads","0")) > 0]
    avg_al = sum(valid_al)/len(valid_al) if valid_al else 0
    avg_ol = sum(valid_ol)/len(valid_ol) if valid_ol else 0

    # Sort by leads_pct descending
    offices_sorted = sorted(offices, key=lambda o: to_float(o.get("leads_pct","0")), reverse=True)

    for i, o in enumerate(offices_sorted):
        # Read % values directly from Excel — no calculation
        # Convert decimal % to proper % (e.g. 0.25 → 25.00%)
        def fix_pct_val(val):
            try:
                s = str(val).replace("%","").strip()
                f = float(s)
                return f"{f:.2f}%"   # values are already in percent (0.62 means 0.62%)
            except:
                return "0.00%"
        lp_str = fix_pct_val(o.get("leads_pct","0"))
        sp_str = fix_pct_val(o.get("sales_pct","0"))
        al_str = fix_pct_val(o.get("apt_leads","0"))
        oa_str = fix_pct_val(o.get("order_apt","0"))
        ol_str = fix_pct_val(o.get("order_leads","0"))
        office_key = o["name"].replace(" ","_").replace("/","_")

        # For pie chart use numeric value
        try: lp_num = float(lp_str.replace("%",""))
        except: lp_num = 0
        try: sp_num = float(sp_str.replace("%",""))
        except: sp_num = 0

        pie_names.append(o["name"])
        pie_leads.append(round(lp_num, 1))
        pie_sales.append(round(sp_num, 1))

        def pct_cell(val_str, good):
            """Above-average rates get a green chip; others stay plain text."""
            return f'<span class="chip up">{val_str}</span>' if good else val_str

        al_val = to_float(al_str); ol_val = to_float(ol_str)
        al_badge = pct_cell(al_str, al_val > 0 and al_val >= avg_al)
        ol_badge = pct_cell(ol_str, ol_val > 0 and ol_val >= avg_ol)

        def share_bar(num, scale, color, label):
            w = min(int(num / scale * 100), 100) if scale else 0
            return (f'<div style="display:flex;align-items:center;gap:8px;justify-content:flex-end;">'
                    f'<div style="width:48px;height:7px;background:{T["brand_soft"]};border-radius:999px;overflow:hidden;">'
                    f'<div style="width:{w}%;height:100%;background:{color};border-radius:999px;"></div></div>'
                    f'<span style="min-width:48px;text-align:right;">{label}</span></div>')
        bar_l = share_bar(lp_num, 20, T["brand"], lp_str)
        bar_s = share_bar(sp_num, 25, T["google"], sp_str)

        # Build detail rows for this office
        detail_rows = ""
        if o["name"] in detail_data:
            dth = f'padding:10px 12px;color:{T["muted"]};font-size:12.5px;font-weight:600;text-transform:uppercase;letter-spacing:.05em;text-align:right;border-bottom:1px solid {T["border"]};'
            dtd = f'padding:10px 12px;text-align:right;font-size:14px;color:{T["ink"]};border-bottom:1px solid {T["border"]};'
            detail_rows = (f'<tr id="detail_{office_key}" style="display:none;"><td colspan="14" style="padding:0 0 0 24px;background:{T["sunken"]};">'
                           f'<table style="width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;">'
                           f'<tr><th style="{dth}text-align:left;">Campaign</th><th style="{dth}">Unique Leads</th><th style="{dth}">New Leads</th>'
                           f'<th style="{dth}">Apt</th><th style="{dth}">Quote</th><th style="{dth}">Customers</th><th style="{dth}">Sales</th></tr>')
            sorted_detail = sorted(detail_data[o["name"]], key=lambda x: (-x["ul"], -x["sales"]))
            for d in sorted_detail:
                detail_rows += (
                    f'<tr><td style="{dtd}text-align:left;font-weight:500;">{d["campaign"]}</td>'
                    f'<td style="{dtd}">{d["ul"]:,}</td><td style="{dtd}">{d["nl"]:,}</td>'
                    f'<td style="{dtd}">{d["apt"]:,}</td><td style="{dtd}">{d["quote"]:,}</td>'
                    f'<td style="{dtd}">{d["cust"]:,}</td><td style="{dtd}">${d["sales"]:,.0f}</td></tr>'
                )
            detail_rows += '</table></td></tr>'

        has_detail = o["name"] in detail_data
        expand_btn = (f'<span class="caret" id="btn_{office_key}">▸</span>') if has_detail else '<span class="caret"></span>'

        rows_html += f"""<tr onclick="{'toggleDetail(\''+office_key+'\')' if has_detail else ''}" style="cursor:{'pointer' if has_detail else 'default'};">
          <td>{expand_btn}{o["name"]}</td>
          <td>{o["ul"]:,}</td>
          <td>{o["nl"]:,}</td>
          <td>{o["apt"]:,}</td>
          <td>{o["quote"]:,}</td>
          <td>{o["cust"]:,}</td>
          <td>{money(o["sales"])}</td>
          <td>{o["nlc"]:,}</td>
          <td>{money(o["nl_sales"])}</td>
          <td>{bar_l}</td>
          <td>{bar_s}</td>
          <td>{al_badge}</td>
          <td>{oa_str}</td>
          <td>{ol_badge}</td>
        </tr>""" + detail_rows

    import json as _json
    share_h = max(len(pie_names) * 38 + 80, 260)
    tab2_html = IFRAME_CSS + f"""
    <style>
      table.dt td, table.dt thead th{{padding-left:9px;padding-right:9px;}}
      .caret{{display:inline-block;width:18px;color:{T['subtle']};font-size:13px;}}
      .tbl-wrap{{background:{T['surface']};border:1px solid {T['border']};border-radius:12px;overflow:auto;margin:12px 0 16px;
        box-shadow:0 1px 2px rgba(22,35,28,.05);}}
    </style>
    <div class="tbl-wrap">
    <table class="dt">
      <thead><tr>
        <th>Regional Office</th><th>Unique Leads</th><th>New Leads</th><th>Apt</th><th>Quote</th>
        <th>Customers</th><th>Sales</th><th>NL Customers</th><th>NL Sales</th>
        <th>Leads %</th><th>Sales %</th><th>Apt/Leads</th><th>Order/Apt</th><th>Order/Leads</th>
      </tr></thead>
      <tbody>{rows_html}
      <tr class="total">
        <td><span class="caret"></span>Total</td>
        <td>{total_ul:,}</td><td>{total_nl:,}</td><td>{total_apt:,}</td><td>{total_quote:,}</td>
        <td>{total_cust:,}</td><td>{money(total_sales)}</td><td>{total_nlc:,}</td><td>{money(total_nls)}</td>
        <td colspan="5"></td>
      </tr></tbody>
    </table></div>
    <div style="font-size:14px;color:{T['subtle']};margin:-6px 0 16px 2px;">Click an office to see its campaigns. Green chips mark rates above the office average.</div>
    <div class="panel">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
        <div class="panel-title" style="margin:0;">Share of leads vs share of sales</div>
        <div class="legend"><span><i style="background:{T['brand']}"></i>Leads % of total</span><span><i style="background:{T['google']}"></i>Sales % of total</span></div>
      </div>
      <div style="position:relative;height:{share_h}px;"><canvas id="share"></canvas></div>
    </div>
    <script>
    function toggleDetail(key){{
      var row=document.getElementById('detail_'+key);
      var btn=document.getElementById('btn_'+key);
      if(row){{
        var showing=row.style.display!=='none';
        row.style.display=showing?'none':'table-row';
        if(btn)btn.textContent=showing?'▸':'▾';
      }}
    }}
    </script>
    {CHARTJS}
    <script>
    new Chart(document.getElementById('share'),{{type:'bar',
      data:{{labels:{_json.dumps(pie_names)},datasets:[
        {{label:'Leads',data:{_json.dumps(pie_leads)},backgroundColor:'{T['brand']}',borderRadius:3,barPercentage:.8,categoryPercentage:.7}},
        {{label:'Sales',data:{_json.dumps(pie_sales)},backgroundColor:'{T['google']}',borderRadius:3,barPercentage:.8,categoryPercentage:.7}}]}},
      options:{{indexAxis:'y',responsive:true,maintainAspectRatio:false,
        plugins:{{legend:{{display:false}},tooltip:{{callbacks:{{label:c=>' '+c.dataset.label+': '+c.parsed.x.toFixed(1)+'%'}}}}}},
        scales:{{x:{{min:0,ticks:{{callback:v=>v+'%'}},grid:{{color:'#EEF2EF'}},border:{{display:false}}}},
                 y:{{grid:{{display:false}},ticks:{{color:'{T['ink']}',font:{{size:14}}}}}}}}}}}});
    </script>"""
    st.components.v1.html(tab2_html, height=len(offices_sorted)*50 + share_h + 260, scrolling=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — Campaign Performance
# ══════════════════════════════════════════════════════════════════════════════
with tab3:
    import json
    MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]

    # Date selectors
    c1,c2,c3,c4,c5 = st.columns([1,1,0.3,1,1])
    with c1: t3_fm = st.selectbox("From Month", MONTHS, index=0, key="t3fm")
    with c2: t3_fy = st.selectbox("From Year", [2025,2026], index=0, key="t3fy")
    with c3: st.markdown(f"<div style='padding-top:34px;text-align:center;color:{T['subtle']};font-size:13px;'>to</div>", unsafe_allow_html=True)
    with c4: t3_tm = st.selectbox("To Month", MONTHS, index=MONTHS.index(yesterday.strftime("%b")), key="t3tm")
    with c5: t3_ty = st.selectbox("To Year", [2025,2026], index=[2025,2026].index(yesterday.year) if yesterday.year in (2025,2026) else 1, key="t3ty")

    fm_idx = MONTHS.index(t3_fm)
    tm_idx = MONTHS.index(t3_tm)
    section(f"Campaign performance · {t3_fm} {t3_fy} – {t3_tm} {t3_ty}", "Click any row to chart it below")

    # Build selected months
    sel_months = []
    y, m = t3_fy, fm_idx
    while y < t3_ty or (y == t3_ty and m <= tm_idx):
        sel_months.append((y, m))
        m += 1
        if m > 11: m = 0; y += 1

    camp_data = get_campaign_data()

    def gv(c, yr, mo, f):
        s = str(yr)
        if s in c["trend"]:
            return c["trend"][s].get(f, [0]*12)[mo]
        return 0

    def isPmax(n): return "performance max" in n.lower() or "pmax" in n.lower()
    def isBrand(n): return "brand" in n.lower()

    # Aggregate each campaign
    rows = []
    for c in camp_data:
        t = {f: sum(gv(c,yr,mo,f) for yr,mo in sel_months)
             for f in ["clicks","cost","conv","leads","apt","cust","sales"]}
        if t["cost"] <= 0 and t["clicks"] <= 0 and t["leads"] <= 0:
            continue
        t["roi"] = (t["sales"]-t["cost"])/t["cost"]*100 if t["cost"]>0 else 0
        t["cpc"] = t["cost"]/t["conv"] if t["conv"]>0 else 0
        t["al"]  = t["apt"]/t["leads"]*100 if t["leads"]>0 else 0
        t["oa"]  = t["cust"]/t["apt"]*100  if t["apt"]>0  else 0
        t["name"] = c["name"]
        rows.append(t)

    rows.sort(key=lambda x: (-x["sales"], -x["roi"]))

    active = [r["name"] for r in rows]
    avg_al = sum(r["al"] for r in rows if r["al"]>0) / max(sum(1 for r in rows if r["al"]>0),1)
    avg_oa = sum(r["oa"] for r in rows if r["oa"]>0) / max(sum(1 for r in rows if r["oa"]>0),1)

    def sg(names):
        t = {f: sum(r[f] for r in rows if r["name"] in names)
             for f in ["clicks","cost","conv","leads","apt","cust","sales"]}
        t["roi"] = (t["sales"]-t["cost"])/t["cost"]*100 if t["cost"]>0 else 0
        t["cpc"] = t["cost"]/t["conv"] if t["conv"]>0 else 0
        t["al"]  = t["apt"]/t["leads"]*100 if t["leads"]>0 else 0
        t["oa"]  = t["cust"]/t["apt"]*100  if t["apt"]>0  else 0
        return t

    pmax_n = [r["name"] for r in rows if isPmax(r["name"])]
    srch_n = [r["name"] for r in rows if not isPmax(r["name"])]
    snb_n  = [r["name"] for r in rows if not isPmax(r["name"]) and not isBrand(r["name"])]
    tot = sg(active); pmax = sg(pmax_n); srch = sg(srch_n); snb = sg(snb_n)

    # ── Region grouping (same as the June report). Edit here if campaigns change. ──
    def region_of(n):
        l = n.lower()
        if "demand gen" in l or "vrc" in l:
            if "san diego" in l: return "San Diego"
            if any(k in l for k in ["phoenix","austin","las vegas"]): return "Emerging Markets"
            if "bay area" in l: return "NorCal"
            return "Other"
        if "pmax" in l or "performance max" in l: return "PMAX"
        if "brand" in l: return "Brand"
        if "rlsa" in l: return "RLSA"
        if "competitors" in l: return "Competitors"
        if "commercial" in l: return "Commercial"
        if any(k in l for k in ["inland empire","orange county","pasadena","ventura county","ie - palm springs"]): return "LA"
        if "san diego" in l: return "San Diego"
        if any(k in l for k in ["bay area","central coast","fresno","sacramento","bakersfield"]): return "NorCal"
        if any(k in l for k in ["arizona","austin","tucson","las vegas","san antonio","utah"]): return "Emerging Markets"
        return "Other"
    reg_n = {}
    for n in active:
        reg_n.setdefault(region_of(n), []).append(n)
    def rn(*keys): return [n for k in keys for n in reg_n.get(k, [])]
    reg_groups = [  # (label, campaign names, background, trend key, indent)
        ("LA",               rn("LA"),                                   "#FFFFFF", "__r_la__",   True),
        ("San Diego",        rn("San Diego"),                            "#FFFFFF", "__r_sd__",   True),
        ("SoCal (LA + San Diego)", rn("LA","San Diego"),                 "#F8FAF8", "__r_socal__",False),
        ("NorCal",           rn("NorCal"),                               "#F8FAF8", "__r_nor__",  False),
        ("Emerging Markets", rn("Emerging Markets"),                     "#F8FAF8", "__r_em__",   False),
        ("Competitors",      rn("Competitors"),                          "#F8FAF8", "__r_comp__", False),
        ("Commercial",       rn("Commercial"),                           "#F8FAF8", "__r_comm__", False),
        ("Total Paid Search",rn("LA","San Diego","NorCal","Emerging Markets","Competitors","Commercial"), "#E6F2EB", "__r_ps__", False),
        ("Brand",            rn("Brand"),                                "#F8FAF8", "__r_brand__",False),
        ("PMAX",             rn("PMAX"),                                 "#F8FAF8", "__r_pmax__", False),
        ("RLSA",             rn("RLSA"),                                 "#F8FAF8", "__r_rlsa__", False),
    ]
    if reg_n.get("Other"):
        reg_groups.append(("Other / unassigned", rn("Other"), "#FCE8E6", "__r_other__", False))

    # Build trend data for chart
    def trend(names_or_name, field):
        ty_v, ly_v = [], []
        for yr, mo in sel_months:
            if isinstance(names_or_name, list):
                ty = sum(gv(c,yr,mo,field)   for c in camp_data if c["name"] in names_or_name)
                ly = sum(gv(c,yr-1,mo,field) for c in camp_data if c["name"] in names_or_name)
            else:
                c = next((c for c in camp_data if c["name"]==names_or_name), None)
                ty = gv(c,yr,mo,field)   if c else 0
                ly = gv(c,yr-1,mo,field) if c else 0
            ty_v.append(ty); ly_v.append(ly)
        return ty_v, ly_v

    def roi_trend(names_or_name):
        cost_ty, cost_ly   = trend(names_or_name, "cost")
        sales_ty, sales_ly = trend(names_or_name, "sales")
        roi_ty = [(s-c)/c*100 if c>0 else 0 for c,s in zip(cost_ty, sales_ty)]
        roi_ly = [(s-c)/c*100 if c>0 else 0 for c,s in zip(cost_ly, sales_ly)]
        return roi_ty, roi_ly

    def build(names_or_name):
        d = {}
        for f in ["clicks","cost","conv","leads","apt","cust","sales"]:
            ty, ly = trend(names_or_name, f)
            d[f] = ty; d[f+"_ly"] = ly
        d["roi"], d["roi_ly"] = roi_trend(names_or_name)
        return d

    all_trends = {"__total__": build(active), "__srch__": build(srch_n), "__snb__": build(snb_n)}
    if pmax_n: all_trends["__pmax__"] = build(pmax_n)
    for _l,_ns,_b,_k,_i in reg_groups:
        if _ns: all_trends[_k] = build(_ns)
    for c in camp_data:
        if c["name"] in active:
            all_trends[c["name"]] = build(c["name"])

    chart_data = json.dumps({"labels": [f"{MONTHS[mo]} {yr}" for yr,mo in sel_months], "trends": all_trends})

    # Table
    def money(n): return f"${float(n):,.0f}"
    def f2(n):
        try:
            v = float(n)
            return "0" if v==0 else f"{v:,.2f}".rstrip("0").rstrip(".")
        except: return "0"
    def badge(v, avg, s="%"):
        up = v >= avg
        return f'<span class="chip {"up" if up else "down"}">{"▲" if up else "▼"} {f2(v)}{s}</span>'

    ts = "text-align:right;padding:12px 14px;border-bottom:1px solid #E2E8E4;font-size:15px;"

    def dr(r, bg=""):
        nm = r["name"].replace("'","\\'")
        return (f'<tr style="background:{bg};cursor:pointer;" onclick="sel(this,\'{nm}\')">'
            f'<td style="text-align:left;padding:12px 14px;border-bottom:1px solid #E2E8E4;font-weight:500;font-size:15px;">{r["name"]}</td>'
            f'<td style="{ts}">{f2(r["clicks"])}</td>'
            f'<td style="{ts}">{money(r["cost"])}</td>'
            f'<td style="{ts}">{f2(r["conv"])}</td>'
            f'<td style="{ts}">{"$"+f2(r["cpc"]) if r["cpc"]>0 else "—"}</td>'
            f'<td style="{ts}">{f2(r["leads"])}</td>'
            f'<td style="{ts}">{f2(r["apt"])}</td>'
            f'<td style="{ts}">{f2(r["cust"])}</td>'
            f'<td style="{ts}">{money(r["sales"])}</td>'
            f'<td style="{ts}">{badge(r["roi"],0)}</td>'
            f'<td style="{ts}">{badge(r["al"],avg_al)}</td>'
            f'<td style="{ts}">{badge(r["oa"],avg_oa)}</td>'
            f'</tr>')

    def sr(label, r, bg, key):
        k = key.replace("'","\\'")
        lb = label.replace("'","\\'")
        return (f'<tr style="background:{bg};font-weight:700;cursor:pointer;" onclick="sel(this,\'{k}\')">'
            f'<td style="text-align:left;padding:12px 14px;font-size:15px;border-bottom:1px solid #E2E8E4;">{label}</td>'
            f'<td style="{ts}">{f2(r["clicks"])}</td>'
            f'<td style="{ts}">{money(r["cost"])}</td>'
            f'<td style="{ts}">{f2(r["conv"])}</td>'
            f'<td style="{ts}">{"$"+f2(r["cpc"]) if r["cpc"]>0 else "—"}</td>'
            f'<td style="{ts}">{f2(r["leads"])}</td>'
            f'<td style="{ts}">{f2(r["apt"])}</td>'
            f'<td style="{ts}">{f2(r["cust"])}</td>'
            f'<td style="{ts}">{money(r["sales"])}</td>'
            f'<td style="{ts}">{f2(r["roi"])}%</td>'
            f'<td style="{ts}">{f2(r["al"])}%</td>'
            f'<td style="{ts}">{f2(r["oa"])}%</td>'
            f'</tr>')

    reg_body = ""
    for _l,_ns,_b,_k,_i in reg_groups:
        if not _ns: continue
        _lab = ("&nbsp;&nbsp;&nbsp;&nbsp;" + _l) if _i else _l
        reg_body += sr(_lab, sg(_ns), _b, _k)
    reg_body += sr("Total Google Spend", tot, "#0F6B3F;color:#fff", "__total__")
    reg_html = ('<div class="seg">'
        '<button class="vb on" id="vb_c" onclick="sv(\'c\')">By Campaign</button>'
        '<button class="vb" id="vb_r" onclick="sv(\'r\')">By Region</button></div>'
        '<div id="regwrap" style="display:none;overflow-x:auto;margin-bottom:16px;"><table><thead><tr>'
        '<th style="text-align:left;min-width:180px;">Region</th>'
        '<th>Clicks</th><th>Cost</th><th>Conv.</th><th>Cost/Conv</th><th>Leads</th><th>Apt</th>'
        '<th>Customers</th><th>Sales</th><th>ROI</th><th>Apt/Lead</th><th>Order/Apt</th>'
        '</tr></thead><tbody>' + reg_body + '</tbody></table></div>')

    tbody = sr("Total",tot,"#0F6B3F;color:#fff","__total__")
    tbody += "".join(dr(r,"#F8FAF8" if i%2==1 else "") for i,r in enumerate(rows))
    tfoot = ""
    if pmax_n: tfoot += sr("PMax Total",pmax,"#F8FAF8","__pmax__")
    tfoot += sr("All Search",srch,"#E6F2EB","__srch__")
    tfoot += sr("Search without Brand",snb,"#F8FAF8","__snb__")

    html_part1 = IFRAME_CSS + """
<style>
body{margin:0;}
#regwrap,#campwrap{background:#FFFFFF;border:1px solid #E2E8E4;border-radius:12px;box-shadow:0 1px 2px rgba(22,35,28,.05);}
table{width:100%;border-collapse:separate;border-spacing:0;white-space:nowrap;font-size:15px;font-variant-numeric:tabular-nums;color:#16231C;}
thead th{position:sticky;top:0;background:#F8FAF8;padding:12px 14px;font-size:12.5px;font-weight:600;color:#55655C;
  text-transform:uppercase;letter-spacing:.05em;text-align:right;border-bottom:1px solid #E2E8E4;}
th:first-child{text-align:left;}
tbody tr:hover td{background:#F1F5F2;}
tr.sel td{background:#E6F2EB!important;box-shadow:inset 0 0 0 0 #0F6B3F;}
tr.sel td:first-child{box-shadow:inset 3px 0 0 #0F6B3F;}
.cb{margin-top:14px;}
.mt{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px;}
.mb{font:500 14px Inter,sans-serif;padding:7px 15px;border-radius:999px;border:1px solid #E2E8E4;cursor:pointer;background:#fff;color:#55655C;}
.mb:hover{border-color:#0F6B3F;color:#0F6B3F;}
.mb.on{background:#0F6B3F;color:#fff;border-color:#0F6B3F;}
.seg{display:inline-flex;background:#E9EEEA;border-radius:8px;padding:3px;margin:2px 0 12px;}
.vb{font:500 15px Inter,sans-serif;padding:8px 18px;border-radius:6px;border:none;cursor:pointer;background:transparent;color:#55655C;}
.vb.on{background:#fff;color:#16231C;box-shadow:0 1px 2px rgba(22,35,28,.12);}
</style>
""" + reg_html + """
<div id="campwrap" style="overflow-x:auto;">
<table>
<thead><tr>
<th style="text-align:left;min-width:180px;">Campaign</th>
<th>Clicks</th><th>Cost</th><th>Conv.</th><th>Cost/Conv</th>
<th>Leads</th><th>Apt</th><th>Customers</th><th>Sales</th>
<th>ROI</th><th>Apt/Lead</th><th>Order/Apt</th>
</tr></thead>
<tbody id="tb">""" + tbody + """</tbody>
<tfoot>""" + tfoot + """</tfoot>
</table></div>
<div class="cb panel">
<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
<div id="ctitle" style="font-size:18px;font-weight:600;color:#16231C;">Total — Trend</div>
<div class="legend">
<span><i style="background:#0F6B3F"></i>This period</span>
<span><i style="background:#A9CDB9"></i>Same months last year</span>
</div>
</div>
<div class="mt">
<button class="mb on" onclick="sm('clicks',this)">Clicks</button>
<button class="mb" onclick="sm('cost',this)">Cost</button>
<button class="mb" onclick="sm('conv',this)">Conversions</button>
<button class="mb" onclick="sm('leads',this)">Leads</button>
<button class="mb" onclick="sm('apt',this)">Appointments</button>
<button class="mb" onclick="sm('cust',this)">Customers</button>
<button class="mb" onclick="sm('sales',this)">Sales</button>
<button class="mb" onclick="sm('roi',this)">ROI %</button>
</div>
<div style="position:relative;height:340px;"><canvas id="cc"></canvas></div>
</div>
""" + CHARTJS + """
<script>
var D="""

    html_part2 = """;
var sk='__total__',cm='clicks',ch=null;
function sel(row,key){
  if(sk===key){sk='__total__';document.querySelectorAll('tr').forEach(function(r){r.classList.remove('sel');});}
  else{document.querySelectorAll('tr').forEach(function(r){r.classList.remove('sel');});row.classList.add('sel');sk=key;}
  document.getElementById('ctitle').textContent=(sk==='__total__'?'Total':key)+' — Trend';
  draw();
}
function sv(v){
  document.getElementById('campwrap').style.display=(v==='c'?'block':'none');
  document.getElementById('regwrap').style.display=(v==='r'?'block':'none');
  document.getElementById('vb_c').classList.toggle('on',v==='c');
  document.getElementById('vb_r').classList.toggle('on',v==='r');
  sk='__total__';document.querySelectorAll('tr').forEach(function(r){r.classList.remove('sel');});
  document.getElementById('ctitle').textContent='Total — Trend';draw();
}
function sm(m,btn){cm=m;document.querySelectorAll('.mb').forEach(function(b){b.classList.remove('on');});btn.classList.add('on');draw();}
function draw(){
  var t=D.trends[sk]||D.trends['__total__'];
  var isR=cm==='roi';
  if(ch){ch.destroy();ch=null;}
  ch=new Chart(document.getElementById('cc'),{type:'line',data:{labels:D.labels,datasets:[
    {label:'This period',data:t[cm]||[],borderColor:'#0F6B3F',backgroundColor:'rgba(15,107,63,0.08)',fill:true,tension:0.3,borderWidth:2.5,pointRadius:3,pointBackgroundColor:'#0F6B3F'},
    {label:'Last year',data:t[cm+'_ly']||[],borderColor:'#A9CDB9',backgroundColor:'rgba(0,0,0,0)',fill:false,tension:0.3,borderWidth:2,pointRadius:2,borderDash:[5,4]}
  ]},options:{responsive:true,maintainAspectRatio:false,interaction:{mode:'index',intersect:false},plugins:{legend:{display:false},tooltip:{callbacks:{label:function(c){return ' '+c.dataset.label+': '+(isR?c.parsed.y.toFixed(1)+'%':c.parsed.y.toLocaleString(undefined,{maximumFractionDigits:2}));}}}},scales:{x:{ticks:{maxRotation:45,autoSkip:true},grid:{display:false},border:{color:'#E2E8E4'}},y:{beginAtZero:!isR,ticks:{maxTicksLimit:6,callback:function(v){return isR?v.toFixed(0)+'%':v.toLocaleString();}},grid:{color:'#EEF2EF'},border:{display:false}}}}});
}
draw();
</script>"""

    st.components.v1.html(html_part1 + chart_data + html_part2, height=len(rows)*50+len(reg_groups)*50+900, scrolling=False)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — Territory Comparison (Google vs Bing split bar design)
# ══════════════════════════════════════════════════════════════════════════════
with tab4:
    MONTH_NUM4 = {"Jan":1,"Feb":2,"Mar":3,"Apr":4,"May":5,"Jun":6,
                  "Jul":7,"Aug":8,"Sep":9,"Oct":10,"Nov":11,"Dec":12}
    MONTHS4 = list(MONTH_NUM4.keys())

    section("Google vs Bing by territory", "Unique leads, appointments and sales from each channel")
    fc1, fc2, fc3, fc4 = st.columns(4)
    with fc1: t4_fm = st.selectbox("From month", MONTHS4, index=0, key="t4_fm")
    with fc2: t4_fy = st.selectbox("From year", ["2026"], index=0, key="t4_fy")
    with fc3: t4_tm = st.selectbox("To month", MONTHS4, index=MONTHS4.index(yesterday.strftime("%b")), key="t4_tm")
    with fc4: t4_ty = st.selectbox("To year", ["2026"], index=0, key="t4_ty")

    g_offices = get_regional_data(2026, MONTH_NUM4[t4_fm], 2026, MONTH_NUM4[t4_tm])
    b_offices = get_bing_regional_data(2026, MONTH_NUM4[t4_fm], 2026, MONTH_NUM4[t4_tm])

    g_map = {o["name"]: o for o in g_offices}
    b_map = {o["name"]: o for o in b_offices}

    def sv4(v):
        try: return int(float(v)) if float(v)==float(v) else 0
        except: return 0
    def fmts4(v):
        if v >= 1_000_000: return f"${v/1_000_000:.1f}M"
        if v >= 1_000: return f"${v/1_000:.0f}K"
        return f"${v:,.0f}"

    JUNK = ["0","nan",""]
    all_regions = [r for r in set(list(g_map.keys())+list(b_map.keys()))
                   if r and r not in JUNK and "appointment set" not in r.lower()]
    all_regions = [r for r in all_regions
                   if sv4(g_map.get(r,{}).get("ul",0))+sv4(b_map.get(r,{}).get("ul",0)) > 0]
    all_regions = sorted(all_regions,
        key=lambda r: -(float(g_map.get(r,{}).get("sales",0) or 0)+float(b_map.get(r,{}).get("sales",0) or 0)))

    # Summary totals
    g_ul=sum(o["ul"] for o in g_offices); b_ul=sum(o["ul"] for o in b_offices)
    g_apt=sum(o["apt"] for o in g_offices); b_apt=sum(o["apt"] for o in b_offices)
    g_cust=sum(o["cust"] for o in g_offices); b_cust=sum(o["cust"] for o in b_offices)
    g_sales=sum(o["sales"] for o in g_offices); b_sales=sum(o["sales"] for o in b_offices)

    def pct_bar4(g, b):
        t = g + b
        gw = round(g/t*100) if t else 50
        return (f'<div style="height:5px;background:#E2E8E4;border-radius:999px;margin-top:8px;display:flex;overflow:hidden;">' +
                f'<div style="width:{gw}%;background:#2B63B0;height:100%;"></div>' +
                f'<div style="width:{100-gw}%;background:#E08A1E;height:100%;"></div></div>')

    card_s = "background:#FFFFFF;border:1px solid #E2E8E4;border-radius:12px;padding:16px;box-shadow:0 1px 2px rgba(22,35,28,.05);"
    lbl_s  = "font-size:14px;font-weight:600;color:#55655C;text-transform:uppercase;letter-spacing:.06em;margin-bottom:6px;"
    val_s  = "font-size:36px;font-weight:700;color:#16231C;margin-bottom:8px;font-variant-numeric:tabular-nums;"
    gb_s   = "display:flex;gap:8px;margin-bottom:6px;"
    gtag_s = "font-size:14px;font-weight:700;padding:2px 9px;border-radius:999px;background:#2B63B0;color:#fff;"
    btag_s = "font-size:14px;font-weight:700;padding:2px 9px;border-radius:999px;background:#E08A1E;color:#16231C;"

    def card4(lbl, total, gv, bv, bar_fn):
        return (f'<div style="{card_s}">' +
                f'<div style="{lbl_s}">{lbl}</div>' +
                f'<div style="{val_s}">{total}</div>' +
                f'<div style="{gb_s}"><span style="{gtag_s}">G {gv}</span><span style="{btag_s}">B {bv}</span></div>' +
                bar_fn + '</div>')

    summary_html = (
        f'<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:20px;">' +
        card4("Total leads", f"{g_ul+b_ul:,}", f"{g_ul:,}", f"{b_ul:,}", pct_bar4(g_ul,b_ul)) +
        card4("Appointments", f"{g_apt+b_apt:,}", f"{g_apt:,}", f"{b_apt:,}", pct_bar4(g_apt,b_apt)) +
        card4("Customers", f"{g_cust+b_cust:,}", f"{g_cust:,}", f"{b_cust:,}", pct_bar4(g_cust,b_cust)) +
        card4("Sales", fmts4(g_sales+b_sales), fmts4(g_sales), fmts4(b_sales), pct_bar4(int(g_sales),int(b_sales))) +
        '</div>'
    )

    def split_bar(g, b):
        t = g + b
        gw = round(g/t*100) if t else 50
        bw = 100 - gw
        return (f'<div style="display:flex;align-items:center;gap:6px;">' +
                f'<span style="font-size:13px;font-weight:600;color:#2B63B0;width:36px;text-align:right;">{gw}%</span>' +
                f'<div style="flex:1;display:flex;height:10px;border-radius:5px;overflow:hidden;">' +
                f'<div style="width:50%;display:flex;justify-content:flex-end;">' +
                f'<div style="width:{gw*2 if gw<=50 else 100}%;background:#2B63B0;height:100%;border-radius:5px 0 0 5px;"></div></div>' +
                f'<div style="width:50%;display:flex;">' +
                f'<div style="width:{bw*2 if bw<=50 else 100}%;background:#E08A1E;height:100%;border-radius:0 5px 5px 0;"></div></div>' +
                f'</div>' +
                f'<span style="font-size:13px;font-weight:600;color:#9A5508;width:36px;">{bw}%</span>' +
                f'</div>')

    # Build rows
    rows_html = ""
    tot_gul=tot_gapt=tot_gsales=0
    tot_bul=tot_bapt=tot_bsales=0

    for reg in all_regions:
        g=g_map.get(reg,{}); b=b_map.get(reg,{})
        gul=sv4(g.get("ul",0)); gapt=sv4(g.get("apt",0)); gs=float(g.get("sales",0) or 0)
        bul=sv4(b.get("ul",0)); bapt=sv4(b.get("apt",0)); bs=float(b.get("sales",0) or 0)
        tot_gul+=gul; tot_gapt+=gapt; tot_gsales+=gs
        tot_bul+=bul; tot_bapt+=bapt; tot_bsales+=bs

        td  = "padding:12px 12px;border-bottom:1px solid #E2E8E4;text-align:right;font-size:15px;font-variant-numeric:tabular-nums;"
        tdl = "padding:12px 12px 12px 16px;border-bottom:1px solid #E2E8E4;text-align:left;font-size:15px;font-weight:500;color:#16231C;"
        rows_html += (
            f'<tr>' +
            f'<td style="{tdl}">{reg}</td>' +
            f'<td style="{td};color:#2B63B0;">{gul:,}</td>' +
            f'<td style="{td};color:#2B63B0;">{gapt:,}</td>' +
            f'<td style="{td};color:#2B63B0;">{fmts4(gs)}</td>' +
            f'<td style="{td};color:#9A5508;">{bul:,}</td>' +
            f'<td style="{td};color:#9A5508;">{bapt:,}</td>' +
            f'<td style="{td};color:#9A5508;">{fmts4(bs)}</td>' +
            f'<td style="padding:8px 10px;min-width:150px;border-bottom:1px solid #E2E8E4;">{split_bar(gul,bul)}</td>' +
            f'<td style="padding:8px 10px;min-width:150px;border-bottom:1px solid #E2E8E4;">{split_bar(int(gs),int(bs))}</td>' +
            f'<td style="{td};font-weight:500;">{gul+bul:,}</td>' +
            f'<td style="{td};font-weight:500;">{fmts4(gs+bs)}</td>' +
            f'</tr>'
        )

    # Total row
    rows_html += (
        f'<tr style="background:#E6F2EB;font-weight:700;">' +
        f'<td style="text-align:left;padding:8px 8px 8px 12px;font-size:15px;font-weight:700;color:#0B4F2E;">Total</td>' +
        f'<td style="text-align:right;padding:8px;font-size:15px;color:#2B63B0;font-weight:700;">{tot_gul:,}</td>' +
        f'<td style="text-align:right;padding:8px;font-size:15px;color:#2B63B0;font-weight:700;">{tot_gapt:,}</td>' +
        f'<td style="text-align:right;padding:8px;font-size:15px;color:#2B63B0;font-weight:700;">{fmts4(tot_gsales)}</td>' +
        f'<td style="text-align:right;padding:8px;font-size:15px;color:#9A5508;font-weight:700;">{tot_bul:,}</td>' +
        f'<td style="text-align:right;padding:8px;font-size:15px;color:#9A5508;font-weight:700;">{tot_bapt:,}</td>' +
        f'<td style="text-align:right;padding:8px;font-size:15px;color:#9A5508;font-weight:700;">{fmts4(tot_bsales)}</td>' +
        f'<td colspan="2" style="padding:8px;"></td>' +
        f'<td style="text-align:right;padding:8px;font-size:15px;color:#0B4F2E;font-weight:700;">{tot_gul+tot_bul:,}</td>' +
        f'<td style="text-align:right;padding:8px;font-size:15px;color:#0B4F2E;font-weight:700;">{fmts4(tot_gsales+tot_bsales)}</td>' +
        f'</tr>'
    )

    th = "padding:10px 12px;font-size:12.5px;color:#55655C;text-transform:uppercase;letter-spacing:.05em;text-align:right;font-weight:600;"
    legend = ('<div style="display:flex;gap:16px;margin-bottom:10px;align-items:center;">' +
              '<span style="display:flex;align-items:center;gap:5px;font-size:15px;color:#55655C;">' +
              '<span style="width:10px;height:10px;border-radius:2px;background:#2B63B0;display:inline-block;"></span>Google</span>' +
              '<span style="display:flex;align-items:center;gap:5px;font-size:15px;color:#55655C;">' +
              '<span style="width:10px;height:10px;border-radius:2px;background:#E08A1E;display:inline-block;"></span>Bing</span>' +
              '</div>')

    table_html = f"""
{legend}
<div style="background:#fff;border:1px solid #E2E8E4;border-radius:12px;overflow:hidden;overflow-x:auto;font-family:Inter,system-ui,sans-serif;color:#16231C;">
<table style="width:100%;border-collapse:collapse;min-width:900px;">
<thead>
  <tr>
    <th rowspan="2" style="background:#F8FAF8;text-align:left;padding:8px 14px;font-size:11px;font-weight:600;color:#55655C;text-transform:uppercase;letter-spacing:.05em;min-width:150px;border-bottom:1px solid #E2E8E4;">Region</th>
    <th colspan="3" style="{th}background:#2B63B0;color:#fff;text-align:center;">Google</th>
    <th colspan="3" style="{th}background:#E08A1E;color:#16231C;text-align:center;">Bing</th>
    <th colspan="2" style="{th}background:#F8FAF8;text-align:center;">Split</th>
    <th colspan="2" style="{th}background:#F8FAF8;text-align:center;">Total</th>
  </tr>
  <tr style="background:#F8FAF8;">
    <th style="{th}border-bottom:1px solid #E2E8E4;">Leads</th><th style="{th}border-bottom:1px solid #E2E8E4;">Apt</th><th style="{th}border-bottom:1px solid #E2E8E4;">Sales</th>
    <th style="{th}border-bottom:1px solid #E2E8E4;">Leads</th><th style="{th}border-bottom:1px solid #E2E8E4;">Apt</th><th style="{th}border-bottom:1px solid #E2E8E4;">Sales</th>
    <th style="{th}border-bottom:1px solid #E2E8E4;text-align:center;">Leads</th><th style="{th}border-bottom:1px solid #E2E8E4;text-align:center;">Sales</th>
    <th style="{th}border-bottom:1px solid #E2E8E4;">Leads</th><th style="{th}border-bottom:1px solid #E2E8E4;">Sales</th>
  </tr>
</thead>
<tbody>{rows_html}</tbody>
</table>
</div>
"""

    st.markdown(summary_html, unsafe_allow_html=True)
    st.components.v1.html(FONT_LINK + '<div style="font-family:Inter,system-ui,sans-serif;color:#16231C;">' + table_html + "</div>", height=len(all_regions)*50+200, scrolling=True)
