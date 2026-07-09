import oracledb
import os

# --- AYARLAR ---
# Şifreleri ve IP adresini sistem değişkenlerinden güvenle çekiyoruz!
db_config = {
    "user": os.getenv("DB_USER", "SYSTEM"),
    "password": os.getenv("DB_PASSWORD", "YOUR_PASSWORD"),
    "dsn": os.getenv("DB_DSN", "YOUR_DB_IP:1521/FREE")
}

try:
    conn = oracledb.connect(**db_config)
    cursor = conn.cursor()

    print("--- VERİTABANI RAPORU ---")
    
    # 1. Toplam kaç satır var?
    cursor.execute("SELECT COUNT(*) FROM StockPrices")
    total_rows = cursor.fetchone()[0]
    print(f"💰 Toplam Veri Satırı: {total_rows:,} (Milyonlarca olmalı)")

    # 2. Kaç farklı şirket var?
    cursor.execute("SELECT COUNT(DISTINCT symbol) FROM StockPrices")
    total_companies = cursor.fetchone()[0]
    print(f"🏢 Şirket Sayısı: {total_companies} (500 civarı olmalı)")

    # 3. En eski ve en yeni tarih ne?
    cursor.execute("SELECT MIN(trade_date), MAX(trade_date) FROM StockPrices")
    dates = cursor.fetchone()
    print(f"📅 Tarih Aralığı: {dates[0]} ile {dates[1]} arası")

    print("-" * 30)
    print("Durum: SİSTEM HAZIR 🚀")

    cursor.close()
    conn.close()

except Exception as e:
    print(f"Hata: {e}")