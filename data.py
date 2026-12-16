# data.py v3.0
# Reads all data from dashboard_data.xlsx
import streamlit as st
# Tab1_KPI: one row per campaign (All, Brand, Search, Display, Local)
# Tab2_Regional: one row per regional office
# Tab3_Campaign: one row per campaign per month
from datetime import date
import os
import pandas as pd

# Base campaigns — will be extended dynamically from Excel
CAMPAIGNS_BASE = {
    "all": "All campaigns",
}


SHEET_ID      = "1XXbTwhhbeh-VFV1Kik_YnvjcbmFd8M7V8Pdb57n14VU"
BING_SHEET_ID = "1SNYa9gzDTmXqwIMz4j8kBxCsqnRlIZop_iByLqCpPTU"

@st.cache_resource
def _gspread_client():
    import gspread
    from google.oauth2.service_account import Credentials
    creds = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"],
        scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"],
    )
    return gspread.authorize(creds)

@st.cache_data(ttl=300)
def _read_sheet(tab_name: str, header_row: int = 0) -> pd.DataFrame:
    """Fetch worksheet via gspread — cached 5 min to avoid quota errors."""
    gc = _gspread_client()
    ws = gc.open_by_key(SHEET_ID).worksheet(tab_name)
    rows = ws.get_all_values()
    if not rows or len(rows) <= header_row:
        return pd.DataFrame()
    headers = [str(h).strip() if str(h).strip() else f"col_{i}"
               for i, h in enumerate(rows[header_row])]
    data = rows[header_row + 1:]
    n = len(headers)
    data = [r + [""] * (n - len(r)) for r in data]
    df = pd.DataFrame(data, columns=headers)
    df = df.replace("", pd.NA)
    return df


@st.cache_data(ttl=300)
def get_campaigns():
    """Load only active campaigns (non-zero TY Cost or TY Leads) from Tab1_KPI sheet."""
    try:
        df = _read_sheet("Tab1_KPI", header_row=0)
        col_names = ["campaign","ty_conv","ty_conv_invoca","ty_conv_form","ty_cost",
                     "ty_leads","ty_crm_invoca","ty_crm_form","ty_apt","ty_cust",
                     "ty_cpl","ty_cpa","ty_roi","ly_conv","ly_cost","ly_leads",
                     "ly_apt","ly_cust","ly_cpl","ly_cpa","ly_roi","lyf_conv",
                     "lyf_cost","lyf_leads","lyf_apt","lyf_cust","bud_cost",
                     "lm_leads","lm_apt","date"]
        df = df.iloc[:, :len(col_names)]
        df.columns = col_names[:len(df.columns)]
        campaigns = {}
        for _, row in df.iterrows():
            name = _norm(str(row.get("campaign", "")))
            if not name or name in ["nan", "Yellow=TY", "Campaign"]:
                continue
            try:
                ty_cost  = float(row.get("ty_cost",  0) or 0)
                ty_leads = float(row.get("ty_leads", 0) or 0)
            except:
                ty_cost, ty_leads = 0, 0
            if name == "All campaigns" or ty_cost > 0 or ty_leads > 0:
                campaigns[name] = name
        return campaigns if campaigns else CAMPAIGNS_BASE
    except Exception as e:
        st.error(f"get_campaigns error: {e}")
        return CAMPAIGNS_BASE

CAMPAIGNS = CAMPAIGNS_BASE  # will be overridden at runtime

def _sv(val):
    try:
        v = float(val)
        return 0.0 if (v != v) else v
    except:
        return 0.0

def _norm(name):
    """Normalize campaign name: fix encoding issues and standardize dashes."""
    if not isinstance(name, str):
        return str(name)
    # Fix em/en dash to regular hyphen
    name = name.replace("–", "-").replace("—", "-")
    name = name.strip()
    return name


# ── Campaign renames that start in a given month ──────────────────────────────
# (old name, new name, (year, month) the new name starts).
# From that month on (that month included), anything recorded under the old name
# is counted under the new name. Earlier months keep the old name.
CAMPAIGN_RENAMES = [
    ("PMAX 1 - LA", "PMAX 1 - LA + Ventura (through Santa Barbara)", (2026, 10)),
]

