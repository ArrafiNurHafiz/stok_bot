import yfinance as yf
import pandas as pd
import ta
from datetime import datetime

class StockAnalyzer:
    def __init__(self, ticker):
        self.ticker_symbol = ticker
        # Append .JK for Indonesian stocks if not present
        if not self.ticker_symbol.endswith('.JK'):
            self.ticker_symbol += '.JK'
        self.ticker = yf.Ticker(self.ticker_symbol)

    def get_data(self, period="1y"):
        """Fetches historical data"""
        try:
            df = self.ticker.history(period=period)
            if df.empty:
                return None
            return df
        except Exception as e:
            print(f"Error fetching data for {self.ticker_symbol}: {e}")
            return None

    def analyze(self):
        """Calculates indicators and returns a summary dictionary"""
        df = self.get_data()
        if df is None:
            return None

        # Calculate Moving Averages
        df['MA20'] = ta.trend.sma_indicator(df['Close'], window=20)
        df['MA50'] = ta.trend.sma_indicator(df['Close'], window=50)
        df['MA200'] = ta.trend.sma_indicator(df['Close'], window=200)

        # Get latest values
        last_row = df.iloc[-1]
        prev_row = df.iloc[-2]
        
        current_price = last_row['Close']
        ma20 = last_row['MA20']
        ma50 = last_row['MA50']
        ma200 = last_row['MA200']
        
        volume = last_row['Volume']
        avg_vol = df['Volume'].tail(20).mean()

        # Determine Position relative to MAs
        position = "N/A"
        if current_price > ma20 and current_price > ma50 and current_price > ma200:
            position = "⬆️ di atas semua MA"
        elif current_price < ma20 and current_price < ma50 and current_price < ma200:
            position = "⬇️ di bawah semua MA"
        else:
            position = "➡️ Mixed"

        # Determine Trend (Simple logic)
        trend = "Sideways"
        if current_price > ma50:
             trend = "Bullish"
        elif current_price < ma50:
             trend = "Bearish"

        # Support & Resistance (Simple recent deviations)
        # Using last 20 days min/max as simple S/R
        recent_low = df['Low'].tail(20).min()
        recent_high = df['High'].tail(20).max()

        support = recent_low
        resistance = recent_high

        # Volume Trend
        vol_status = "Normal"
        if volume > avg_vol * 1.5:
            vol_status = "Menguat Signifikan"
        elif volume > avg_vol:
             vol_status = "Menguat"
        else:
            vol_status = "Lemah"

        # --- RECOMMENDATION LOGIC ---
        recommendation = "NETRAL"
        action_advice = "Wait and See"
        risk_level = "Medium"

        # 1. Check Trend
        if current_price > ma200:
            if current_price > ma50:
                 # Strong Bullish
                 if current_price < resistance * 0.98:
                     recommendation = "✅ BUY"
                     action_advice = "Potensi kenaikan, aman untuk masuk bertahap."
                     risk_level = "Low-Medium"
                 else:
                     recommendation = "⚠️ WAIT"
                     action_advice = "Harga dekat resisten, rawan koreksi. Jangan FOMO."
                     risk_level = "High (Dekat Pucuk)"
            elif current_price > ma20:
                 recommendation = "👀 PANTAU"
                 action_advice = "Mencoba rebound, tunggu konfirmasi volume."
                 risk_level = "Medium"
            else:
                 recommendation = "⚠️ WAIT"
                 action_advice = "Sedang koreksi jangka pendek."
                 risk_level = "Medium"
        else:
            # Below MA200 = Bearish
            recommendation = "⛔ JANGAN BELI"
            action_advice = "Tren turun (Bearish). Risiko tinggi nyangkut."
            risk_level = "High"

        return {
            "price": current_price,
            "ma20": ma20,
            "ma50": ma50,
            "ma200": ma200,
            "position": position,
            "trend": trend,
            "support": support,
            "resistance": resistance,
            "volume_status": vol_status,
            "recommendation": recommendation,
            "action_advice": action_advice,
            "risk_level": risk_level
        }

if __name__ == "__main__":
    # Test
    analyzer = StockAnalyzer("TPIA")
    print(analyzer.analyze())
