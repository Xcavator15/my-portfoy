import os
import sys
import time
import random
import subprocess
import webbrowser
import pyttsx3
import speech_recognition as sr
from flask import Flask, render_template, request, Response, jsonify
from google import genai
from google.genai import types

app = Flask(__name__)

# --- GÜVENLİK NOTU: Buraya kendi yeni Gemini API anahtarını yazmalısın ---
API_KEY = "BURAYA_YENI_API_ANAHTARINI_YAZ"
client = genai.Client(api_key=API_KEY)

# --- SES MOTORU (J.A.R.V.İ.S. İÇİN) ---
engine = pyttsx3.init()
voices = engine.getProperty("voices")
for voice in voices:
    if "turkish" in voice.name.lower() or "tr" in voice.id.lower():
        engine.setProperty("voice", voice.id)
        break
engine.setProperty("rate", 150)

def konus(metin):
    print(f"🤖 Asistan: {metin}")
    engine.say(metin)
    engine.runAndWait()

# ==========================================
# OTOMATİK "PORTFÖYE DÖN" BUTONU EKLEYİCİ
# ==========================================

@app.after_request
def geri_don_butonu_ekle(response):
    # Ana sayfa (portföy) hariç tüm HTML sayfalarına sol üst köşeye buton ekler
    if response.content_type.startswith("text/html") and request.path != "/":
        geri_butonu_html = """
        <a href="/" style="
            position: fixed;
            top: 15px;
            left: 15px;
            z-index: 999999;
            background-color: rgba(15, 23, 42, 0.85);
            color: #38bdf8;
            border: 2px solid #38bdf8;
            padding: 8px 16px;
            border-radius: 30px;
            text-decoration: none;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            font-size: 14px;
            font-weight: bold;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.4);
            backdrop-filter: blur(5px);
            transition: all 0.2s ease;
        " 
        onmouseover="this.style.backgroundColor='#38bdf8'; this.style.color='#0f172a';" 
        onmouseout="this.style.backgroundColor='rgba(15, 23, 42, 0.85)'; this.style.color='#38bdf8';">
            ⬅ Portföye Dön
        </a>
        """
        html_icerik = response.get_data(as_text=True)
        if "</body>" in html_icerik:
            html_icerik = html_icerik.replace("</body>", geri_butonu_html + "</body>")
            response.set_data(html_icerik)
    return response

# ==========================================
# 1. SAYFA YÖNLENDİRMELERİ (PORTFÖY & PROJELER)
# ==========================================

@app.route('/')
def ana_sayfa():
    return render_template('portfoy.html')

@app.route('/jarvis')
def jarvis_sayfasi():
    return render_template('index.html')

@app.route('/yapay-zeka')
def gemini_sayfasi():
    return render_template('gemini.html')

@app.route('/futbol')
def futbol_sayfasi():
    return render_template('futball.html')

@app.route('/minecraft')
def minecraft_sayfasi():
    return render_template('minecraft.html')

@app.route('/kantinci')
def kantinci_sayfasi():
    return render_template('super_kantinci.html')

@app.route('/piyano')
def piyano_sayfasi():
    return render_template('piano.html')

# ==========================================
# 2. HIZLI YAPAY ZEKA ARKA PLANI (/sor)
# ==========================================

@app.route("/sor", methods=["POST"])
def soru_sor():
    kullanici_mesaji = request.json.get("mesaj")
    if not kullanici_mesaji:
        return Response("Lütfen bir soru yazın.", mimetype="text/plain")

    def cevap_uret():
        try:
            response = client.models.generate_content_stream(
                model="gemini-2.5-flash",
                contents=kullanici_mesaji,
                config=types.GenerateContentConfig(
                    thinking_config=types.ThinkingConfig(thinking_budget=0)
                )
            )
            for chunk in response:
                if chunk.text:
                    yield chunk.text
        except Exception as e:
            yield f"Bir hata oluştu: {str(e)}"

    return Response(cevap_uret(), mimetype="text/plain")

# ==========================================
# 3. J.A.R.V.İ.S. SESLİ ASİSTAN ARKA PLANI (/dinle)
# ==========================================

def komutlari_isle(komut):
    komut = komut.lower()
    if "paint aç" in komut:
        konus("Paint uygulamasını açıyorum.")
        if sys.platform == "win32": subprocess.Popen("mspaint.exe")
        else: webbrowser.open("https://jspaint.app")
        return "Paint açıldı."
    elif "spotify aç" in komut or "müzik aç" in komut:
        konus("Spotify açılıyor.")
        webbrowser.open("https://spotify.com")
        return "Spotify açıldı."
    elif "youtube aç" in komut:
        konus("YouTube'u açıyorum.")
        webbrowser.open("https://youtube.com")
        return "YouTube açıldı."
    elif "saat kaç" in komut:
        su_an = time.strftime("%H:%M")
        konus(f"Şu anda saat {su_an}")
        return f"Saat: {su_an}"
    else:
        konus("Bu komutu anlayamadım, lütfen tekrar eder misiniz?")
        return "Komut anlaşılamadı."

@app.route('/dinle', methods=['POST'])
def asistan_dinle():
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        try:
            audio = recognizer.listen(source, timeout=4, phrase_time_limit=4)
            komut = recognizer.recognize_google(audio, language="tr-TR")
            islem_sonucu = komutlari_isle(komut)
            return jsonify({"status": "success", "soylenen": komut, "cevap": islem_sonucu})
        except sr.WaitTimeoutError:
            return jsonify({"status": "error", "message": "Zaman aşımı, ses duyulmadı."})
        except sr.UnknownValueError:
            konus("Ne söylediğinizi tam olarak duyamadım.")
            return jsonify({"status": "error", "message": "Ses anlaşılamadı."})
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)