_MONTH_NUM = {"Jan":1,"Feb":2,"Mar":3,"Apr":4,"May":5,"Jun":6,
              "Jul":7,"Aug":8,"Sep":9,"Oct":10,"Nov":11,"Dec":12,
              "January":1,"February":2,"March":3,"April":4,
              "June":6,"July":7,"August":8,"September":9,
              "October":10,"November":11,"December":12}

def _apply_campaign_renames(df, sum_cols=None, finish=None):
    """
    Move rows from the old campaign name to the new one for months on/after the
    start month in CAMPAIGN_RENAMES. df needs 'campaign', 'year' and 'month' columns.

    If sum_cols is given, rows of the new name that now share the same month
    (the old-name row and the new-name row) are added together, so one does not
    overwrite the other. 'finish' can recalculate ratio columns (like ROI) on
    those combined rows. Every other campaign is left exactly as it was.
    """
    for old, new, (ry, rm) in CAMPAIGN_RENAMES:
        old, new = _norm(old), _norm(new)
        yr = pd.to_numeric(df["year"], errors="coerce")
        mo = df["month"].astype(str).str.strip().map(_MONTH_NUM)
        moved = (df["campaign"] == old) & ((yr * 100 + mo) >= ry * 100 + rm)
        if not moved.any():
            continue
        df = df.copy()
        df.loc[moved, "campaign"] = new
        if sum_cols:
            hit = df["campaign"] == new
            part = df[hit].copy()
            part["_y"] = pd.to_numeric(part["year"], errors="coerce")
            part["_m"] = part["month"].astype(str).str.strip().map(_MONTH_NUM)
            for c in sum_cols:
                part[c] = part[c].apply(_sv)
            agg = {c: "sum" for c in sum_cols}
            agg.update({"year": "first", "month": "first"})
            merged = (part.groupby(["campaign", "_y", "_m"], as_index=False,
                                   sort=False, dropna=False)
                          .agg(agg)
                          .drop(columns=["_y", "_m"]))
            if finish:
                merged = finish(merged)
            df = pd.concat([df[~hit], merged], ignore_index=True)
    return df


# ── Tab 1: KPI Cards ──────────────────────────────────────────────────────────
@st.cache_data(ttl=300)
def get_data(campaign: str) -> dict:
    """
    Reads KPI numbers from Tab1_KPI sheet.
    One row per campaign. Columns:
    A=Campaign, B-K=TY, L-S=LY MTD, T-X=LY Full, Y-Z=Budget, AA=Date
    """
    df = _read_sheet("Tab1_KPI", header_row=0)
    df.columns = [
        "campaign",
        "ty_conv","ty_conv_invoca","ty_conv_form",
        "ty_cost",
        "ty_leads","ty_crm_invoca","ty_crm_form",
        "ty_apt","ty_cust","ty_cpl","ty_cpa","ty_roi",
        "ly_conv","ly_cost","ly_leads","ly_apt","ly_cust","ly_cpl","ly_cpa","ly_roi",
        "lyf_conv","lyf_cost","lyf_leads","lyf_apt","lyf_cust",
        "bud_cost",
        "lm_leads","lm_apt",
        "date",
    ]
    df = df.dropna(subset=["campaign"])

    # Match campaign by name directly (campaign param is the full name or key)
    df["campaign"] = df["campaign"].astype(str).apply(_norm)
    camp_norm = _norm(campaign)
    rows = df[df["campaign"] == camp_norm]
    if rows.empty:
        rows = df[df["campaign"].str.contains(camp_norm[:15], case=False, na=False)]
    if rows.empty:
        rows = df[df["campaign"].astype(str).str.contains("All", case=False, na=False)]
    if rows.empty:
        rows = df.head(1)

    r = rows.iloc[0]
    sv = lambda f: _sv(r.get(f, 0))

    return dict(
        conversions  = int(sv("ty_conv")),
        cost         = sv("ty_cost"),
        budget       = sv("bud_cost"),
        invoca       = int(sv("ty_conv_invoca")),  # Bing conv Invoca
        form         = int(sv("ty_conv_form")),     # Bing conv Form
        leads        = int(sv("ty_leads")),
        crm_invoca   = int(sv("ty_crm_invoca")),
        crm_form     = int(sv("ty_crm_form")),
        appointments = int(sv("ty_apt")),
        customers    = int(sv("ty_cust")),
        cost_per_lead= sv("ty_cpl"),
        cost_per_apt = sv("ty_cpa"),
        roi          = sv("ty_roi"),
        lm_full=dict(
            leads        = int(sv("lm_leads")),
            appointments = int(sv("lm_apt")),
        ),
        ly_mtd=dict(
            conversions=int(sv("ly_conv")), cost=sv("ly_cost"),
            leads=int(sv("ly_leads")),      appointments=int(sv("ly_apt")),
            customers=int(sv("ly_cust")),   cost_per_lead=sv("ly_cpl"),
            cost_per_apt=sv("ly_cpa"),      roi=sv("ly_roi"),
        ),
        ly_full=dict(
            conversions=int(sv("lyf_conv")), cost=sv("lyf_cost"),
            leads=int(sv("lyf_leads")),      appointments=int(sv("lyf_apt")),
            customers=int(sv("lyf_cust")),   cost_per_lead=0,
            cost_per_apt=0,                  roi=0,
        ),
    )


