/*
    PROJE: Borsa Analiz ve Otomasyon Sistemi
    DOSYA: db_setup.sql
    TANIM: Veritabanı başlangıç kurulum şeması (Schema Initialization).
    
    NOT: Bu dosya proje ilk ayağa kaldırılırken 1 kere çalıştırılır.
*/

-- Eğer varsa eski tabloyu temizle (Dikkat: Veri kaybı olur!)
-- DROP TABLE StockPrices PURGE; 

-- Ana Tabloyu Oluştur
CREATE TABLE StockPrices (
    trade_date DATE NOT NULL,      -- İşlem Tarihi
    symbol VARCHAR2(10) NOT NULL,  -- Hisse Sembolü (AAPL, TSLA vb.)
    open_price NUMBER,             -- Açılış
    high_price NUMBER,             -- En Yüksek
    low_price NUMBER,              -- En Düşük
    close_price NUMBER,            -- Kapanış
    adj_close_price NUMBER,        -- Düzeltilmiş Kapanış (Analiz için kritik)
    volume NUMBER,                 -- Hacim
    
    -- Birincil Anahtar benzeri kısıtlama (Aynı gün aynı hisse 2 kere girilemez)
    CONSTRAINT pk_stock_prices PRIMARY KEY (trade_date, symbol)
);

-- Sorgu Hızlandırma İndeksleri
CREATE INDEX idx_symbol ON StockPrices(symbol);
CREATE INDEX idx_date ON StockPrices(trade_date);

/*
    KURULUM TALİMATI:
    1. Bu SQL scriptini Oracle SQL Developer veya SQLPlus ile çalıştırın.
    2. Ardından 'data_loader.py' ile veri akışını başlatın.
*/