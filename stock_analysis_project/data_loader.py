import oracledb
import yfinance as yf
import pandas as pd
import requests
import io
from datetime import datetime, timedelta
import time
import os

# --- AYARLAR ---
db_config = {
    "user": os.getenv("DB_USER", "SYSTEM"),
    "password": os.getenv("DB_PASSWORD", "YOUR_PASSWORD"),
    "dsn": os.getenv("DB_DSN", "YOUR_DB_IP:1521/FREE")
}

def get_db_connection():
    return oracledb.connect(**db_config)

def get_sp500_tickers():
    print("[SİSTEM] Güncel liste kontrol ediliyor...")
    try:
        url = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        response = requests.get(url, headers=headers)
        df = pd.read_html(io.StringIO(response.text))[0]
        tickers = df['Symbol'].tolist()
        tickers = [t.replace('.', '-') for t in tickers]
        return tickers
    except Exception as e:
        print(f"[HATA] Liste alınamadı: {e}")
        return []

try:
    print("=" * 60)
    print("[START] GÜNLÜK GÜNCELLEME MODU (Mevcut Veriye Dokunulmaz)")
    
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT 1 FROM StockPrices FETCH FIRST 1 ROWS ONLY")
    except oracledb.DatabaseError:
        print("[UYARI] Tablo yok! Lütfen önce kurulum yapın.")
        exit()

    symbols = get_sp500_tickers()
    print(f"[BİLGİ] {len(symbols)} şirket taranacak...")

    updated_count = 0

    for symbol in symbols:
        cursor.execute("SELECT MAX(trade_date) FROM StockPrices WHERE symbol = :1", (symbol,))
        last_date = cursor.fetchone()[0]

        start_date = datetime(2000, 1, 1)
        if last_date:
            start_date = last_date + timedelta(days=1)
        
        today = datetime.now()

        if start_date.date() >= today.date():
            continue 

        print(f"📥 {symbol} güncelleniyor ({start_date.date()} -> Bugün)...")

        try:
            df = yf.download(symbol, start=start_date, end=today, progress=False, auto_adjust=False)
            
            if len(df) > 0:
                data_batch = []
                for index, row in df.iterrows():
                    d_str = index.strftime('%Y-%m-%d')
                    try:
                        vals = [
                            float(row[col].iloc[0]) if hasattr(row[col], 'iloc') else float(row[col])
                            for col in ['Open', 'High', 'Low', 'Close', 'Adj Close', 'Volume']
                        ]
                        data_batch.append((d_str, symbol, *vals))
                    except:
                        continue
                
                if data_batch:
                    sql = """INSERT INTO StockPrices VALUES (TO_DATE(:1, 'YYYY-MM-DD'), :2, :3, :4, :5, :6, :7, :8)"""
                    cursor.executemany(sql, data_batch)
                    conn.commit()
                    updated_count += 1
        except:
            continue

    print("-" * 60)
    if updated_count == 0:
        print("✅ Her şey zaten güncel. Yeni veri yok.")
    else:
        print(f"✅ {updated_count} şirketin verisi güncellendi.")

    cursor.close()
    conn.close()

except Exception as e:
    print(f"[HATA] : {e}")