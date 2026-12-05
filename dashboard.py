
import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go


# =========================================
# 1. PAGE CONFIGURATION
# =========================================

st.set_page_config(
    page_title="AI Stock Research Platform",
    page_icon="📈",
    layout="wide"
)

API_URL = "http://127.0.0.1:8000"


# =========================================
# 2. HELPER FUNCTIONS
# =========================================

def format_value(value, prefix="", suffix="", decimals=2):
    """Safely format numerical values."""

    if value is None or pd.isna(value):
        return "N/A"

    try:
        return f"{float(value):,.{decimals}f}{suffix}" if prefix == "" else (
            f"{prefix}{float(value):,.{decimals}f}{suffix}"
        )

    except (TypeError, ValueError):
        return "N/A"


def format_market_cap(value, currency="INR"):
    """
    Convert market capitalisation into
    Indian crore and lakh crore format.
    """

    if value is None or pd.isna(value):
        return "N/A"

    try:
        value = float(value)

        if currency.upper() == "INR":

            # 1 lakh crore = 1 trillion rupees
            if value >= 1_000_000_000_000:

                return (
                    f"₹{value / 1_000_000_000_000:.2f} "
                    "lakh crore"
                )

            else:

                return (
                    f"₹{value / 10_000_000:.2f} crore"
                )

        return f"{currency} {value:,.0f}"

    except (TypeError, ValueError):
        return "N/A"


def fetch_stock(ticker, period):
    """Fetch stock analysis from FastAPI."""

    response = requests.get(
        f"{API_URL}/stock/{ticker}",
        params={"period": period},
        timeout=45
    )

    response.raise_for_status()

    return response.json()


def fetch_fundamentals(ticker):
    """Fetch company fundamentals from FastAPI."""

    response = requests.get(
        f"{API_URL}/fundamentals/{ticker}",
        timeout=45
    )

    response.raise_for_status()

    return response.json()


# =========================================
# 3. CUSTOM STYLING
# =========================================

st.markdown("""
<style>

.stApp {
    background-color: #0e1117;
}

h1, h2, h3 {
    color: #ffffff;
}

[data-testid="stMetric"] {
    background-color: #1c2330;
    padding: 18px;
    border-radius: 10px;
}

</style>
""", unsafe_allow_html=True)


# =========================================
# 4. HEADER
# =========================================

st.title("📈 AI Stock Market Research Platform")

st.caption(
    "Stock Analysis | Technical Indicators | "
    "Fundamental Analysis | Market Research"
)

st.divider()


# =========================================
# 5. STOCK SEARCH
# =========================================

st.subheader("Stock Analysis")

with st.form("stock_search"):

    col1, col2 = st.columns([2, 1])

    with col1:

        ticker = st.text_input(
            "Enter NSE Stock Ticker",
            value="RELIANCE.NS"
        ).strip().upper()

    with col2:

        period = st.selectbox(
            "Historical Period",
            ["6mo", "1y", "2y", "5y"],
            index=1
        )

    search_button = st.form_submit_button(
        "Analyse Stock",
        use_container_width=True
    )


# =========================================
# 6. FETCH STOCK AND FUNDAMENTAL DATA
# =========================================

if search_button:

    st.session_state.pop("stock_result", None)

    st.session_state.pop("fundamentals_result", None)

    st.session_state.pop("fundamentals_error", None)

    if not ticker:

        st.error("Please enter a stock ticker.")

    elif "/" in ticker:

        st.error("Invalid stock ticker.")

    else:

        with st.spinner("Fetching stock information..."):

            try:

                # Fetch technical stock data
                stock_result = fetch_stock(ticker, period)

                st.session_state["stock_result"] = stock_result

                # Fetch company fundamentals
                try:

                    fund_result = fetch_fundamentals(ticker)

                    st.session_state["fundamentals_result"] = (
                        fund_result
                    )

                except requests.exceptions.RequestException as error:

                    st.session_state["fundamentals_result"] = None

                    st.session_state["fundamentals_error"] = str(error)

            except requests.exceptions.HTTPError as error:

                error_response = error.response

                try:

                    message = error_response.json().get(
                        "detail",
                        str(error)
                    )

                except Exception:

                    message = str(error)

                st.error(f"Stock API error: {message}")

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


