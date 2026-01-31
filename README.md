# PortfolioHub - Investment Portfolio Tracker

<div align="center">

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![yfinance](https://img.shields.io/badge/yfinance-API-00D4AA?style=for-the-badge)
![CoinGecko](https://img.shields.io/badge/CoinGecko-API-8DC63F?style=for-the-badge)

**A modern, real-time investment portfolio tracker built with Python and Streamlit**

[Features](#-features) • [Demo](#-demo) • [Installation](#-installation) • [Usage](#-usage) • [Tech Stack](#-tech-stack) • [Project Structure](#-project-structure)

</div>

---

## Overview

PortfolioHub is a web application that allows users to track their investment portfolio across multiple platforms (stocks, ETFs, and cryptocurrencies) with real-time price updates. Built as a demonstration of Python, Streamlit, and financial API integration skills.

> **Note:** This is a demo version. Data persists only during the current session (no database).

---

## Features

- **Real-time Price Data** - Live prices from yfinance (stocks/ETFs) and CoinGecko (cryptocurrencies)
- **Multi-Platform Support** - Track investments from HAPI, Interactive Brokers, Binance, Phantom, and more
- **Smart Ticker Validation** - Automatic validation and normalization of ticker symbols
- **Portfolio Analytics** - Calculate total value, P&L, and percentage returns
- **Interactive Charts** - Pie charts showing distribution by asset, category, and platform
- **Dark Mode UI** - Modern cyberpunk-inspired dark theme
- **Responsive Design** - Works on desktop and mobile devices

---

## Demo

### Adding Assets

Users can easily add assets to their portfolio by entering the ticker symbol, quantity, average purchase price, and platform.

<!-- Add your screenshot here -->
<!-- Recommended size: 1200x800px or similar aspect ratio -->

![Adding Assets](screenshots/add-assets.png)

*Screenshot: Landing page with the asset entry form. Users can search for tickers, enter their average cost, and select the trading platform.*

---

### Portfolio Dashboard

The dashboard displays comprehensive portfolio analytics including total value, P&L, distribution charts, and a detailed asset table.

<!-- Add your screenshot here -->
<!-- Recommended size: 1200x800px or similar aspect ratio -->

![Portfolio Dashboard](screenshots/dashboard.png)

*Screenshot: Portfolio dashboard showing KPIs, distribution pie charts (by asset, category, and platform), and the detailed asset table with real-time prices.*

---

### Dashboard Features

| Feature | Description |
|---------|-------------|
| **KPIs Card** | Total portfolio value, invested amount, P&L in USD and percentage |
| **Distribution Charts** | Interactive pie charts with multiple views (by asset, category, platform) |
| **Asset Table** | Detailed view with ticker, type, quantity, avg cost, current price, and P&L |
| **Real-time Updates** | Refresh button to fetch latest market prices |

---

## Installation

### Prerequisites

- Python 3.9 or higher
- pip (Python package manager)

### Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/YOUR_USERNAME/portfoliohub.git
   cd portfoliohub
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**
   ```bash
   streamlit run app.py
   ```

5. **Open in browser**

   The app will automatically open at `http://localhost:8501`

---

## Usage

### Adding Assets

1. Enter the **ticker symbol** (e.g., `AAPL`, `BTC`, `SPY`)
   - For cryptocurrencies, you can enter `BTC` or `BTC-USD` (auto-normalized)
2. Enter the **quantity** you own
3. Enter your **average purchase price** in USD
4. Select the **platform** where you hold the asset
5. Click **"Validate and Add"**

### Viewing the Dashboard

1. After adding at least one asset, click **"View Dashboard"**
2. The dashboard will fetch real-time prices and calculate your P&L
3. Use the tabs to view different distribution charts
4. Click **"Refresh"** to update prices
5. Click **"Add more assets"** to return to the form

---

## Tech Stack

### Core Technologies

| Technology | Purpose |
|------------|---------|
| **Python 3.9+** | Backend logic and data processing |
| **Streamlit** | Web application framework |
| **Pandas** | Data manipulation and analysis |
| **Plotly** | Interactive chart visualization |

### APIs

| API | Purpose |
|-----|---------|
| **yfinance** | Stock and ETF price data from Yahoo Finance |
| **CoinGecko** | Cryptocurrency price data (free, no API key required) |

### Supported Assets

- **Stocks**: AAPL, MSFT, GOOGL, TSLA, META, NVDA, and 50+ more
- **ETFs**: SPY, QQQ, VOO, VTI, ARKK, and more
- **Cryptocurrencies**: BTC, ETH, SOL, XRP, ADA, DOGE, and 40+ more

---

## Project Structure

```
portfoliohub/
├── app.py              # Main Streamlit application
│   ├── Configuration   # Page setup and CSS styles
│   ├── Ticker Database # Known tickers with metadata
│   ├── Search Functions# Ticker search and validation
│   ├── Dashboard       # Portfolio rendering logic
│   └── Landing Page    # Form and UI components
│
├── market_data.py      # Market data module
│   ├── CoinGecko       # Crypto price fetching
│   ├── yfinance        # Stock/ETF price fetching
│   └── Batch Processing# Optimized multi-ticker queries
│
├── requirements.txt    # Python dependencies
├── .gitignore         # Git ignore rules
└── README.md          # This file
```

### Key Components

#### `app.py` (Main Application)

- **TICKER_DATABASE**: Dictionary of 60+ known tickers with name, type, and exchange
- **buscar_tickers()**: Fuzzy search function for ticker lookup
- **validar_y_normalizar_ticker()**: Validates tickers against yfinance API
- **render_dashboard()**: Renders KPIs, charts, and asset table
- **render_landing()**: Renders the landing page with asset form

#### `market_data.py` (Price Data Module)

- **CRIPTOS_COINGECKO**: Mapping of crypto symbols to CoinGecko IDs
- **obtener_precio_coingecko()**: Fetches crypto prices from CoinGecko
- **obtener_precio_yfinance()**: Fetches stock/ETF prices from yfinance
- **obtener_precios()**: Batch price fetching with automatic source selection

---

## API Rate Limits

| API | Rate Limit | Notes |
|-----|------------|-------|
| **yfinance** | ~2000 requests/hour | No API key required |
| **CoinGecko** | 10-50 calls/minute | Free tier, no API key required |

The application includes fallback mechanisms for when APIs are temporarily unavailable.

---

## Supported Platforms

The app supports tracking investments from:

- **HAPI** - Colombian investment platform
- **IBKR** - Interactive Brokers
- **Binance** - Cryptocurrency exchange
- **Phantom** - Solana wallet
- **Trii** - Investment platform
- **Wenia** - Fintech platform
- **Other** - Any other platform

---

## Customization

### Adding New Tickers

Edit the `TICKER_DATABASE` dictionary in `app.py`:

```python
TICKER_DATABASE = {
    'NEW_TICKER': {
        'name': 'Company Name',
        'type': 'stock',  # or 'etf', 'crypto'
        'exchange': 'NASDAQ'
    },
    # ... existing tickers
}
```

### Adding New Cryptocurrencies

Edit the `CRIPTOS_COINGECKO` dictionary in `market_data.py`:

```python
CRIPTOS_COINGECKO = {
    'NEW_CRYPTO': 'coingecko-id',
    # ... existing cryptos
}
```

Find CoinGecko IDs at: https://www.coingecko.com/

---

## Future Improvements

- [ ] Persistent storage with SQLite or PostgreSQL
- [ ] User authentication
- [ ] Historical portfolio performance chart
- [ ] CSV import/export functionality
- [ ] Multiple currency support
- [ ] Mobile-optimized UI
- [ ] Portfolio sharing via unique links

---

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## Acknowledgments

- [Streamlit](https://streamlit.io/) for the amazing web framework
- [yfinance](https://github.com/ranaroussi/yfinance) for Yahoo Finance API wrapper
- [CoinGecko](https://www.coingecko.com/) for free cryptocurrency data API
- [Plotly](https://plotly.com/) for interactive charts

---

<div align="center">

**Built with Python and Streamlit**

If you found this project helpful, please consider giving it a star!

</div>
