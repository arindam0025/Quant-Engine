<div align="center">
  <img src="https://raw.githubusercontent.com/lucide-icons/lucide/main/icons/activity.svg" width="100" height="100" alt="QuantEngine Logo">
  <h1>⚡ QuantEngine</h1>
  <p><strong>A High-Performance Quantitative Finance Framework & Realtime Dashboard</strong></p>
</div>

---

<br />

## 🚀 Overview

**QuantEngine** is a state-of-the-art quantitative finance framework paired with a visually stunning, real-time web dashboard. It is designed to evaluate, backtest, and visualize complex pricing models like Black-Scholes, Merton, and Dupire Local Volatility dynamically. 

The accompanying modern React dashboard streams live metrics, offering institutional-grade analytics, interactive data visualizations, and real-time AI-driven market insights directly to your browser.

## ✨ Key Features

### 🧠 Advanced Quantitative Models
- **Black-Scholes Pricing:** Standard option pricing diagnostics.
- **Merton Jump-Diffusion:** Advanced pricing models for realistic market distributions.
- **Dupire Local Volatility:** Sophisticated modeling for volatility surfaces.

### 📊 Real-Time Analytics Dashboard
- **TradingView-Style Price Charts:** Smooth, dynamic area charts rendering tick-by-tick historical price actions for multiple assets.
- **Multi-Asset Support:** Seamlessly switch data streams between major indices and mega-cap tech stocks (SPY, QQQ, AAPL, NVDA, TSLA, MSFT, and more).
- **Order Book Depth Visualization:** Live area charts illustrating bid/ask accumulation and spread dynamics around the mathematical mid-price.
- **Volatility Smile & Error Distributions:** Analyze implied volatility across strikes and benchmark model Root Mean Square Error (RMSE) / Mean Absolute Error (MAE) via interactive Recharts.

### 🤖 Quantitative Insight Engine
An automated AI insight module that actively monitors the real-time volatility skew and pricing model outputs to deliver plain-English, actionable market intel (e.g., detecting bearish put skew or bullish momentum).

## 🛠️ Technology Stack

- **Backend / Core Engine:** Python, FastAPI, NumPy, Pandas
- **Frontend / Dashboard:** React, Vite, TypeScript, Tailwind CSS, Recharts, Lucide Icons
- **Design System:** Premium dark mode, glassmorphism UI, neon accents, and responsive layouts.

## ⚙️ Getting Started

### Prerequisites
- Python 3.9+
- Node.js & npm

### Backend Setup
1. Clone the repository:
   ```bash
   git clone https://github.com/arindam0025/Quant-Engine.git
   cd Quant-Engine
   ```
2. Create and activate a virtual environment (optional but recommended):
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```
3. Run the FastAPI backend server:
   ```bash
   uvicorn api:app --reload --port 8000
   ```

### Frontend Setup
1. Navigate to the dashboard directory:
   ```bash
   cd realtime-dashboard
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Start the Vite development server:
   ```bash
   npm run dev
   ```
4. Open your browser and navigate to `http://localhost:5173` to view the dashboard!

## 📸 Dashboard Screenshots

*Market Data View - Real-time asset summaries with TradingView-style charts and AI Insights.*

*Model Metrics - Deep dive into Implied Volatility Smiles and Model Error Distributions.*

*(Add high-resolution screenshots of the dashboard here)*

## 🤝 Contributing
Contributions, issues, and feature requests are welcome! Feel free to check the issues page.

## 📜 License
This project is proprietary and built for demonstration of quantitative and full-stack development capabilities.

---
<div align="center">
  <i>Engineered for the modern quantitative analyst.</i>
</div>