# ── Tab 1: ROI Charts ─────────────────────────────────────────────────────────
@st.cache_data(ttl=300)
def get_roi_data(campaign: str, start_date: date, end_date: date) -> dict:
    """Reads MTD comparison from Tab1_KPI, monthly trend from Tab3_Campaign."""
    df = _read_sheet("Tab1_KPI", header_row=0)
    df.columns = [
        "campaign",
        "ty_conv","ty_conv_invoca","ty_conv_form",
        "ty_cost",
        "ty_leads","ty_crm_invoca","ty_crm_form",
        "ty_apt","ty_cust","ty_cpl","ty_cpa","ty_roi",
        "ly_conv","ly_cost","ly_leads","ly_apt","ly_cust","ly_cpl","ly_cpa","ly_roi",
        "lyf_conv","lyf_cost","lyf_leads","lyf_apt","lyf_cust",
        "bud_cost",
        "lm_leads","lm_apt",
        "date",
    ]
    df = df.dropna(subset=["campaign"])

    camp_keys = list(CAMPAIGNS.keys())
    camp_names = list(CAMPAIGNS.values())

    df["campaign"] = df["campaign"].astype(str).apply(_norm)
    def get_row(key):
        key_norm = _norm(key)
        rows = df[df["campaign"] == key_norm]
        if rows.empty:
            rows = df[df["campaign"].str.contains(key_norm[:15] if len(key_norm)>3 else "All", case=False, na=False)]
        if rows.empty: rows = df.head(1)
        return rows.iloc[0]

    def sv(r, f): return _sv(r.get(f, 0))

    r = get_row(campaign)
    def safe_int(v):
        try: return max(0, int(float(v))) if v==v else 0
        except: return 0
    def safe_float(v):
        try: return float(v) if v==v else 0.0
        except: return 0.0

    ty = dict(conversions=safe_int(sv(r,"ty_conv")), cost=safe_float(sv(r,"ty_cost")),
              leads=safe_int(sv(r,"ty_leads")), appointments=safe_int(sv(r,"ty_apt")),
              customers=safe_int(sv(r,"ty_cust")), cost_per_lead=safe_float(sv(r,"ty_cpl")),
              cost_per_appointment=safe_float(sv(r,"ty_cpa")), roi=safe_float(sv(r,"ty_roi")))
    ly = dict(conversions=safe_int(sv(r,"ly_conv")), cost=safe_float(sv(r,"ly_cost")),
              leads=safe_int(sv(r,"ly_leads")), appointments=safe_int(sv(r,"ly_apt")),
              customers=safe_int(sv(r,"ly_cust")), cost_per_lead=safe_float(sv(r,"ly_cpl")),
              cost_per_appointment=safe_float(sv(r,"ly_cpa")), roi=safe_float(sv(r,"ly_roi")))

    # Bar chart series (all campaigns)
    def series(ty_field, ly_field):
        return ([int(_sv(get_row(k).get(ty_field,0))) for k in camp_keys],
                [int(_sv(get_row(k).get(ly_field,0))) for k in camp_keys])

    leads_ty, leads_ly   = series("ty_leads","ly_leads")
    apt_ty,   apt_ly     = series("ty_apt",  "ly_apt")
    cust_ty,  cust_ly    = series("ty_cust", "ly_cust")
    cpl_ty,   cpl_ly     = series("ty_cpl",  "ly_cpl")
    cpa_ty,   cpa_ly     = series("ty_cpa",  "ly_cpa")
    roi_ty,   roi_ly     = series("ty_roi",  "ly_roi")
    conv_ty,  conv_ly    = series("ty_conv", "ly_conv")
    cost_ty,  cost_ly    = series("ty_cost", "ly_cost")

    return dict(
        ty=ty, ly=ly,
        ty_trend=dict(conversions=conv_ty, cost=cost_ty, leads=leads_ty,
                      appointments=apt_ty, customers=cust_ty,
                      cost_per_lead=cpl_ty, cost_per_appointment=cpa_ty, roi=roi_ty),
        ly_trend=dict(conversions=conv_ly, cost=cost_ly, leads=leads_ly,
                      appointments=apt_ly, customers=cust_ly,
                      cost_per_lead=cpl_ly, cost_per_appointment=cpa_ly, roi=roi_ly),
        ty_daily={}, ly_daily={},
    )