# =========================================
# 7. DISPLAY STOCK ANALYSIS
# =========================================

result = st.session_state.get("stock_result")

if result:

    latest = result.get("latest", {})

    history = result.get("history", [])

    df = pd.DataFrame(history)

    if df.empty:

        st.warning("No historical stock data available.")

    else:

        df["date"] = pd.to_datetime(
            df["date"],
            errors="coerce"
        )

        df = df.dropna(subset=["date"])

        for column in [
            "close",
            "volume",
            "SMA_20",
            "SMA_50",
            "RSI_14",
            "daily_return"
        ]:

            if column in df.columns:

                df[column] = pd.to_numeric(
                    df[column],
                    errors="coerce"
                )

        df = df.sort_values("date")

        st.divider()

        st.subheader(
            f"{result['ticker']} — Stock Overview"
        )


        # =================================
        # 8. KEY STOCK METRICS
        # =================================

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Closing Price",
            format_value(
                latest.get("closing_price"),
                prefix="₹"
            )
        )

        c2.metric(
            "SMA 20",
            format_value(
                latest.get("SMA_20"),
                prefix="₹"
            )
        )

        c3.metric(
            "SMA 50",
            format_value(
                latest.get("SMA_50"),
                prefix="₹"
            )
        )

        c4.metric(
            "RSI (14)",
            format_value(
                latest.get("RSI_14")
            )
        )

        st.caption(
            f"Historical Period: {result.get('period')} | "
            f"Trading Volume: "
            f"{format_value(latest.get('volume'), decimals=0)} shares"
        )


        # =================================
        # 9. FUNDAMENTAL ANALYSIS
        # =================================

        st.divider()

        st.subheader("🏢 Company Fundamental Analysis")

        fundamentals = st.session_state.get(
            "fundamentals_result"
        )

        if fundamentals and fundamentals.get("ticker") == result.get("ticker"):

            st.markdown(
                f"### {fundamentals.get('company_name') or result['ticker']}"
            )

            sector = fundamentals.get("sector") or "Unavailable"

            industry = fundamentals.get("industry") or "Unavailable"

            st.caption(
                f"Sector: {sector} | Industry: {industry}"
            )

            # ---------------------------------
            # MARKET CAPITALISATION
            # INDIAN NUMBERING SYSTEM
            # ---------------------------------

            market_cap = fundamentals.get("market_cap")

            currency = fundamentals.get("currency") or "INR"

            market_cap_display = format_market_cap(
                market_cap,
                currency
            )

            # First row of fundamentals
            f1, f2, f3, f4 = st.columns(4)

            f1.metric(
                "Market Capitalisation",
                market_cap_display
            )

            f2.metric(
                "P/E Ratio",
                format_value(
                    fundamentals.get("trailing_pe")
                )
            )

            f3.metric(
                "Forward P/E",
                format_value(
                    fundamentals.get("forward_pe")
                )
            )

            f4.metric(
                "Price to Book",
                format_value(
                    fundamentals.get("price_to_book")
                )
            )

            # Second row of fundamentals
            f5, f6, f7, f8 = st.columns(4)

            f5.metric(
                "Revenue Growth",
                format_value(
                    fundamentals.get("revenue_growth"),
                    suffix="%"
                )
            )

            f6.metric(
                "Profit Margin",
                format_value(
                    fundamentals.get("profit_margin"),
                    suffix="%"
                )
            )

            f7.metric(
                "Return on Equity",
                format_value(
                    fundamentals.get("return_on_equity"),
                    suffix="%"
                )
            )

            f8.metric(
                "Dividend Yield",
                format_value(
                    fundamentals.get("dividend_yield"),
                    suffix="%"
                )
            )

            st.metric(
                "Debt to Equity",
                format_value(
                    fundamentals.get("debt_to_equity")
                )
            )

        else:

            fundamental_error = st.session_state.get(
                "fundamentals_error"
            )

            st.warning(
                "Fundamental information is currently unavailable."
            )

            if fundamental_error:

                with st.expander("View API error"):

                    st.write(fundamental_error)


        # =================================
        # 10. INTERACTIVE STOCK CHARTS
        # =================================

        st.divider()

        tab1, tab2, tab3 = st.tabs([
            "📈 Price Chart",
            "📊 Trading Volume",
            "📉 RSI"
        ])


        # PRICE CHART

        with tab1:

            fig = go.Figure()

            fig.add_trace(go.Scatter(
                x=df["date"],
                y=df["close"],
                name="Closing Price",
                line=dict(color="#38bdf8", width=2)
            ))

            fig.add_trace(go.Scatter(
                x=df["date"],
                y=df["SMA_20"],
                name="SMA 20",
                line=dict(color="#f59e0b", width=1.5)
            ))

            fig.add_trace(go.Scatter(
                x=df["date"],
                y=df["SMA_50"],
                name="SMA 50",
                line=dict(color="#a78bfa", width=1.5)
            ))

            fig.update_layout(
                title="Historical Stock Price",
                xaxis_title="Date",
                yaxis_title="Price (INR)",
                template="plotly_dark",
                height=500,
                hovermode="x unified"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )


        # VOLUME CHART

        with tab2:

            fig_volume = go.Figure()

            fig_volume.add_trace(go.Bar(
                x=df["date"],
                y=df["volume"],
                name="Trading Volume",
                marker_color="#38bdf8"
            ))

            fig_volume.update_layout(
                title="Trading Volume History",
                xaxis_title="Date",
                yaxis_title="Number of Shares",
                template="plotly_dark",
                height=450
            )

            st.plotly_chart(
                fig_volume,
                use_container_width=True
            )


        # RSI CHART

        with tab3:

            fig_rsi = go.Figure()

            fig_rsi.add_trace(go.Scatter(
                x=df["date"],
                y=df["RSI_14"],
                name="RSI 14",
                line=dict(color="#34d399", width=2)
            ))

            fig_rsi.add_hline(
                y=70,
                line_dash="dash",
                line_color="red",
                annotation_text="Overbought reference"
            )

            fig_rsi.add_hline(
                y=30,
                line_dash="dash",
                line_color="green",
                annotation_text="Oversold reference"
            )

            fig_rsi.update_layout(
                title="Relative Strength Index",
                xaxis_title="Date",
                yaxis_title="RSI",
                yaxis_range=[0, 100],
                template="plotly_dark",
                height=450
            )

            st.plotly_chart(
                fig_rsi,
                use_container_width=True
            )


        # =================================
        # 11. RAW HISTORICAL DATA
        # =================================

        with st.expander("View Historical Stock Data"):

            st.dataframe(
                df,
                use_container_width=True
            )

