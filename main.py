from pathlib import Path
from fastapi import FastAPI, HTTPException
import yfinance as yf
import pandas as pd
import numpy as np
import os
import json
import logging
from sklearn.ensemble import RandomForestClassifier
from sklearn.dummy import DummyClassifier
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import balanced_accuracy_score

from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel, Field
# Load environment variables from the project folder

BASE_DIR = Path(__file__).resolve().parent

ENV_PATH = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_PATH, override=True)

print(
    "Gemini API key loaded:",
    bool(os.getenv("GEMINI_API_KEY"))
) 
load_dotenv()

app = FastAPI(
    title="AI Stock Market Research Platform",
    description="Stock analysis and research API",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Welcome to AI Stock Market Research Platform!",
        "status": "Running"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/stock/{ticker}")
def analyse_stock(ticker: str, period: str = "1y"):

    # Validate period
    allowed_periods = ["6mo", "1y", "2y", "5y"]

    if period not in allowed_periods:
        raise HTTPException(
            status_code=400,
            detail="Period must be 6mo, 1y, 2y or 5y"
        )

    ticker = ticker.strip().upper()

    try:
        # Fetch stock data
        stock = yf.Ticker(ticker)
        df = stock.history(period=period)

        if df.empty:
            raise HTTPException(
                status_code=404,
                detail="No stock data found for this ticker"
            )

        # Calculate moving averages
        df["SMA_20"] = df["Close"].rolling(20).mean()
        df["SMA_50"] = df["Close"].rolling(50).mean()

        # Calculate daily returns
        df["Daily_Return"] = (
            df["Close"].pct_change(fill_method=None) * 100
        )

        # Calculate RSI
        delta = df["Close"].diff()

        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)

        avg_gain = gain.ewm(
            alpha=1/14,
            min_periods=14,
            adjust=False
        ).mean()

        avg_loss = loss.ewm(
            alpha=1/14,
            min_periods=14,
            adjust=False
        ).mean()

        rs = avg_gain / avg_loss

        df["RSI_14"] = 100 - (100 / (1 + rs))

        # Prepare latest stock information
        latest = df.iloc[-1]

        def clean_number(value):
            if pd.isna(value):
                return None
            return round(float(value), 2)

        # Return the latest 30 records
        history = []

        for date, row in df.iterrows():

            history.append({
                "date": date.strftime("%Y-%m-%d"),
                "close": clean_number(row["Close"]),
                "volume": int(row["Volume"]),
                "SMA_20": clean_number(row["SMA_20"]),
                "SMA_50": clean_number(row["SMA_50"]),
                "RSI_14": clean_number(row["RSI_14"]),
                "daily_return": clean_number(row["Daily_Return"])
            })

        return {
            "ticker": ticker,
            "period": period,
            "latest": {
                "closing_price": clean_number(latest["Close"]),
                "SMA_20": clean_number(latest["SMA_20"]),
                "SMA_50": clean_number(latest["SMA_50"]),
                "RSI_14": clean_number(latest["RSI_14"]),
                "volume": int(latest["Volume"])
            },
            "history": history
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"Stock data retrieval failed: {str(error)}"
        )
    
@app.get("/fundamentals/{ticker}")
def get_fundamentals(ticker: str):

    ticker = ticker.strip().upper()

    try:
        stock = yf.Ticker(ticker)
        info = stock.info

        if not info:
            raise HTTPException(
                status_code=404,
                detail="Company information unavailable"
            )

        def get_value(key):
            value = info.get(key)

            if value is None:
                return None

            try:
                value = float(value)

                if not np.isfinite(value):
                    return None

                return round(value, 2)

            except (TypeError, ValueError):
                return None

        return {
            "ticker": ticker,
            "company_name": info.get("longName"),
            "sector": info.get("sector"),
            "industry": info.get("industry"),
            "currency": info.get("currency"),

            "market_cap": info.get("marketCap"),

            "trailing_pe": get_value("trailingPE"),
            "forward_pe": get_value("forwardPE"),
            "price_to_book": get_value("priceToBook"),

            "revenue_growth": (
                round(get_value("revenueGrowth") * 100, 2)
                if get_value("revenueGrowth") is not None
                else None
            ),

            "profit_margin": (
                round(get_value("profitMargins") * 100, 2)
                if get_value("profitMargins") is not None
                else None
            ),

            "return_on_equity": (
                round(get_value("returnOnEquity") * 100, 2)
                if get_value("returnOnEquity") is not None
                else None
            ),

            "debt_to_equity": get_value("debtToEquity"),

            "dividend_yield": (
                round(get_value("dividendYield") * 100, 2)
                if get_value("dividendYield") is not None
                else None
            )
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"Fundamental data retrieval failed: {str(error)}"
        )
