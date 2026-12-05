from html import escape

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st


# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="NEXUS | AI Stock Research",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_URL = "http://127.0.0.1:8000"

PAGES = ["Overview", "ML Predictions", "Compare Stocks", "AI Research"]

CHART_COLORS = [
    "#4c8dff", "#22d3ee", "#a78bfa",
    "#fbbf24", "#2dd4a0", "#f472b6"
]

CHART_CONFIG = {
    "displaylogo": False,
    "modeBarButtonsToRemove": ["lasso2d", "select2d"]
}


# =========================================================
# 2. STREAMLIT VERSION COMPATIBILITY
# =========================================================

def _streamlit_version():
    parts = []
    for piece in str(getattr(st, "__version__", "0.0")).split(".")[:2]:
        digits = "".join(ch for ch in piece if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    while len(parts) < 2:
        parts.append(0)
    return tuple(parts)


USE_WIDTH_API = _streamlit_version() >= (1, 50)


def stretch_call(func, *args, **kwargs):
    """Call a Streamlit element so it fills its container.

    Newer Streamlit uses width="stretch"; older versions use
    use_container_width=True (deprecated in newer releases).
    """
    if USE_WIDTH_API:
        try:
            return func(*args, width="stretch", **kwargs)
        except TypeError:
            pass
    return func(*args, use_container_width=True, **kwargs)


# =========================================================
# 3. DESIGN SYSTEM
# =========================================================

def render_html(markup):
    """Render HTML safely inside st.markdown.

    Indentation and blank lines can make Markdown treat HTML as a
    code block, so both are stripped first.
    """
    cleaned = "\n".join(
        line.strip()
        for line in str(markup).strip().splitlines()
        if line.strip()
    )
    st.markdown(cleaned, unsafe_allow_html=True)


render_html("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');

:root {
    --bg: #070d1a;
    --panel: #0f1a2e;
    --panel-2: #13203a;
    --border: #22314d;
    --border-strong: #2d4266;
    --text: #eaf1ff;
    --text-soft: #b4c2d9;
    --muted: #7f90ad;
    --blue: #3b82f6;
    --blue-bright: #4c8dff;
    --cyan: #22d3ee;
    --green: #2dd4a0;
    --red: #f87171;
    --amber: #fbbf24;
}

.stApp {
    background:
        radial-gradient(ellipse at 15% -10%, rgba(59,130,246,0.16) 0%, transparent 45%),
        radial-gradient(ellipse at 90% 0%, rgba(34,211,238,0.07) 0%, transparent 40%),
        var(--bg);
    color: var(--text);
    font-family: 'DM Sans', sans-serif;
}

header[data-testid="stHeader"] { background: transparent; }
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }

.block-container {
    max-width: 1440px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

h1, h2, h3, h4 {
    color: var(--text) !important;
    font-family: 'Manrope', sans-serif !important;
    letter-spacing: -0.4px;
}

[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li {
    color: var(--text-soft);
}

[data-testid="stCaptionContainer"] { color: var(--muted); }

/* ---------- Sidebar ---------- */

[data-testid="stSidebar"] {
    background: #0a1222;
    border-right: 1px solid var(--border);
}

[data-testid="stSidebar"] > div:first-child { padding-top: 1.5rem; }

.brand-name {
    font-family: 'Manrope', sans-serif;
    font-size: 1.55rem;
    font-weight: 800;
    color: var(--text);
    letter-spacing: -0.5px;
}

.brand-name span { color: var(--cyan); }

.brand-tag {
    color: var(--muted);
    font-size: 0.68rem;
    letter-spacing: 2px;
    margin-top: 2px;
    margin-bottom: 18px;
}

.sidebar-heading {
    color: var(--muted);
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 1.6px;
    text-transform: uppercase;
    margin: 6px 0 8px 2px;
}

[data-testid="stSidebar"] [role="radiogroup"] { gap: 4px; }

[data-testid="stSidebar"] [role="radiogroup"] > label {
    width: 100%;
    padding: 9px 12px;
    border-radius: 10px;
    border: 1px solid transparent;
    cursor: pointer;
}

[data-testid="stSidebar"] [role="radiogroup"] > label:hover {
    background: rgba(76,141,255,0.08);
}

[data-testid="stSidebar"] [role="radiogroup"] > label > div:first-child {
    display: none;
}

[data-testid="stSidebar"] [role="radiogroup"] > label:has(input:checked) {
    background: linear-gradient(90deg, rgba(59,130,246,0.22), rgba(34,211,238,0.05));
    border-color: #2f5fb0;
}

[data-testid="stSidebar"] [role="radiogroup"] p {
    color: var(--text);
    font-weight: 600;
    font-size: 0.92rem;
}

.status-row {
    color: var(--text-soft);
    font-size: 0.85rem;
    line-height: 1.9;
}

.status-dot-on { color: var(--green); }
.status-dot-off { color: var(--muted); }

/* ---------- Metric cards ---------- */

[data-testid="stMetric"] {
    background: linear-gradient(150deg, #15233d, #0f1a2e);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 16px 18px;
    min-height: 104px;
    transition: border-color 0.2s ease;
}

[data-testid="stMetric"]:hover { border-color: var(--blue-bright); }

[data-testid="stMetricLabel"] {
    color: var(--muted) !important;
    font-size: 0.8rem !important;
}

[data-testid="stMetricLabel"] p { color: var(--muted) !important; }

[data-testid="stMetricValue"] {
    color: #f2f6ff !important;
    font-family: 'Manrope', sans-serif;
    font-weight: 700;
    font-size: 1.5rem;
}

[data-testid="stMetricValue"] > div {
    overflow: visible;
    text-overflow: clip;
    white-space: normal;
}

[data-testid="stMetricDelta"] { font-size: 0.8rem; }

/* ---------- Buttons ---------- */

.stButton button,
[data-testid="stFormSubmitButton"] button {
    background: linear-gradient(110deg, #3b82f6, #2563eb);
    color: #ffffff;
    border: 1px solid #4c8dff;
    border-radius: 10px;
    padding: 0.6rem 1rem;
    font-weight: 700;
}

.stButton button:hover,
[data-testid="stFormSubmitButton"] button:hover {
    background: #4c8dff;
    border-color: #7bb0ff;
    color: #ffffff;
}

/* ---------- Inputs ---------- */

.stTextInput input,
.stTextArea textarea {
    background: #0f1a2e;
    color: var(--text);
    border: 1px solid #2b3d5c;
    border-radius: 9px;
}

.stTextInput input:focus,
.stTextArea textarea:focus {
    border-color: var(--blue-bright);
    box-shadow: 0 0 0 1px var(--blue-bright);
}

[data-baseweb="select"] > div {
    background: #0f1a2e;
    border-color: #2b3d5c;
    border-radius: 9px;
}

/* ---------- Tabs, expanders, tables, forms, panels ---------- */

[data-testid="stTabs"] button { color: #9eacc2; font-weight: 600; }
[data-testid="stTabs"] button[aria-selected="true"] { color: #6aa5ff; }
[data-testid="stTabs"] [data-baseweb="tab-highlight"] { background: var(--blue-bright); }

[data-testid="stExpander"] {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 12px;
}

[data-testid="stDataFrame"] {
    border: 1px solid var(--border);
    border-radius: 12px;
}

div[data-testid="stForm"] {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 16px;
}

[data-testid="stSidebar"] div[data-testid="stForm"] {
    background: #0e182b;
    padding: 14px;
}

[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 14px;
}

hr {
    border-color: var(--border);
    margin-top: 1.4rem;
    margin-bottom: 1.4rem;
}

/* ---------- Custom components ---------- */

.hero {
    background: linear-gradient(115deg, #13294a, #0f1a2e 65%, #0e2338);
    border: 1px solid #27456e;
    border-radius: 18px;
    padding: 22px 28px;
    margin-bottom: 22px;
}

.hero-label {
    color: #7eaaff;
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
}

.hero-title {
    color: #f3f7ff;
    font-family: 'Manrope', sans-serif;
    font-size: 1.85rem;
    font-weight: 800;
    margin-top: 6px;
    margin-bottom: 4px;
}

.hero-description {
    color: #a9bad2;
    font-size: 0.93rem;
}

.section-label {
    color: #6aa5ff;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 1.7px;
    text-transform: uppercase;
    margin-bottom: 4px;
}

.page-header { margin-bottom: 14px; }

.page-title {
    color: var(--text);
    font-family: 'Manrope', sans-serif;
    font-size: 1.6rem;
    font-weight: 800;
    letter-spacing: -0.4px;
}

.page-desc {
    color: var(--muted);
    font-size: 0.9rem;
    margin-top: 2px;
}

.sub-heading {
    color: var(--text);
    font-family: 'Manrope', sans-serif;
    font-size: 1.1rem;
    font-weight: 700;
    margin: 6px 0 10px 0;
}

.chart-title {
    color: var(--text-soft);
    font-size: 0.88rem;
    font-weight: 600;
    margin: 4px 0 2px 2px;
}

.ticker-card {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 14px;
    background: linear-gradient(120deg, #14233f, #0f1a2e);
    border: 1px solid var(--border-strong);
    border-radius: 16px;
    padding: 20px 24px;
    margin-bottom: 20px;
}

.ticker-symbol {
    color: #f3f7ff;
    font-family: 'Manrope', sans-serif;
    font-size: 1.8rem;
    font-weight: 800;
    letter-spacing: -0.5px;
}

.ticker-name {
    color: var(--text-soft);
    font-size: 0.92rem;
    margin-top: 2px;
}

.chip {
    display: inline-block;
    background: rgba(76,141,255,0.12);
    border: 1px solid #2f5fb0;
    color: #a9c8ff;
    border-radius: 999px;
    padding: 4px 12px;
    font-size: 0.78rem;
    font-weight: 600;
    margin-left: 6px;
}

.signal-card {
    border-radius: 14px;
    padding: 20px 22px;
    min-height: 104px;
    border: 1px solid var(--border);
}

.signal-up {
    background: linear-gradient(140deg, rgba(45,212,160,0.16), #0f1a2e);
    border-color: rgba(45,212,160,0.45);
}

.signal-down {
    background: linear-gradient(140deg, rgba(251,191,36,0.14), #0f1a2e);
    border-color: rgba(251,191,36,0.45);
}

.signal-label {
    color: var(--muted);
    font-size: 0.78rem;
    letter-spacing: 1px;
    text-transform: uppercase;
}

.signal-value {
    color: #f3f7ff;
    font-family: 'Manrope', sans-serif;
    font-size: 1.35rem;
    font-weight: 800;
    margin-top: 6px;
}

.info-box {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 14px 16px;
    min-height: 104px;
}

.info-box .info-label {
    color: var(--muted);
    font-size: 0.8rem;
    margin-bottom: 4px;
}

.info-box .info-value {
    color: var(--text-soft);
    font-size: 0.9rem;
}

.empty-state {
    background: var(--panel);
    border: 1px dashed var(--border-strong);
    border-radius: 16px;
    padding: 28px;
    margin-top: 10px;
}

.empty-state h3 { margin-top: 4px; }

@media (max-width: 768px) {
    .block-container { padding: 1rem 0.8rem 2rem 0.8rem; }
    .hero { padding: 18px; }
    .hero-title { font-size: 1.4rem; }
    .ticker-symbol { font-size: 1.4rem; }
    .chip { margin: 4px 6px 0 0; }
}
</style>
""")


# =========================================================
# 4. HELPER FUNCTIONS
# =========================================================

def format_value(value, prefix="", suffix="", decimals=2):
    if value is None or pd.isna(value):
        return "N/A"

    try:
        return f"{prefix}{float(value):,.{decimals}f}{suffix}"
    except (TypeError, ValueError):
        return "N/A"


def format_market_cap(value, currency="INR"):
    if value is None or pd.isna(value):
        return "N/A"

    try:
        value = float(value)

        if currency.upper() == "INR":
            if value >= 1_000_000_000_000:
                return f"₹{value / 1_000_000_000_000:.2f} lakh crore"

            return f"₹{value / 10_000_000:.2f} crore"

        return f"{currency} {value:,.0f}"

    except (TypeError, ValueError):
        return "N/A"


def rsi_zone(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "N/A"

    if pd.isna(number):
        return "N/A"
    if number >= 70:
        return "Overbought"
    if number <= 30:
        return "Oversold"
    return "Neutral"


def api_error_message(error):
    """Extract the FastAPI 'detail' message when available."""
    response = getattr(error, "response", None)

    # Note: a requests.Response is falsy for 4xx/5xx, so compare to None.
    if response is not None:
        try:
            return response.json().get("detail", str(error))
        except Exception:
            pass

    return str(error)


def fetch_stock(ticker, period):
    response = requests.get(
        f"{API_URL}/stock/{ticker}",
        params={"period": period},
        timeout=45
    )
    response.raise_for_status()
    return response.json()


def fetch_fundamentals(ticker):
    response = requests.get(
        f"{API_URL}/fundamentals/{ticker}",
        timeout=45
    )
    response.raise_for_status()
    return response.json()


def build_history_frame(history):
    """Convert the API history list into a clean, sorted DataFrame."""
    frame = pd.DataFrame(history)

    if frame.empty or "date" not in frame.columns \
            or "close" not in frame.columns:
        return pd.DataFrame()

    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    frame = frame.dropna(subset=["date"])

    for column in [
        "close", "volume", "SMA_20",
        "SMA_50", "RSI_14", "daily_return"
    ]:
        if column in frame.columns:
            frame[column] = pd.to_numeric(
                frame[column], errors="coerce"
            )

    return frame.sort_values("date")


def style_chart(fig, height=430):
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM Sans", color="#aabbd3"),
        margin=dict(l=10, r=10, t=50, b=10),
        hovermode="x unified",
        hoverlabel=dict(
            bgcolor="#111c2e",
            bordercolor="#2d4266",
            font=dict(color="#eaf1ff")
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0
        ),
        xaxis=dict(
            showgrid=False,
            zeroline=False
        ),
        yaxis=dict(
            gridcolor="rgba(130,150,180,0.12)",
            zeroline=False
        )
    )
    return fig


def show_chart(fig, height=430):
    stretch_call(
        st.plotly_chart,
        style_chart(fig, height),
        config=CHART_CONFIG,
        theme=None
    )


def page_header(label, title, description=""):
    render_html(f"""
    <div class="page-header">
        <div class="section-label">{escape(label)}</div>
        <div class="page-title">{escape(title)}</div>
        <div class="page-desc">{escape(description)}</div>
    </div>
    """)


def sub_heading(text):
    render_html(f'<div class="sub-heading">{escape(text)}</div>')


def chart_title(text):
    render_html(f'<div class="chart-title">{escape(text)}</div>')


# =========================================================
# 5. SESSION STATE
# =========================================================

for key, default in {
    "stock_result": None,
    "fundamentals_result": None,
    "fundamentals_error": None,
    "prediction_result": None,
    "prediction_ticker": None,
    "comparison_data": None,
    "comparison_summary": None,
    "comparison_errors": [],
    "ai_research_answer": None,
    "ai_research_ticker": None
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


# =========================================================
# 6. SIDEBAR
# =========================================================

with st.sidebar:

    render_html("""
    <div class="brand-name">◈ NEXUS<span>.</span></div>
    <div class="brand-tag">AI STOCK INTELLIGENCE</div>
    """)

    render_html('<div class="sidebar-heading">Navigation</div>')

    page = st.radio(
        "Navigation",
        PAGES,
        key="nav_page",
        label_visibility="collapsed"
    )

    st.divider()

    render_html('<div class="sidebar-heading">Market Explorer</div>')
    st.caption("Analyse an NSE-listed company.")
# Stock search - outside form for live suggestions
search_query = st.text_input(
    "Search stocks",
    value="",
    placeholder="Search Reliance, Apple, TCS, AAPL..."
).strip()

ticker_options = []

if search_query:
    try:
        response = requests.get(
            f"{API_URL}/search/{search_query}",
            timeout=10
        )
        if response.status_code == 200:
            ticker_options = response.json().get("results", [])
    except requests.RequestException:
        ticker_options = []

if ticker_options:
    selected_stock = st.selectbox(
        "Select a stock",
        ticker_options,
        format_func=lambda stock: (
            f"{stock['name']} ({stock['ticker']}) - {stock['exchange']}"
        ),
        key="stock_autocomplete"
    )
    ticker = selected_stock["ticker"].upper()
else:
    ticker = search_query.upper() if search_query else "RELIANCE.NS"

# Analysis controls
with st.form("stock_search"):
    period = st.selectbox(
        "Historical period",
        ["6mo", "1y", "2y", "5y"],
        index=1
    )

    search_button = stretch_call(
        st.form_submit_button,
        "Analyse Stock",
        type="primary"
    )

st.divider()

render_html('<div class="sidebar-heading">System Status</div>')

status_slot = st.empty()
st.caption(f"FastAPI backend: {API_URL.replace('http://', '')}")


# =========================================================
# 7. HEADER
# =========================================================

render_html("""
<div class="hero">
    <div class="hero-label">AI-powered market intelligence</div>
    <div class="hero-title">Stock Research Terminal</div>
    <div class="hero-description">
        Explore market trends, analyse company fundamentals,
        compare equities and investigate stocks with AI.
    </div>
</div>
""")


# =========================================================
# 8. FETCH STOCK AND FUNDAMENTALS
# =========================================================

if search_button:

    st.session_state["stock_result"] = None
    st.session_state["fundamentals_result"] = None
    st.session_state["fundamentals_error"] = None
    st.session_state["prediction_result"] = None
    st.session_state["prediction_ticker"] = None
    st.session_state["ai_research_answer"] = None
    st.session_state["ai_research_ticker"] = None

    if not ticker:
        st.error("Please enter a stock ticker.")

    elif "/" in ticker:
        st.error("Invalid stock ticker.")

    else:
        with st.spinner("Retrieving market data..."):

            try:
                stock_result = fetch_stock(ticker, period)
                st.session_state["stock_result"] = stock_result

                try:
                    fund_result = fetch_fundamentals(ticker)
                    st.session_state["fundamentals_result"] = fund_result

                except requests.exceptions.RequestException as error:
                    st.session_state["fundamentals_error"] = str(error)

            except requests.exceptions.HTTPError as error:
                st.error(f"Stock API error: {api_error_message(error)}")

            except requests.exceptions.Timeout:
                st.error("The API request timed out.")

            except requests.exceptions.ConnectionError:
                st.error(
                    "Cannot connect to FastAPI. "
                    "Make sure your backend is running."
                )

            except requests.exceptions.RequestException as error:
                st.error(f"Request failed: {error}")

            except (ValueError, KeyError) as error:
                st.error(f"Invalid API response: {error}")


# =========================================================
# 9. PREPARE CURRENT STOCK DATA
# =========================================================

result = st.session_state.get("stock_result")

df = pd.DataFrame()
latest = {}

if result:
    latest = result.get("latest", {}) or {}
    df = build_history_frame(result.get("history", []))

with status_slot.container():
    if result:
        render_html(f"""
        <div class="status-row">
            <span class="status-dot-on">●</span> Dashboard active<br>
            <span class="status-dot-on">●</span> Loaded: {escape(str(result.get("ticker", "")))}
        </div>
        """)
    else:
        render_html("""
        <div class="status-row">
            <span class="status-dot-on">●</span> Dashboard active<br>
            <span class="status-dot-off">●</span> No stock loaded
        </div>
        """)


# =========================================================
# 10. PAGE: OVERVIEW
# =========================================================

def render_overview(result, df, latest):

    if not result:

        page_header(
            "Stock overview",
            "Welcome to NEXUS",
            "Select a stock from the sidebar and click "
            "'Analyse Stock' to load the dashboard."
        )

        st.info(
            "Select a stock from the sidebar and click "
            "'Analyse Stock' to load the dashboard."
        )

        render_html("""
        <div class="empty-state">
            <div class="section-label">Research workspace</div>
            <h3>Everything you need to research a stock.</h3>
            <p class="hero-description">
                Track price movements, review technical indicators,
                understand company fundamentals and explore historical data.
            </p>
        </div>
        """)
        return

    if df.empty:
        st.warning("No historical stock data available.")
        return

    fundamentals = st.session_state.get("fundamentals_result")
    fundamentals_ok = bool(
        fundamentals
        and fundamentals.get("ticker") == result.get("ticker")
    )

    # ---------- Ticker header ----------

    symbol = escape(str(result.get("ticker", "")))
    company = ""
    meta = ""

    if fundamentals_ok:
        company = escape(
            str(fundamentals.get("company_name") or result.get("ticker"))
        )
        sector = escape(str(fundamentals.get("sector") or "Unavailable"))
        industry = escape(str(fundamentals.get("industry") or "Unavailable"))
        meta = f"{company} &nbsp;·&nbsp; {sector} &nbsp;·&nbsp; {industry}"

    volume_text = escape(format_value(latest.get("volume"), decimals=0))
    period_text = escape(str(result.get("period")))

    render_html(f"""
    <div class="ticker-card">
        <div>
            <div class="section-label">Company overview</div>
            <div class="ticker-symbol">{symbol}</div>
            <div class="ticker-name">{meta}</div>
        </div>
        <div>
            <span class="chip">Period: {period_text}</span>
            <span class="chip">Volume: {volume_text} shares</span>
        </div>
    </div>
    """)

    # ---------- Market snapshot ----------

    sub_heading("Market Snapshot")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Closing Price",
        format_value(latest.get("closing_price"), prefix="₹")
    )
    c2.metric(
        "SMA 20",
        format_value(latest.get("SMA_20"), prefix="₹")
    )
    c3.metric(
        "SMA 50",
        format_value(latest.get("SMA_50"), prefix="₹")
    )
    c4.metric(
        "RSI (14)",
        format_value(latest.get("RSI_14"))
    )

    # Statistics calculated from the loaded closing prices.
    close = df["close"].dropna()

    period_return = None
    if len(close) >= 2 and close.iloc[0] > 0:
        period_return = (close.iloc[-1] / close.iloc[0] - 1) * 100

    period_high = close.max() if not close.empty else None
    period_low = close.min() if not close.empty else None

    s1, s2, s3, s4 = st.columns(4)

    s1.metric(
        "Period Return",
        "N/A" if period_return is None else f"{period_return:+.2f}%",
        help="Change from the first to the last closing price "
             "in the loaded history."
    )
    s2.metric(
        "Period High",
        format_value(period_high, prefix="₹"),
        help="Highest closing price in the loaded history."
    )
    s3.metric(
        "Period Low",
        format_value(period_low, prefix="₹"),
        help="Lowest closing price in the loaded history."
    )
    s4.metric(
        "RSI Zone",
        rsi_zone(latest.get("RSI_14")),
        help="Overbought at 70 or above, oversold at 30 or below."
    )

    st.divider()

    # ---------- Fundamentals ----------

    sub_heading("Company Fundamentals")

    if fundamentals_ok:

        market_cap_display = format_market_cap(
            fundamentals.get("market_cap"),
            fundamentals.get("currency") or "INR"
        )

        f1, f2, f3, f4 = st.columns(4)

        f1.metric("Market Capitalisation", market_cap_display)
        f2.metric(
            "P/E Ratio",
            format_value(fundamentals.get("trailing_pe"))
        )
        f3.metric(
            "Forward P/E",
            format_value(fundamentals.get("forward_pe"))
        )
        f4.metric(
            "Price to Book",
            format_value(fundamentals.get("price_to_book"))
        )

        f5, f6, f7, f8 = st.columns(4)

        f5.metric(
            "Revenue Growth",
            format_value(fundamentals.get("revenue_growth"), suffix="%")
        )
        f6.metric(
            "Profit Margin",
            format_value(fundamentals.get("profit_margin"), suffix="%")
        )
        f7.metric(
            "Return on Equity",
            format_value(fundamentals.get("return_on_equity"), suffix="%")
        )
        f8.metric(
            "Dividend Yield",
            format_value(fundamentals.get("dividend_yield"), suffix="%")
        )

        f9, _, _, _ = st.columns(4)

        f9.metric(
            "Debt to Equity",
            format_value(fundamentals.get("debt_to_equity"))
        )

    else:

        st.warning("Fundamental information is currently unavailable.")

        fundamental_error = st.session_state.get("fundamentals_error")

        if fundamental_error:
            with st.expander("View API error"):
                st.write(fundamental_error)

    st.divider()

    # ---------- Charts ----------

    sub_heading("Technical Analysis")

    chart_price, chart_volume, chart_rsi = st.tabs([
        "Price Movement",
        "Trading Volume",
        "Relative Strength Index"
    ])

    with chart_price:

        chart_title("Historical Stock Price")

        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=df["date"],
            y=df["close"],
            name="Closing Price",
            line=dict(color="#4c8dff", width=2.4)
        ))

        if "SMA_20" in df.columns:
            fig.add_trace(go.Scatter(
                x=df["date"],
                y=df["SMA_20"],
                name="SMA 20",
                line=dict(color="#22d3ee", width=1.4)
            ))

        if "SMA_50" in df.columns:
            fig.add_trace(go.Scatter(
                x=df["date"],
                y=df["SMA_50"],
                name="SMA 50",
                line=dict(color="#a78bfa", width=1.4)
            ))

        fig.update_layout(
            xaxis_title="Date",
            yaxis_title="Price (INR)"
        )

        fig.update_xaxes(
            rangeselector=dict(
                buttons=[
                    dict(count=1, label="1M",
                         step="month", stepmode="backward"),
                    dict(count=3, label="3M",
                         step="month", stepmode="backward"),
                    dict(count=6, label="6M",
                         step="month", stepmode="backward"),
                    dict(step="all", label="All")
                ],
                x=1,
                xanchor="right",
                y=1.0,
                yanchor="bottom",
                bgcolor="#111c2e",
                activecolor="#2f6fe0",
                bordercolor="#25334b",
                borderwidth=1,
                font=dict(color="#c9d6ea")
            )
        )

        show_chart(fig, 470)

    with chart_volume:

        chart_title("Trading Volume History")

        if "volume" in df.columns:

            fig_volume = go.Figure()

            fig_volume.add_trace(go.Bar(
                x=df["date"],
                y=df["volume"],
                name="Trading Volume",
                marker_color="#38bdf8",
                opacity=0.85
            ))

            fig_volume.update_layout(
                xaxis_title="Date",
                yaxis_title="Number of Shares"
            )

            show_chart(fig_volume, 430)

        else:
            st.info("Volume data is not available for this stock.")

    with chart_rsi:

        chart_title("Relative Strength Index")

        if "RSI_14" in df.columns:

            fig_rsi = go.Figure()

            fig_rsi.add_hrect(
                y0=70, y1=100,
                fillcolor="rgba(248,113,113,0.08)",
                line_width=0
            )

            fig_rsi.add_hrect(
                y0=0, y1=30,
                fillcolor="rgba(45,212,160,0.08)",
                line_width=0
            )

            fig_rsi.add_trace(go.Scatter(
                x=df["date"],
                y=df["RSI_14"],
                name="RSI 14",
                line=dict(color="#22d3ee", width=2)
            ))

            fig_rsi.add_hline(
                y=70,
                line_dash="dash",
                line_color="#f87171",
                annotation_text="Overbought reference"
            )

            fig_rsi.add_hline(
                y=30,
                line_dash="dash",
                line_color="#2dd4a0",
                annotation_text="Oversold reference"
            )

            fig_rsi.update_layout(
                xaxis_title="Date",
                yaxis_title="RSI",
                yaxis_range=[0, 100]
            )

            show_chart(fig_rsi, 430)

        else:
            st.info("RSI data is not available for this stock.")

    with st.expander("View Raw Historical Data"):
        stretch_call(st.dataframe, df, hide_index=True)


# =========================================================
# 11. PAGE: MACHINE LEARNING PREDICTIONS
# =========================================================

def render_ml(result):

    page_header(
        "Machine learning",
        "Stock Direction Prediction",
        "Random Forest model estimating the direction "
        "of the next trading session."
    )

    if not result:
        st.info("Analyse a stock first to activate ML predictions.")
        return

    current_ticker = result["ticker"]

    sub_heading(f"Selected stock: {current_ticker}")

    predict_button = stretch_call(
        st.button,
        "Generate ML Prediction",
        type="primary"
    )

    if predict_button:

        st.session_state["prediction_result"] = None
        st.session_state["prediction_ticker"] = None

        with st.spinner("Training model and generating prediction..."):

            try:
                response = requests.get(
                    f"{API_URL}/prediction/{current_ticker}",
                    timeout=180
                )
                response.raise_for_status()

                st.session_state["prediction_result"] = response.json()
                st.session_state["prediction_ticker"] = current_ticker

            except requests.exceptions.Timeout:
                st.error("Prediction request timed out. Please try again.")

            except requests.exceptions.HTTPError as error:
                st.error(f"Prediction API error: {api_error_message(error)}")

            except requests.exceptions.RequestException as error:
                st.error(f"Connection error: {error}")

            except ValueError as error:
                st.error(f"Invalid prediction response: {error}")

    prediction = st.session_state.get("prediction_result")

    if not (
        prediction
        and st.session_state.get("prediction_ticker") == current_ticker
    ):
        return

    try:
        direction = prediction["predicted_direction"]
        probability = prediction["model_estimated_probability_pct"]
        observation_date = prediction["observation_date"]
        validation = prediction["validation"]
        rf_accuracy = validation["random_forest_balanced_accuracy_pct"]
        baseline_accuracy = validation["baseline_balanced_accuracy_pct"]
        method = validation["method"]
        training_observations = prediction["training_observations"]
        disclaimer = prediction["disclaimer"]

    except (KeyError, TypeError) as error:
        st.error(f"Unexpected prediction response. Missing field: {error}")
        return

    st.divider()

    sub_heading("Prediction Results")

    col1, col2 = st.columns(2)

    with col1:
        if direction == "UP":
            render_html("""
            <div class="signal-card signal-up">
                <div class="signal-label">Model signal</div>
                <div class="signal-value">Predicted Direction: UP ↑</div>
            </div>
            """)
        else:
            render_html("""
            <div class="signal-card signal-down">
                <div class="signal-label">Model signal</div>
                <div class="signal-value">Predicted Direction: DOWN / UNCHANGED ↓</div>
            </div>
            """)

    with col2:
        st.metric(
            "Model-estimated probability",
            format_value(probability, suffix="%")
        )

    st.caption(f"Observation date: {observation_date}")

    st.divider()

    sub_heading("Model Validation Performance")

    try:
        edge = float(rf_accuracy) - float(baseline_accuracy)
        edge_text = f"{edge:+.2f} pp"
    except (TypeError, ValueError):
        edge_text = "N/A"

    v1, v2, v3 = st.columns(3)

    v1.metric(
        "Random Forest Balanced Accuracy",
        format_value(rf_accuracy, suffix="%")
    )
    v2.metric(
        "Baseline Balanced Accuracy",
        format_value(baseline_accuracy, suffix="%")
    )
    v3.metric(
        "Difference vs Baseline",
        edge_text,
        help="Random Forest minus baseline, in percentage points."
    )

    sub_heading("Training Information")

    t1, t2 = st.columns(2)

    t1.metric("Training Observations", training_observations)

    with t2:
        render_html(f"""
        <div class="info-box">
            <div class="info-label">Validation method</div>
            <div class="info-value">{escape(str(method))}</div>
        </div>
        """)

    st.info(disclaimer)


# =========================================================
# 12. PAGE: STOCK COMPARISON
# =========================================================

def render_compare():

    page_header(
        "Market comparison",
        "Compare Multiple Stocks",
        "Compare historical percentage performance "
        "across selected NSE-listed companies."
    )

    with st.form("comparison_form"):

        selected_tickers = st.multiselect(
            "Select stocks to compare",
            options=[
                "RELIANCE.NS",
                "TCS.NS",
                "INFY.NS",
                "HDFCBANK.NS",
                "ICICIBANK.NS"
            ],
            default=[
                "RELIANCE.NS",
                "TCS.NS",
                "INFY.NS"
            ]
        )

        comparison_period = st.selectbox(
            "Comparison period",
            ["6mo", "1y", "2y", "5y"],
            index=1
        )

        compare_button = stretch_call(
            st.form_submit_button,
            "Compare Stocks",
            type="primary"
        )

    if compare_button:

        st.session_state["comparison_data"] = None
        st.session_state["comparison_summary"] = None
        st.session_state["comparison_errors"] = []

        if len(selected_tickers) < 2:

            st.warning("Please select at least two stocks.")

        else:

            comparison_data = {}
            summary_rows = []
            comparison_errors = []

            with st.spinner("Comparing selected companies..."):

                for symbol in selected_tickers:

                    try:
                        comparison_result = fetch_stock(
                            symbol,
                            comparison_period
                        )

                        stock_df = pd.DataFrame(
                            comparison_result.get("history", [])
                        )

                        if stock_df.empty:
                            raise ValueError("No historical data returned.")

                        stock_df["date"] = pd.to_datetime(
                            stock_df["date"],
                            errors="coerce"
                        )

                        stock_df["close"] = pd.to_numeric(
                            stock_df["close"],
                            errors="coerce"
                        )

                        stock_df = (
                            stock_df
                            .dropna(subset=["date", "close"])
                            .sort_values("date")
                        )

                        stock_df = stock_df[stock_df["close"] > 0]

                        if len(stock_df) < 2:
                            raise ValueError("Insufficient historical data.")

                        first_price = stock_df["close"].iloc[0]
                        latest_price = stock_df["close"].iloc[-1]

                        stock_df["Performance"] = (
                            (stock_df["close"] / first_price) - 1
                        ) * 100

                        comparison_data[symbol] = stock_df

                        summary_rows.append({
                            "Stock": symbol,
                            "Starting Price": round(first_price, 2),
                            "Latest Price": round(latest_price, 2),
                            "Period Return (%)": round(
                                stock_df["Performance"].iloc[-1], 2
                            )
                        })

                    except Exception as error:
                        comparison_errors.append(f"{symbol}: {error}")

            st.session_state["comparison_data"] = comparison_data
            st.session_state["comparison_summary"] = summary_rows
            st.session_state["comparison_errors"] = comparison_errors

    comparison_data = st.session_state.get("comparison_data")

    if comparison_data:

        for error in st.session_state.get("comparison_errors", []):
            st.warning(error)

        st.divider()

        summary_rows = st.session_state.get("comparison_summary") or []

        if summary_rows:
            best = max(summary_rows, key=lambda r: r["Period Return (%)"])
            worst = min(summary_rows, key=lambda r: r["Period Return (%)"])

            m1, m2, m3 = st.columns(3)

            m1.metric("Stocks Compared", len(summary_rows))
            m2.metric(
                "Best Performer",
                best["Stock"],
                delta=f"{best['Period Return (%)']:+.2f}%"
            )
            m3.metric(
                "Weakest Performer",
                worst["Stock"],
                delta=f"{worst['Period Return (%)']:+.2f}%"
            )

        sub_heading("Relative Performance")
        chart_title("Percentage Performance Since Start of Period")

        fig_compare = go.Figure()

        for index, (symbol, stock_df) in enumerate(comparison_data.items()):

            fig_compare.add_trace(go.Scatter(
                x=stock_df["date"],
                y=stock_df["Performance"],
                mode="lines",
                name=symbol,
                line=dict(
                    width=2.2,
                    color=CHART_COLORS[index % len(CHART_COLORS)]
                )
            ))

        fig_compare.add_hline(
            y=0,
            line_dash="dash",
            line_color="#8292aa"
        )

        fig_compare.update_layout(
            xaxis_title="Date",
            yaxis_title="Return (%)"
        )

        show_chart(fig_compare, 470)

        sub_heading("Performance Summary")

        summary_df = pd.DataFrame(summary_rows)

        stretch_call(
            st.dataframe,
            summary_df,
            hide_index=True,
            column_config={
                "Starting Price": st.column_config.NumberColumn(
                    "Starting Price", format="%.2f"
                ),
                "Latest Price": st.column_config.NumberColumn(
                    "Latest Price", format="%.2f"
                ),
                "Period Return (%)": st.column_config.NumberColumn(
                    "Period Return (%)", format="%.2f%%"
                )
            }
        )

        st.caption(
            "Returns are calculated using each stock's first "
            "available observation in the selected period. "
            "They do not include dividends or transaction costs."
        )

    elif st.session_state.get("comparison_errors"):

        for error in st.session_state["comparison_errors"]:
            st.warning(error)


# =========================================================
# 13. PAGE: AI RESEARCH ASSISTANT
# =========================================================

def render_ai(result):

    page_header(
        "AI-powered research",
        "AI Financial Research Assistant",
        "Ask questions about a company using its available "
        "technical and fundamental data."
    )

    if not result:
        st.info("Analyse a stock first to activate the AI Research Assistant.")
        return

    sub_heading(f"Researching: {result['ticker']}")

    with st.form("ai_research_form"):

        question = st.text_area(
            "Your research question",
            placeholder=(
                "Example: Explain this company's financial "
                "performance and technical indicators."
            ),
            height=120
        )

        ask_button = stretch_call(
            st.form_submit_button,
            "Generate AI Research",
            type="primary"
        )

    if ask_button:

        if not question.strip():

            st.warning("Please enter a question.")

        else:

            technical_data = result.get("latest", {})

            fundamentals = st.session_state.get("fundamentals_result")

            if (
                not fundamentals
                or fundamentals.get("ticker") != result.get("ticker")
            ):
                fundamentals = None

            payload = {
                "ticker": result["ticker"],
                "question": question,
                "technical_data": technical_data,
                "fundamental_data": fundamentals
            }

            with st.spinner("AI is analysing the company's financial data..."):

                try:
                    response = requests.post(
                        f"{API_URL}/research",
                        json=payload,
                        timeout=120
                    )
                    response.raise_for_status()

                    st.session_state["ai_research_answer"] = response.json()
                    st.session_state["ai_research_ticker"] = result["ticker"]

                except requests.exceptions.HTTPError as error:
                    st.error(
                        f"AI Research request failed: "
                        f"{api_error_message(error)}"
                    )

                except requests.exceptions.RequestException as error:
                    st.error(f"AI Research request failed: {error}")

                except ValueError as error:
                    st.error(f"Invalid AI Research response: {error}")

    research_result = st.session_state.get("ai_research_answer")

    if (
        research_result
        and st.session_state.get("ai_research_ticker") == result.get("ticker")
    ):

        st.divider()

        sub_heading("Research Report")

        with st.container(border=True):
            st.markdown(research_result.get("answer", ""))

        st.caption(research_result.get("disclaimer", ""))


# =========================================================
# 14. PAGE ROUTING
# =========================================================

if page == "Overview":
    render_overview(result, df, latest)

elif page == "ML Predictions":
    render_ml(result)

elif page == "Compare Stocks":
    render_compare()

else:
    render_ai(result)


# =========================================================
# 15. FOOTER
# =========================================================

st.divider()

render_html("""
<div style="text-align:center; padding: 12px 0 5px 0;">
    <div style="color:#8da0bc; font-size:0.82rem;">
        ◈ NEXUS — AI Stock Research Platform
    </div>
    <div style="color:#61728c; font-size:0.72rem; margin-top:5px;">
        Educational and research purposes only.
        Market data may be delayed or incomplete.
        Not investment advice.
    </div>
</div>
""")