else:

    st.info(
        "Enter a stock ticker above and click "
        "'Analyse Stock' to get started."
    )


# =========================================
# ML STOCK PREDICTION
# =========================================

st.divider()

st.header("🤖 Machine Learning Stock Prediction")

st.write(
    "Use our Random Forest model to estimate the "
    "direction of the next trading session."
)

result = st.session_state.get("stock_result")

if result:

    current_ticker = result["ticker"]

    predict_button = st.button(
        "Generate ML Prediction",
        use_container_width=True
    )

    if predict_button:

        # Remove previous prediction
        st.session_state.pop("prediction_result", None)

        with st.spinner(
            "Training model and generating prediction..."
        ):

            try:

                response = requests.get(
                    f"{API_URL}/prediction/{current_ticker}",
                    timeout=180
                )

                response.raise_for_status()

                prediction_result = response.json()

                st.session_state["prediction_result"] = (
                    prediction_result
                )

                st.session_state["prediction_ticker"] = (
                    current_ticker
                )

            except requests.exceptions.Timeout:

                st.error(
                    "Prediction request timed out. "
                    "Please try again."
                )

            except requests.exceptions.HTTPError as error:

                try:
                    message = response.json().get(
                        "detail", str(error)
                    )
                except Exception:
                    message = str(error)

                st.error(f"Prediction API error: {message}")

            except requests.exceptions.RequestException as error:

                st.error(f"Connection error: {error}")


    # Display prediction
    prediction = st.session_state.get(
        "prediction_result"
    )

    if (
        prediction
        and st.session_state.get("prediction_ticker")
        == current_ticker
    ):

        st.subheader("Prediction Results")

        direction = prediction["predicted_direction"]

        probability = prediction[
            "model_estimated_probability_pct"
        ]

        col1, col2 = st.columns(2)

        with col1:

            if direction == "UP":

                st.success("Predicted Direction: UP ↑")

            else:

                st.warning(
                    "Predicted Direction: DOWN / UNCHANGED ↓"
                )

        with col2:

            st.metric(
                "Model-estimated probability",
                f"{probability:.2f}%"
            )

        st.caption(
            f"Observation date: "
            f"{prediction['observation_date']}"
        )

        st.divider()

        # Validation results
        validation = prediction["validation"]

        st.subheader("Model Validation Performance")

        v1, v2 = st.columns(2)

        v1.metric(
            "Random Forest Balanced Accuracy",
            f"{validation['random_forest_balanced_accuracy_pct']:.2f}%"
        )

        v2.metric(
            "Baseline Balanced Accuracy",
            f"{validation['baseline_balanced_accuracy_pct']:.2f}%"
        )

        st.write(
            "Training observations:",
            prediction["training_observations"]
        )

        st.caption(
            "Validation method: "
            + validation["method"]
        )

        st.info(prediction["disclaimer"])