# ── Tab 2: Regional Offices ───────────────────────────────────────────────────

def get_regional_detail(from_year=None, from_month=None, to_year=None, to_month=None, exclude_brand=False) -> dict:
    """Reads campaign breakdown per regional office from Tab2_Regional_Detail, filtered by date range."""
    try:
        df = _read_sheet("Tab2_Regional_Detail", header_row=0)
        col_names = ["region","year","month","campaign","ul","nl","apt","quote","cust","sales","nlc","nl_sales"]
        df = df.iloc[:, :len(col_names)]
        df.columns = col_names

        df = df.dropna(subset=["region","campaign"])
        df["region"]   = df["region"].astype(str).str.replace("–","-").str.strip()
        df["campaign"] = df["campaign"].astype(str).str.replace("–","-").str.strip()
        df = _apply_campaign_renames(df)
        if exclude_brand:
            df = df[~df["campaign"].astype(str).str.contains("brand", case=False, na=False)]

        MONTH_MAP = {"Jan":1,"Feb":2,"Mar":3,"Apr":4,"May":5,"Jun":6,
                     "Jul":7,"Aug":8,"Sep":9,"Oct":10,"Nov":11,"Dec":12,
                     "January":1,"February":2,"March":3,"April":4,
                     "June":6,"July":7,"August":8,"September":9,
                     "October":10,"November":11,"December":12}

        # Filter by date range
        if from_year and to_year:
            def in_range(row):
                try:
                    yr = int(float(row["year"]))
                    mo = MONTH_MAP.get(str(row["month"]).strip(), 0)
                    return (from_year*100+from_month) <= (yr*100+mo) <= (to_year*100+to_month)
                except: return False
            df = df[df.apply(in_range, axis=1)]

        # Aggregate by region+campaign (sum numeric)
        result = {}
        agg = {}
        for _, row in df.iterrows():
            reg  = row["region"]
            camp = row["campaign"]
            key  = (reg, camp)
            if key not in agg:
                agg[key] = {f:0.0 for f in ["ul","nl","apt","quote","cust","sales","nlc","nl_sales"]}
            for f in ["ul","nl","apt","quote","cust","sales","nlc","nl_sales"]:
                agg[key][f] += _sv(row.get(f, 0))

        for (reg, camp), d in agg.items():
            if reg not in result:
                result[reg] = []
            result[reg].append(dict(
                campaign=camp,
                ul=int(d["ul"]), nl=int(d["nl"]),
                apt=int(d["apt"]), quote=int(d["quote"]),
                cust=int(d["cust"]), sales=d["sales"],
                nlc=int(d["nlc"]), nl_sales=d["nl_sales"],
            ))
        return result
    except Exception as e:
        print(f"Error reading Tab2_Regional_Detail: {e}")
        return {}

