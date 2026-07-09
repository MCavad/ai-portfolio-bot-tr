import telebot
import subprocess
import json
import os

# --- GÜVENLİK AYARLARI ---
# API Token'ı direkt buraya yazmıyoruz. İşletim sistemi değişkenlerinden (veya .env) güvenle çekiyoruz!
API_TOKEN = os.getenv('TELEGRAM_API_TOKEN', 'YOUR_TELEGRAM_API_TOKEN_HERE')
bot = telebot.TeleBot(API_TOKEN)

@bot.message_handler(func=lambda message: True)
def handle_message(message):
    try:
        butce = message.text.strip()
        
        # Bütçenin sayı olup olmadığını kontrol et
        if not butce.replace('.', '', 1).isdigit():
            bot.reply_to(message, "⚠️ Lütfen sadece bir bütçe rakamı girin (Örn: 7000)")
            return

        bot.reply_to(message, f"🔄 ${butce} bütçe için yapay zeka analizi başlatıldı, lütfen bekleyin...\n(Bu işlem yaklaşık 30-40 saniye sürebilir ☕)")
        
        # main.py yerine senin klasöründeki asıl motor olan 'analysis_engine.py' dosyasını tetikliyoruz
        result = subprocess.run(['python', 'analysis_engine.py', butce], capture_output=True, text=True)
        
        if result.returncode == 0:
            # Analiz sonucunda oluşan JSON dosyasını okuyoruz
            try:
                with open('analiz_sonucu.json', 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                portfolio = data.get('portfolio', [])
                summary = data.get('summary', {})
                
                # Kullanıcıya gidecek ŞIK mesajı HTML formatında hazırlıyoruz
                msg = f"🏆 <b>DEEPSEEK ONAYLI PORTFÖY</b> 🏆\n\n"
                msg += f"💵 <b>Belirlenen Bütçe:</b> ${summary.get('budget', butce)}\n"
                msg += f"📊 <b>Kullanılan Strateji:</b> {summary.get('strategy', 'AI Filtreli')}\n\n"
                
                msg += "📦 <b>ALINACAK HİSSELER:</b>\n"
                for item in portfolio:
                    msg += f"🔹 <b>{item['Symbol']}</b>: {item['Shares']} Adet (Birim: ${item['Price ($)']}) ➡️ <b>Tutar: ${item['Actual ($)']}</b>\n"
                
                msg += f"\n💰 <b>Toplam Harcanan:</b> ${summary.get('spent', 0)}\n"
                msg += f"🏦 <b>Kalan Nakit:</b> ${round(summary.get('leftover', 0), 2)}\n"
                
                bot.send_message(message.chat.id, msg, parse_mode='HTML')
                
                # Varsa grafiği gönderiyoruz
                if os.path.exists('analiz_grafigi.png'):
                    with open('analiz_grafigi.png', 'rb') as photo:
                        bot.send_photo(message.chat.id, photo)
                else:
                    bot.send_message(message.chat.id, "⚠️ Grafik dosyası oluşturulamadı.")
                    
            except Exception as e:
                bot.send_message(message.chat.id, f"⚠️ Sonuçlar okunurken bir hata oluştu: {e}")

        else:
            bot.send_message(message.chat.id, f"❌ Analiz motoru çöktü:\n{result.stderr}")
            
    except Exception as e:
        bot.send_message(message.chat.id, f"💥 Sistem Hatası: {str(e)}")

print("Bot şu an Telegram'ı dinliyor... Güvenli mod devrede!")
bot.infinity_polling()