class ResearchRequest(BaseModel):

    ticker: str = Field(min_length=1, max_length=30)

    question: str = Field(min_length=3, max_length=1000)

    technical_data: dict

    fundamental_data: dict | None = None

@app.post("/research")
def ai_research(request: ResearchRequest):

    # Get Gemini API key
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise HTTPException(
            status_code=500,
            detail="Gemini API key not found. Check your .env file."
        )

    # Prepare stock information
    stock_context = {
        "ticker": request.ticker,
        "technical_indicators": request.technical_data,
        "fundamental_metrics": request.fundamental_data
    }

    # Create the AI prompt
    prompt = f"""
You are an AI financial research assistant.

Your job is to explain stock market and company
financial information in beginner-friendly language.

The user is asking about: {request.ticker}

USER QUESTION:
{request.question}

AVAILABLE FINANCIAL DATA:
{json.dumps(stock_context, indent=2, ensure_ascii=False, default=str)}

IMPORTANT RULES:

1. Use only the financial data supplied above.
2. Never invent missing financial figures.
3. Clearly identify unavailable information.
4. Explain technical indicators and financial ratios.
5. Explain both positive and negative observations.
6. Distinguish facts from interpretations.
7. Do not claim that historical performance guarantees
   future performance.
8. Do not provide personalized buy or sell instructions.
9. If the supplied data cannot answer the question,
   explain what additional information is required.
10. Structure the answer with headings and bullet points.

Provide a useful, balanced financial research explanation.
"""

    try:

        # Connect to Gemini
        client = genai.Client(api_key=api_key)

        # Generate AI response
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        answer = (response.text or "").strip()

        if not answer:
            raise HTTPException(
                status_code=502,
                detail="Gemini returned an empty response."
            )

        return {
            "ticker": request.ticker,
            "question": request.question,
            "answer": answer,
            "model": "gemini-3.5-flash-lite",
            "disclaimer": (
                "For educational and research purposes only. "
                "Not investment advice."
            )
        }

    except HTTPException:
        raise

    except Exception:
        logging.exception("Gemini API request failed")

        raise HTTPException(
            status_code=502,
            detail=(
                "Gemini request failed. Check the backend "
                "terminal, API key and model availability."
            )
        )
    