@st.cache_data(ttl=300)
def get_regional_data(from_year=None, from_month=None, to_year=None, to_month=None, exclude_brand=False) -> list:
    # With "exclude brand" the numbers come from the campaign-level sheet so Brand rows can be dropped
    df = _read_sheet("Tab2_Regional_Detail" if exclude_brand else "Tab2_Regional", header_row=0).copy()
    # Bing Tab2_Regional columns: Regional Office, Year, Month, Campaign,
    # Unique Leads, New Leads, Appointments, Quote, Customers, Sales Amount,
    # NL Customers, NL Sales (no % columns in this sheet)
    header_map = {
        "Regional Office":"name","Year":"year","Month":"month",
        "Campaign":"campaign",
        "Unique Leads":"ul","New Leads":"nl",
        "Appointments":"apt","Apt":"apt","Quote":"quote",
        "Customers":"cust","Sales Amount":"sales",
        "NL Customers":"nlc","NL Sales":"nl_sales",
        "% of Total":"leads_pct","$ Sales % of Total":"sales_pct",
        "Apt/Leads":"apt_leads","Order/Apt":"order_apt","Order/Leads":"order_leads",
        "Ordered Leads":"ordered","Refunded Leads":"refunded",
        "Gross Order Amount":"gross","Cancelled Amount":"cancelled",   # written by step 3
    }
    df = df.rename(columns={c: header_map[c] for c in df.columns if c in header_map})
    for col in ["name","year","month","ul","nl","apt","quote","cust","sales","nlc","nl_sales",
                "leads_pct","sales_pct","apt_leads","order_apt","order_leads",
                "ordered","refunded","gross","cancelled"]:
        if col not in df.columns:
            df[col] = pd.NA
    df = df.dropna(subset=["name"])
    df = df[~df["name"].astype(str).str.contains("row|update|office|regional|add new", case=False, na=False)]
    if exclude_brand and "campaign" in df.columns:
        df = df[~df["campaign"].astype(str).str.contains("brand", case=False, na=False)]

    MONTH_MAP = {"Jan":1,"Feb":2,"Mar":3,"Apr":4,"May":5,"Jun":6,
                 "Jul":7,"Aug":8,"Sep":9,"Oct":10,"Nov":11,"Dec":12,
                 "January":1,"February":2,"March":3,"April":4,
                 "June":6,"July":7,"August":8,"September":9,
                 "October":10,"November":11,"December":12}

    # Only filter by date range if Year and Month columns exist
    has_date_cols = "year" in df.columns and "month" in df.columns
    if from_year and to_year and has_date_cols:
        def in_range(row):
            try:
                yr = int(float(row["year"]))
                mo = MONTH_MAP.get(str(row["month"]).strip(), 0)
                return (from_year*100+from_month) <= (yr*100+mo) <= (to_year*100+to_month)
            except: return False
        df = df[df.apply(in_range, axis=1)]

    # Aggregate by office
    offices = {}
    for _, row in df.iterrows():
        name = str(row["name"]).strip()
        if not name or name == "nan": continue
        if name not in offices:
            offices[name] = {f:0.0 for f in ["ul","nl","apt","quote","cust","sales","nlc","nl_sales","ordered","refunded","gross","cancelled"]}
            offices[name].update({"leads_pct":"","sales_pct":"","apt_leads":"","order_apt":"","order_leads":""})
        for f in ["ul","nl","apt","quote","cust","sales","nlc","nl_sales","ordered","refunded","gross","cancelled"]:
            offices[name][f] += _sv(row.get(f,0))
        for f in ["leads_pct","sales_pct","apt_leads","order_apt","order_leads"]:
            v = str(row.get(f,"")).strip()
            if v and v != "nan": offices[name][f] = v

    # Calculate totals for % computation (used when sheet lacks % columns)
    total_ul    = sum(d["ul"]    for d in offices.values()) or 1
    total_sales = sum(d["sales"] for d in offices.values()) or 1

    result = []
    for name, d in offices.items():
        nl    = d["nl"]
        apt   = d["apt"]
        cust  = d["cust"]
        sales = d["sales"]
        # Always calculated from the selected date range, on UNIQUE leads (same basis as the
        # KPI cards and the sheet's Apt/Leads), so the numbers are right for any range and
        # stay consistent with or without the Exclude Brand checkbox.
        ul_ = d["ul"]
        lp = f"{ul_/total_ul*100:.2f}%"
        sp = f"{sales/total_sales*100:.2f}%"
        al = f"{apt/ul_*100:.2f}%"  if ul_ else "0%"
        oa = f"{cust/apt*100:.2f}%" if apt  else "0%"
        ol = f"{cust/ul_*100:.2f}%" if ul_  else "0%"
        result.append(dict(
            name=name,
            ul=int(d["ul"]), nl=int(nl), apt=int(apt),
            quote=int(d["quote"]), cust=int(cust),
            sales=sales, nlc=int(d["nlc"]), nl_sales=d["nl_sales"],
            leads_pct=lp, sales_pct=sp,
            apt_leads=al, order_apt=oa, order_leads=ol,
            ordered=int(d["ordered"]), refunded=int(d["refunded"]),
            gross=d["gross"], cancelled=d["cancelled"],
            refund_rate=(f'{d["refunded"]/d["ordered"]*100:.1f}%' if d["ordered"] else "—"),
            dollar_refund_rate=(f'{d["cancelled"]/d["gross"]*100:.1f}%' if d["gross"] else "—"),
        ))
    return result


