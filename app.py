from flask import Flask, jsonify
from flask_cors import CORS
import yfinance as yf
import pandas as pd
from google import genai
import os # NEW: Environment variables read karne ke liye

app = Flask(__name__)
CORS(app) 

# NEW: Ab key code mein nahi hai, system se aayegi
API_KEY = os.getenv("GEMINI_API_KEY") 
client = genai.Client(api_key=API_KEY)

# ... (baqi sara code wese hi rahega)

@app.route('/api/market-data', methods=['GET'])
def get_market_data():
    try:
        # 1. Fetch Live Data
        tickers = ['AAPL', 'MSFT', 'TSLA']
        data = yf.download(tickers, period="5d", interval="1h", group_by='ticker')
        
        live_stats = []
        history_data = {} # Chart.js ke liye historical data
        
        for ticker in tickers:
            stock_data = data[ticker].dropna()
            if len(stock_data) >= 2:
                # Latest prices aur percentage change
                latest_price = float(stock_data['Close'].iloc[-1])
                previous_price = float(stock_data['Close'].iloc[-2])
                pct_change = ((latest_price - previous_price) / previous_price) * 100
                
                live_stats.append({
                    'Stock': ticker,
                    'LatestPrice': round(latest_price, 2),
                    'HourlyChange': round(pct_change, 2)
                })
                
                # Pichle 15 records uthana charts ke liye
                timestamps = stock_data.index[-15:].strftime('%m-%d %H:%M').tolist()
                prices = stock_data['Close'][-15:].round(2).tolist()
                history_data[ticker] = {'labels': timestamps, 'prices': prices}
        
        # 2. Prepare Data for AI summary using Pandas
        df_live = pd.DataFrame(live_stats)
        market_data_str = df_live.to_string(index=False)

        prompt = f"""
        You are an expert Financial Analyst. Review this real-time stock data:
        {market_data_str}
        Provide a 2 to 3 sentence executive summary of the current market health.
        """

        # 3. Get AI Summary (Using the 2.5-flash model we tested)
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt
        )

        # 4. Return complete JSON to the Frontend
        return jsonify({
            "status": "success",
            "market_data": live_stats,
            "history_data": history_data, 
            "ai_summary": response.text
        })

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

if __name__ == '__main__':
    app.run(debug=True, port=5000)