@app.get("/prediction/{ticker}")
def predict_next_session(ticker: str):

    ticker = ticker.strip().upper()

    try:

        # ---------------------------------
        # 1. FETCH FIVE YEARS OF DATA
        # ---------------------------------

        stock = yf.Ticker(ticker)

        df = stock.history(period="5y")

        if df.empty:

            raise HTTPException(
                status_code=404,
                detail="No stock data found."
            )

        df = df.copy()

        # ---------------------------------
        # 2. FEATURE ENGINEERING
        # ---------------------------------

        df["Return_1D"] = (
            df["Close"].pct_change(fill_method=None) * 100
        )

        df["Return_5D"] = (
            df["Close"].pct_change(5, fill_method=None) * 100
        )

        df["Return_20D"] = (
            df["Close"].pct_change(20, fill_method=None) * 100
        )

        df["SMA_20"] = df["Close"].rolling(20).mean()

        df["SMA_50"] = df["Close"].rolling(50).mean()

        df["Volatility_10D"] = (
            df["Return_1D"].rolling(10).std()
        )

        df["Volume_Change"] = (
            df["Volume"].pct_change(fill_method=None) * 100
        )

        df["Price_vs_SMA20"] = (
            df["Close"] / df["SMA_20"] - 1
        ) * 100

        df["Price_vs_SMA50"] = (
            df["Close"] / df["SMA_50"] - 1
        ) * 100

        features = [
            "Return_1D",
            "Return_5D",
            "Return_20D",
            "Volatility_10D",
            "Volume_Change",
            "Price_vs_SMA20",
            "Price_vs_SMA50"
        ]

        df = df.replace([np.inf, -np.inf], np.nan)

        # Keep rows with valid features
        feature_data = df.dropna(
            subset=features
        ).copy()

        if len(feature_data) < 300:

            raise HTTPException(
                status_code=400,
                detail="Insufficient historical data."
            )

        # ---------------------------------
        # 3. CREATE NEXT-DAY TARGET
        # ---------------------------------

        feature_data["Target"] = (
            feature_data["Return_1D"].shift(-1)
        )

        training_data = feature_data.dropna(
            subset=features + ["Target"]
        )

        X = training_data[features]

        y = (
            training_data["Target"] > 0
        ).astype(int)

        if y.nunique() < 2:

            raise HTTPException(
                status_code=400,
                detail="Insufficient variation in stock returns."
            )

        # Latest row is used for prediction.
        # Its next-day target is not yet known.

        latest_features = feature_data[
            features
        ].iloc[[-1]]

        # ---------------------------------
        # 4. FIVE-FOLD TIME SERIES VALIDATION
        # ---------------------------------

        tscv = TimeSeriesSplit(n_splits=5)

        rf_scores = []

        baseline_scores = []

        for train_idx, test_idx in tscv.split(X):

            X_train_fold = X.iloc[train_idx]
            X_test_fold = X.iloc[test_idx]

            y_train_fold = y.iloc[train_idx]
            y_test_fold = y.iloc[test_idx]

            # Random Forest
            fold_model = RandomForestClassifier(
                n_estimators=300,
                max_depth=3,
                min_samples_leaf=5,
                random_state=42,
                n_jobs=-1
            )

            fold_model.fit(
                X_train_fold,
                y_train_fold
            )

            rf_pred = fold_model.predict(X_test_fold)

            rf_scores.append(
                balanced_accuracy_score(
                    y_test_fold,
                    rf_pred
                )
            )

            # Majority-class baseline
            baseline = DummyClassifier(
                strategy="most_frequent"
            )

            baseline.fit(
                X_train_fold,
                y_train_fold
            )

            baseline_pred = baseline.predict(X_test_fold)

            baseline_scores.append(
                balanced_accuracy_score(
                    y_test_fold,
                    baseline_pred
                )
            )

        rf_cv = float(np.mean(rf_scores))

        baseline_cv = float(np.mean(baseline_scores))

        # ---------------------------------
        # 5. TRAIN FINAL MODEL
        # ---------------------------------

        model = RandomForestClassifier(
            n_estimators=300,
            max_depth=3,
            min_samples_leaf=5,
            random_state=42,
            n_jobs=-1
        )

        model.fit(X, y)

        # ---------------------------------
        # 6. PREDICT NEXT SESSION DIRECTION
        # ---------------------------------

        prediction = int(
            model.predict(latest_features)[0]
        )

        probabilities = model.predict_proba(
            latest_features
        )[0]

        predicted_probability = float(
            probabilities[
                list(model.classes_).index(prediction)
            ]
        )

        direction = (
            "UP" if prediction == 1
            else "DOWN_OR_UNCHANGED"
        )

        # ---------------------------------
        # 7. RETURN RESULTS
        # ---------------------------------

        return {

            "ticker": ticker,

            "observation_date": (
                feature_data.index[-1].strftime("%Y-%m-%d")
            ),

            "prediction_horizon": "Next trading session",

            "predicted_direction": direction,

            "model_estimated_probability_pct": round(
                predicted_probability * 100,
                2
            ),

            "training_observations": len(X),

            "validation": {

                "method": "Five-fold TimeSeriesSplit",

                "random_forest_balanced_accuracy_pct": round(
                    rf_cv * 100,
                    2
                ),

                "baseline_balanced_accuracy_pct": round(
                    baseline_cv * 100,
                    2
                )

            },

            "disclaimer": (
                "Experimental machine learning output. "
                "Predictions are not reliable trading signals. "
                "Model probabilities are not calibrated. "
                "Not investment advice."
            )

        }

    except HTTPException:
        raise

    except Exception as error:

        logging.exception("Stock prediction failed")

        raise HTTPException(
            status_code=502,
            detail=f"Prediction failed: {str(error)[:300]}"
        )
@app.get("/search/{query}")
def search_stocks(query: str):
    try:
        results = yf.Search(query, max_results=10).quotes

        suggestions = []

        for stock in results:
            if stock.get("quoteType") == "EQUITY":
                suggestions.append({
                    "name": stock.get("longname") or stock.get("shortname"),
                    "ticker": stock.get("symbol"),
                    "exchange": stock.get("exchange"),
                })

        return {"results": suggestions}

    except Exception as e:
        return {"results": [], "error": str(e)}


   