# ── Tab 3: Campaign Performance ───────────────────────────────────────────────
@st.cache_data(ttl=300)
def _read_bing_sheet(tab_name: str, header_row: int = 0) -> pd.DataFrame:
    """Fetch worksheet from Bing dashboard Google Sheet."""
    gc = _gspread_client()
    ws = gc.open_by_key(BING_SHEET_ID).worksheet(tab_name)
    rows = ws.get_all_values()
    if not rows or len(rows) <= header_row:
        return pd.DataFrame()
    headers = [str(h).strip() if str(h).strip() else f"col_{i}"
               for i, h in enumerate(rows[header_row])]
    data = rows[header_row + 1:]
    n = len(headers)
    data = [r + [""] * (n - len(r)) for r in data]
    df = pd.DataFrame(data, columns=headers)
    df = df.replace("", pd.NA)
    return df


@st.cache_data(ttl=300)
def get_bing_regional_data(from_year=None, from_month=None, to_year=None, to_month=None) -> list:
    """Reads Tab2_Regional_Detail from Bing sheet (regional summary)."""
    df = _read_bing_sheet("Tab2_Regional_Detail", header_row=0).copy()
    df.columns = [str(c).strip() for c in df.columns]
    header_map = {
        "Regional Office":"name","Year":"year","Month":"month",
        "Unique Leads":"ul","New Leads":"nl","Appointments":"apt","Apt":"apt",
        "Quote":"quote","Customers":"cust","Sales Amount":"sales",
        "NL Customers":"nlc","NL Sales":"nl_sales",
    }
    df = df.rename(columns={c: header_map[c] for c in df.columns if c in header_map})
    for col in ["name","year","month","ul","nl","apt","quote","cust","sales","nlc","nl_sales"]:
        if col not in df.columns:
            df[col] = pd.NA
    df = df.dropna(subset=["name"])
    df["name"] = df["name"].astype(str).str.strip()
    JUNK_CONTAINS = ["row","update","office","regional","add new","appointment set"]
    JUNK_EXACT = ["0","nan",""]
    df = df[df["name"].apply(lambda x: bool(x) and x not in JUNK_EXACT and
            not any(j in x.lower() for j in JUNK_CONTAINS))]

    MONTH_MAP = {"Jan":1,"Feb":2,"Mar":3,"Apr":4,"May":5,"Jun":6,
                 "Jul":7,"Aug":8,"Sep":9,"Oct":10,"Nov":11,"Dec":12,
                 "January":1,"February":2,"March":3,"April":4,
                 "June":6,"July":7,"August":8,"September":9,
                 "October":10,"November":11,"December":12}

    if from_year and to_year:
        def in_range(row):
            try:
                yr = int(float(row["year"]))
                mo = MONTH_MAP.get(str(row["month"]).strip(), 0)
                return (from_year*100+from_month) <= (yr*100+mo) <= (to_year*100+to_month)
            except: return False
        df = df[df.apply(in_range, axis=1)]

    offices = {}
    for _, row in df.iterrows():
        name = str(row["name"]).strip()
        if not name or name == "nan": continue
        if name not in offices:
            offices[name] = {f:0.0 for f in ["ul","nl","apt","quote","cust","sales","nlc","nl_sales"]}
        for f in ["ul","nl","apt","quote","cust","sales","nlc","nl_sales"]:
            offices[name][f] += _sv(row.get(f,0))

    return [dict(name=name, ul=int(d["ul"]), nl=int(d["nl"]), apt=int(d["apt"]),
                 quote=int(d["quote"]), cust=int(d["cust"]), sales=d["sales"],
                 nlc=int(d["nlc"]), nl_sales=d["nl_sales"])
            for name, d in offices.items()]


