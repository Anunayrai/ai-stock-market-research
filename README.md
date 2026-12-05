# NEXUS — AI Stock Market Research & Analysis Platform

NEXUS is an AI-powered stock market research and analysis platform built using Python. It combines financial data, technical indicators, fundamental analysis, machine learning predictions, and AI-assisted research in one dashboard.

The project aims to make stock market research more accessible through an interactive interface and data-driven insights.

## Features

- **Stock Search:** Search for Indian and international stocks by company name or ticker symbol.
- **Historical Stock Data:** Retrieve and analyse historical stock prices across different time periods.
- **Technical Analysis:** Calculate indicators such as SMA 20, SMA 50, and RSI.
- **Fundamental Analysis:** Display financial metrics such as market capitalisation, P/E ratio, revenue growth, profit margin, and debt-to-equity ratio.
- **Machine Learning Predictions:** Use machine learning models to estimate stock price direction.
- **Stock Comparison:** Compare multiple stocks using their market data and financial metrics.
- **AI Research Assistant:** Generate AI-assisted explanations and research using Gemini.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Backend | FastAPI |
| Frontend | Streamlit |
| Data Processing | Pandas |
| Financial Data | Yahoo Finance (`yfinance`) |
| Visualisation | Plotly |
| Machine Learning | Scikit-learn |
| AI Integration | Google Gemini API |

## Project Architecture

```text
NEXUS
│
├── main.py          # FastAPI backend and analysis endpoints
├── dashboard.py    # Streamlit dashboard
├── .env            # API credentials (not committed)
├── .gitignore
└── README.md
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/Anunayrai/ai-stock-market-research.git
cd ai-stock-market-research
```

### 2. Install dependencies

If the project includes a `requirements.txt` file:

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file in the project root and add your Gemini API key using the variable name expected by the application.

**Important:** Never upload your `.env` file or API credentials to GitHub.

### 4. Start the backend

```bash
python -m uvicorn main:app --reload
```

Backend API: `http://127.0.0.1:8000`

API documentation: `http://127.0.0.1:8000/docs`

### 5. Start the dashboard

Open another terminal in the project directory:

```bash
python -m streamlit run dashboard.py
```

Dashboard: `http://localhost:8501`

## Machine Learning Disclaimer

Machine learning predictions are experimental estimates based on historical market data. Financial markets are affected by many unpredictable factors, and model outputs are not guaranteed to be accurate.

NEXUS is an educational and research project, not a financial advisory service or a trading recommendation system.

## Future Improvements

- Improve machine learning model performance.
- Expand financial datasets and analysis capabilities.
- Add more technical indicators.
- Improve AI-generated financial research.
- Enhance dashboard usability and visualisation.

## Author

**Anunay Kumar**

GitHub: [@Anunayrai](https://github.com/Anunayrai)

---

*Built as an educational project exploring the intersection of Artificial Intelligence, Machine Learning, Backend Development, and Financial Markets.*