else:

    st.info(
        "Analyse a stock first to activate ML predictions."
    )



# =========================================
# 12. MULTIPLE STOCK COMPARISON
# =========================================

st.divider()

st.header("📊 Compare Multiple Stocks")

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
        "Comparison Period",
        ["6mo", "1y", "2y", "5y"],
        index=1
    )

    compare_button = st.form_submit_button(
        "Compare Stocks",
        use_container_width=True
    )


# =========================================
# 13. FETCH COMPARISON DATA
# =========================================

if compare_button:

    st.session_state.pop("comparison_data", None)

    st.session_state.pop("comparison_summary", None)

    st.session_state.pop("comparison_errors", None)

    if len(selected_tickers) < 2:

        st.warning("Please select at least two stocks.")

    else:

        comparison_data = {}

        summary_rows = []

        comparison_errors = []

        with st.spinner("Comparing stocks..."):

            for symbol in selected_tickers:

                try:

                    result = fetch_stock(
                        symbol,
                        comparison_period
                    )

                    stock_df = pd.DataFrame(
                        result.get("history", [])
                    )

                    if stock_df.empty:

                        raise ValueError(
                            "No historical data returned."
                        )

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

                    stock_df = stock_df[
                        stock_df["close"] > 0
                    ]

                    if len(stock_df) < 2:

                        raise ValueError(
                            "Insufficient historical data."
                        )

                    first_price = stock_df["close"].iloc[0]

                    latest_price = stock_df["close"].iloc[-1]

                    # Calculate percentage performance
                    stock_df["Performance"] = (
                        (stock_df["close"] / first_price) - 1
                    ) * 100

                    comparison_data[symbol] = stock_df

                    summary_rows.append({

                        "Stock": symbol,

                        "Starting Price": round(
                            first_price, 2
                        ),

                        "Latest Price": round(
                            latest_price, 2
                        ),

                        "Period Return (%)": round(
                            stock_df["Performance"].iloc[-1],
                            2
                        )

                    })

                except Exception as error:

                    comparison_errors.append(
                        f"{symbol}: {error}"
                    )

        st.session_state["comparison_data"] = comparison_data

        st.session_state["comparison_summary"] = summary_rows

        st.session_state["comparison_errors"] = comparison_errors