@st.cache_data(ttl=300)
def get_bing_regional_detail(from_year=None, from_month=None, to_year=None, to_month=None) -> dict:
    """Reads Tab2_Regional from Bing sheet (campaign detail)."""
    try:
        df = _read_bing_sheet("Tab2_Regional", header_row=0)
        df.columns = [str(c).strip() for c in df.columns]
        pos_cols = ["region","year","month","campaign","ul","nl","apt","quote","cust","sales","nlc","nl_sales"]
        df = df.iloc[:, :len(pos_cols)]
        df.columns = pos_cols[:len(df.columns)]
        for col in pos_cols:
            if col not in df.columns:
                df[col] = pd.NA
        df["region"]   = df["region"].astype(str).str.replace("–","-").str.strip()
        df["campaign"] = df["campaign"].astype(str).str.replace("–","-").str.strip()
        JUNK_CONTAINS = ["row","update","office","regional","add new","appointment set"]
        JUNK_EXACT = ["0","nan",""]
        df = df[df["region"].apply(lambda x: bool(x) and x not in JUNK_EXACT and
                not any(j in x.lower() for j in JUNK_CONTAINS))]
        df = df[df["campaign"].apply(lambda x: bool(x) and x not in JUNK_EXACT)]
        df = df[df["region"] != "Regional Office"]
        df = df[df["campaign"] != "Campaign"]
        df = df.dropna(subset=["region","campaign"])

        MONTH_MAP = {"Jan":1,"Feb":2,"Mar":3,"Apr":4,"May":5,"Jun":6,
                     "Jul":7,"Aug":8,"Sep":9,"Oct":10,"Nov":11,"Dec":12,
                     "January":1,"February":2,"March":3,"April":4,
                     "June":6,"July":7,"August":8,"September":9,
                     "October":10,"November":11,"December":12}

        if from_year and to_year:
            def in_range(row):
                try:
                    yr = int(float(row["year"]))
                    mo = MONTH_MAP.get(str(row["month"]).strip(), 0)
                    return (from_year*100+from_month) <= (yr*100+mo) <= (to_year*100+to_month)
                except: return False
            df = df[df.apply(in_range, axis=1)]

        result = {}
        agg = {}
        for _, row in df.iterrows():
            reg = row["region"]; camp = row["campaign"]
            key = (reg, camp)
            if key not in agg:
                agg[key] = {f:0.0 for f in ["ul","nl","apt","quote","cust","sales"]}
            for f in ["ul","nl","apt","quote","cust","sales"]:
                agg[key][f] += _sv(row.get(f, 0))

        for (reg, camp), d in agg.items():
            if reg not in result:
                result[reg] = []
            result[reg].append(dict(campaign=camp, ul=int(d["ul"]), nl=int(d["nl"]),
                                    apt=int(d["apt"]), quote=int(d["quote"]),
                                    cust=int(d["cust"]), sales=d["sales"]))
        return result
    except Exception as e:
        import traceback
        print(f"Error reading Bing detail: {e}")
        traceback.print_exc()
        return {}


