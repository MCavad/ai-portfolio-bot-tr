import oracledb
import pandas as pd
import pandas_ta as ta
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.lines
import seaborn as sns
from datetime import datetime
import json
import warnings
import sys
import numpy as np
from openai import OpenAI
import yfinance as yf
import os

# Gereksiz uyarıları kapat
warnings.filterwarnings("ignore")

# --- KULLANICI AYARLARI ---
if len(sys.argv) > 1:
    try:
        USER_BUDGET = float(sys.argv[1])
    except ValueError:
        USER_BUDGET = 5000
else:
    USER_BUDGET = 5000

# API Anahtarı ve DB şifreleri .env veya sistem değişkenlerinden güvenle çekilir
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "YOUR_OPENROUTER_API_KEY")

# --- VERİTABANI AYARLARI ---
db_config = {
    "user": os.getenv("DB_USER", "SYSTEM"),
    "password": os.getenv("DB_PASSWORD", "YOUR_PASSWORD"),
    "dsn": os.getenv("DB_DSN", "YOUR_DB_IP:1521/FREE") 
}

def get_data():
    """Oracle'dan son 1 yılın verisini çeker"""
    print("🔌 Veritabanına bağlanılıyor...")
    try:
        conn = oracledb.connect(**db_config)
        sql = """
            SELECT trade_date, symbol, adj_close_price
            FROM StockPrices
            WHERE trade_date >= SYSDATE - 365
            ORDER BY trade_date ASC
        """
        print("📥 Veriler indiriliyor (Bu işlem biraz sürebilir)...")
        df = pd.read_sql(sql, conn)
        conn.close()
        df['TRADE_DATE'] = pd.to_datetime(df['TRADE_DATE'])
        return df
    except Exception as e:
        print(f"❌ Veritabanı Hatası: {e}")
        return pd.DataFrame()

def fetch_latest_news(tickers):
    """Yahoo Finance üzerinden hisselerin en güncel ve güvenilir haber başlıklarını çeker."""
    print("📰 Yahoo Finance'ten son dakika haberleri toplanıyor (Cloudflare riski yok!)...")
    news_report = {}
    for ticker in tickers:
        try:
            stock = yf.Ticker(ticker)
            news = stock.news[:3]
            titles = [n['title'] for n in news if 'title' in n]
            news_report[ticker] = titles if titles else ["Önemli bir haber bulunamadı."]
        except:
            news_report[ticker] = ["Haber çekilemedi."]
    return news_report