# =========================================
# 14. DISPLAY COMPARISON RESULTS
# =========================================

comparison_data = st.session_state.get(
    "comparison_data"
)

if comparison_data:

    comparison_errors = st.session_state.get(
        "comparison_errors",
        []
    )

    for error in comparison_errors:

        st.warning(error)

    st.subheader("Stock Performance Comparison")

    fig_compare = go.Figure()

    for symbol, stock_df in comparison_data.items():

        fig_compare.add_trace(go.Scatter(

            x=stock_df["date"],

            y=stock_df["Performance"],

            mode="lines",

            name=symbol

        ))

    fig_compare.update_layout(

        title="Percentage Performance Since Start of Period",

        xaxis_title="Date",

        yaxis_title="Return (%)",

        template="plotly_dark",

        height=500,

        hovermode="x unified"

    )

    fig_compare.add_hline(
        y=0,
        line_dash="dash",
        line_color="white"
    )

    st.plotly_chart(
        fig_compare,
        use_container_width=True
    )

    st.subheader("Performance Summary")

    summary_df = pd.DataFrame(
        st.session_state.get("comparison_summary", [])
    )

    st.dataframe(
        summary_df,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Returns are calculated using each stock's first "
        "available observation in the selected period. "
        "They do not include dividends or transaction costs."
    )


# =========================================
# 15. FOOTER
# =========================================

st.divider()


# =========================================
# 15. AI RESEARCH ASSISTANT
# =========================================

st.divider()

st.header("🤖 AI Financial Research Assistant")

st.write(
    "Ask questions about the company using its "
    "available technical and fundamental data."
)

if result:

    with st.form("ai_research_form"):

        question = st.text_area(
            "Ask your financial research question",

            placeholder=(
                "Example: Explain this company's financial "
                "performance and technical indicators."
            ),

            height=100
        )

        ask_button = st.form_submit_button(
            "Generate AI Research",
            use_container_width=True
        )

    if ask_button:

        if not question.strip():

            st.warning("Please enter a question.")

        else:

            technical_data = result.get("latest", {})

            fundamentals = st.session_state.get(
                "fundamentals_result"
            )

            # Avoid sending another company's fundamentals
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

            with st.spinner(
                "AI is analysing the company's financial data..."
            ):

                try:

                    response = requests.post(
                        f"{API_URL}/research",
                        json=payload,
                        timeout=120
                    )

                    response.raise_for_status()

                    research_result = response.json()

                    st.session_state["ai_research_answer"] = (
                        research_result
                    )

                    st.session_state["ai_research_ticker"] = (
                        result["ticker"]
                    )

                except requests.exceptions.RequestException as error:

                    st.error(
                        f"AI Research request failed: {error}"
                    )


    # Display previous answer for the current stock

    research_result = st.session_state.get(
        "ai_research_answer"
    )

    if (
        research_result
        and st.session_state.get("ai_research_ticker")
        == result.get("ticker")
    ):

        st.subheader("AI Research Report")

        st.markdown(research_result.get("answer", ""))

        st.caption(
            research_result.get("disclaimer", "")
        )

else:

    st.info(
        "Analyse a stock first to activate the AI Research Assistant."
    )


st.caption(
    "AI Stock Market Research Platform | "
    "Educational and research purposes only. "
    "Market data may be delayed or incomplete. "
    "Not investment advice."
)