def get_campaign_data() -> list:
    df = _read_sheet("Tab3_Campaign", header_row=0).copy()
    pos_cols3 = ["campaign","year","month","clicks","cost","conv",
                 "leads","apt","cust","sales","roi",
                 "ordered","refunded","gross","cancelled"]   # refund columns (added to Tab3_Campaign)
    # Read Tab3_Campaign by HEADER NAME (the sheet gets extra columns such as web_leads / call_leads,
    # so positions can shift). Falls back to the old fixed positions if the headers are not found.
    _by_name = {"Campaign":"campaign","year":"year","month":"month","Clicks":"clicks","Cost":"cost",
                "Conversions":"conv","unique_leads":"leads","apt":"apt","customers":"cust",
                "sales_amount":"sales","ROI":"roi","ordered_leads":"ordered","refunded_leads":"refunded",
                "gross_order_amount":"gross","cancelled_amount":"cancelled"}
    if "Campaign" in df.columns and "Clicks" in df.columns:
        df = df[[c for c in df.columns if c in _by_name]].rename(columns=_by_name)
    else:
        df = df.iloc[:, :len(pos_cols3)]
        df.columns = pos_cols3[:len(df.columns)]
    for _c in ["ordered","refunded","gross","cancelled"]:   # sheet not updated yet -> treat as 0
        if _c not in df.columns:
            df[_c] = 0
    df = df.dropna(subset=["campaign"])
    df["campaign"] = df["campaign"].astype(str).apply(_norm)
    df = df[~df["campaign"].str.contains("campaign|row|update", case=False, na=False)]

    # ── Oct 2026 corrections ──────────────────────────────────────
    is_oct_2026 = (df["month"].astype(str).str.strip().isin(["Oct","October"])) & \
                  (df["year"].astype(str).str.strip() == "2026")
    # Remove IE - Palm Springs Single Form for Oct 2026
    df = df[~(is_oct_2026 & (df["campaign"] == "IE - Palm Springs Single Form"))]

    # From Oct 2026 on, PMAX 1 - LA is counted under its new name (see CAMPAIGN_RENAMES)
    def _finish(m):
        # ROI = (sales - cost) / cost, same formula the dashboard uses
        m["roi"] = ((m["sales"] - m["cost"]) / m["cost"].where(m["cost"] > 0) * 100).fillna(0)
        return m
    df = _apply_campaign_renames(
        df, sum_cols=["clicks","cost","conv","leads","apt","cust","sales","ordered","refunded","gross","cancelled"], finish=_finish)

    MONTH_MAP = {"Jan":0,"Feb":1,"Mar":2,"Apr":3,"May":4,"Jun":5,
                 "Jul":6,"Aug":7,"Sep":8,"Oct":9,"Nov":10,"Dec":11,
                 "January":0,"February":1,"March":2,"April":3,
                 "June":5,"July":6,"August":7,"September":8,
                 "October":9,"November":10,"December":11}

    campaigns = df["campaign"].unique().tolist()
    result = []
    for camp in campaigns:
        rows = df[df["campaign"] == camp]
        trend = {}
        for _, row in rows.iterrows():
            try: yr = str(int(float(row["year"])))  # string key for JS
            except: continue
            mo  = str(row["month"]).strip()
            idx = MONTH_MAP.get(mo, 0)
            if yr not in trend:
                trend[yr] = {f:[0]*12 for f in ["clicks","cost","conv","leads","apt","cust","sales","roi","ordered","refunded","gross","cancelled"]}
            for f in ["clicks","cost","conv","leads","apt","cust","sales","roi","ordered","refunded","gross","cancelled"]:
                trend[yr][f][idx] = _sv(row.get(f,0))
        result.append(dict(name=camp, trend=trend))
    return result
