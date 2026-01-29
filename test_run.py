from analyzer import StockAnalyzer
from news_engine import NewsEngine
from formatter import format_message

def test_simulation(ticker):
    print(f"--- Simulating Analysis for {ticker} ---")
    
    # 1. Analyze Data
    print("Fetching Stock Data...")
    analyzer = StockAnalyzer(ticker)
    data = analyzer.analyze()
    
    if data:
        print("[OK] Data fetched.")
    else:
        print("[FAIL] Could not fetch data.")
        return

    # 2. Check News
    print("Checking News...")
    news_engine = NewsEngine(ticker)
    news_data = news_engine.check_acquisition_status()
    print(f"[OK] News Status: {news_data['status']}")

    # 3. Format Message
    print("Formatting Message...")
    message = format_message(ticker, data, news_data)
    
    print("\n" + "="*30)
    print("FINAL OUTPUT PREVIEW:")
    print("="*30)
    print(message)
    print("="*30)

if __name__ == "__main__":
    # Test with TPIA as requested in prompt, or BBCA/BBRI as common ones
    test_simulation("TPIA")