def ask_ai_for_filtering(candidates, required_count, scores):
    """
    GERÇEK YAPAY ZEKA SOKETİ - OpenRouter (DeepSeek V4 Flash)
    Haberleri ve hisseleri analiz edip JSON formatında kesin kararlar döner.
    """
    print("🤖 DeepSeek V4 Flash ajanına danışılıyor...")
    
    latest_news = fetch_latest_news(candidates)
    
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=OPENROUTER_API_KEY,
    )

    prompt = f"""
    Sen uzman bir Wall Street analisti ve risk yöneticisisin.
    Aşağıda algoritmik olarak (Sharpe Oranına göre) filtrelenmiş en iyi {len(candidates)} hissenin listesi ve bugünkü son dakika haber başlıkları var:
    
    {json.dumps(latest_news, indent=2, ensure_ascii=False)}

    Görevlerin:
    1. Bu şirketlerin haberlerini makroekonomik riskler açısından değerlendir.
    2. Bu {len(candidates)} hisse arasından portföy için EN GÜVENLİ ve potansiyeli en yüksek {required_count} tanesini SEÇ.
    3. Geriye kalan {len(candidates) - required_count} hisseyi NEDEN REDDETTİĞİNİ (haberlere dayanarak) tek bir cümlelik kısa bir analiz ile açıkla.

    LÜTFEN SADECE AŞAĞIDAKİ GİBİ GEÇERLİ BİR JSON FORMATINDA CEVAP VER. BAŞKA HİÇBİR METİN VEYA AÇIKLAMA YAZMA:
    {{
        "selected_stocks": ["TICKER1", "TICKER2"],
        "rejected_log": [
            {{"Symbol": "TICKER3", "Reason": "Reddedildi. AI Analizi: Haberlerdeki davalar risk yaratıyor."}},
            {{"Symbol": "TICKER4", "Reason": "Reddedildi. AI Analizi: Yeterli pozitif katalizör yok."}}
        ]
    }}
    """

    try:
        response = client.chat.completions.create(
            model="deepseek/deepseek-v4-flash",
            messages=[
                {"role": "system", "content": "Sen sadece ve sadece geçerli bir JSON çıktısı veren bir system modülüsün."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.2
        )

        result_text = response.choices[0].message.content
        result_text = result_text.replace("```json", "").replace("```", "").strip()

        ai_data = json.loads(result_text)
        selected_stocks = ai_data.get("selected_stocks", candidates[:required_count])
        ai_rejection_log = ai_data.get("rejected_log", [])

        print("✅ DeepSeek V4 Flash analizini tamamladı!")
        return selected_stocks, ai_rejection_log

    except Exception as e:
        print(f"❌ Yapay Zeka API Hatası: {e}")
        fallback_selected = candidates[:required_count]
        fallback_rejected = [{"Symbol": s, "Reason": "AI Bağlantı Hatası: Sistem otomatik eleme yaptı."} for s in candidates[required_count:]]
        return fallback_selected, fallback_rejected

def analyze_portfolio(df, budget):
    """Matematik ve AI Destekli Analiz Motoru"""
    print(f"🧮 Analiz Motoru çalışıyor... (Bütçe: ${budget})")

    if df.empty:
        return None, None, None

    if budget < 2000:
        TOP_N = 3
        print(f"💡 Bütçe düşük (${budget}), finalde 3 hisse seçilecek.")
    else:
        TOP_N = 5
        print(f"💡 Bütçe yeterli (${budget}), finalde 5 hisse seçilecek.")

    pivot_df = df.pivot(index='TRADE_DATE', columns='SYMBOL', values='ADJ_CLOSE_PRICE')
    pivot_df = pivot_df.dropna(axis=1, how='any')
    
    last_prices = pivot_df.iloc[-1]
    affordable_stocks = last_prices[last_prices <= budget].index
    pivot_df = pivot_df[affordable_stocks]

    print("🧹 Geniş havuz RSI taraması yapılıyor...")
    rsi_values = {}
    rejected_log = []
    safe_stocks = []
    
    for stock in pivot_df.columns:
        try:
            rsi = ta.rsi(pivot_df[stock], length=14)
            rsi_val = rsi.iloc[-1] if not rsi.empty and pd.notna(rsi.iloc[-1]) else 50
        except:
            rsi_val = 50
            
        rsi_values[stock] = rsi_val
        
        if rsi_val > 70:
            rejected_log.append({"Symbol": stock, "Reason": f"Reddedildi. RSI ({round(rsi_val,1)}) > 70 (Aşırı Şişkin)."})
        else:
            safe_stocks.append(stock)

    pivot_df = pivot_df[safe_stocks]

    print("📈 Sharpe Oranları hesaplanıyor ve Top 15 belirleniyor...")
    daily_returns = pivot_df.pct_change()
    annual_return = daily_returns.mean() * 252
    annual_risk = daily_returns.std() * (252**0.5)
    
    scores = annual_return / annual_risk
    top_15_candidates = scores.nlargest(15).index.tolist()

    final_stocks, ai_rejections = ask_ai_for_filtering(top_15_candidates, TOP_N, scores)
    
    if len(final_stocks) > TOP_N:
        final_stocks = final_stocks[:TOP_N]
    
    rejected_log.extend(ai_rejections)

    selected_scores = scores[final_stocks]
    total_score = selected_scores.sum()

    weights = selected_scores / total_score
    target_allocation = (weights * budget).round(2)
    shares_to_buy = (target_allocation / last_prices[final_stocks]).round(3) # Küsuratlı alım desteği
    actual_spent = (shares_to_buy * last_prices[final_stocks]).round(2)
    leftover_cash = budget - actual_spent.sum()

    results = pd.DataFrame({
        'Symbol': final_stocks,
        'Price ($)': last_prices[final_stocks].round(2),
        'Score': selected_scores.round(2),
        'RSI': [round(rsi_values[s], 2) for s in final_stocks],
        'Target ($)': target_allocation.values,
        'Actual ($)': actual_spent.values,
        'Shares': shares_to_buy.values
    })

    summary = {
        "budget": budget,
        "spent": actual_spent.sum(),
        "leftover": leftover_cash,
        "strategy": "Top 15 Sharpe + DeepSeek AI Filtered",
        "final_count": len(final_stocks)
    }

    return results, summary, rejected_log

def draw_chart(results, summary):
    """Telegram için Grafik Çizer"""
    print("🎨 Ressam grafik çiziyor...")

    plt.figure(figsize=(14, 8))
    sns.set_style("whitegrid")

    colors = []
    for rsi in results['RSI']:
        if rsi < 30: colors.append('#3498db') 
        else: colors.append('#2ecc71') 

    bars = plt.bar(results['Symbol'], results['Actual ($)'], color=colors)

    plt.title(f"DeepSeek AI Onaylı Portföy (${summary['budget']} Bütçe)", fontsize=18, fontweight='bold')
    plt.xlabel("Hisse Sembolü", fontsize=12)
    plt.ylabel("Yatırılan Tutar ($)", fontsize=12)

    y_max = results['Actual ($)'].max()
    plt.ylim(0, y_max * 1.25)

    for bar, share, rsi, price in zip(bars, results['Shares'], results['RSI'], results['Price ($)']):
        yval = bar.get_height()
        if share > 0:
            label = f"{share} Adet\n(${price})\nRSI: {rsi}"
            font_color = 'black'
        else:
            label = "Yetersiz\nBakiye"
            font_color = 'red'

        plt.text(bar.get_x() + bar.get_width()/2, yval + (y_max * 0.02),
                 label, ha='center', va='bottom', fontsize=11, fontweight='bold', color=font_color)

    green_patch = mpatches.Patch(color='#2ecc71', label='RSI 30-70 (Güvenli Havuz)')
    blue_patch = mpatches.Patch(color='#3498db', label='RSI < 30 (Aşırı Satım / Fırsat)')
    info_text = matplotlib.lines.Line2D([], [], color='none',
                         label=f"HARCANAN: ${round(summary['spent'], 2)}\nKALAN NAKİT: ${round(summary['leftover'], 2)}")

    plt.legend(handles=[green_patch, blue_patch, info_text], loc='upper right', fontsize=10, frameon=True, shadow=True)

    plt.tight_layout()
    filename = "analiz_grafigi.png"
    plt.savefig(filename, dpi=100)
    plt.close()
    print(f"✅ Grafik kaydedildi: {filename}")

if __name__ == "__main__":
    start_time = datetime.now()

    df = get_data()
    final_table, summary_info, rejected_list = analyze_portfolio(df, USER_BUDGET)

    if final_table is not None:
        draw_chart(final_table, summary_info)

        json_data = {
            "portfolio": final_table.to_dict(orient='records'),
            "rejected_stocks": rejected_list, 
            "summary": summary_info
        }

        with open("analiz_sonucu.json", "w", encoding="utf-8") as f:
            json.dump(json_data, f, indent=4, ensure_ascii=False)

    print(f"\n⏱️ İşlem Süresi: {datetime.now() - start_time}")