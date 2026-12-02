# 🎯 Bilgi Yarışması — TCP Tabanlı Çok Oyunculu & Yapay Zeka Destekli Masaüstü Uygulaması

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PyQt6](https://img.shields.io/badge/GUI-PyQt6-41CD52?style=for-the-badge&logo=qt&logoColor=white)
![TCP/IP](https://img.shields.io/badge/Network-Pure%20TCP%20Sockets-0EA5E9?style=for-the-badge)
![AI Powered](https://img.shields.io/badge/AI-Gemini%20%7C%20OpenAI%20%7C%20Pollinations-8B5CF6?style=for-the-badge)
![Architecture](https://img.shields.io/badge/Architecture-Authoritative%20Client--Server-F59E0B?style=for-the-badge)

**Bilgi Yarışması**, hiçbir harici oyun veya ağ çatısı kullanmadan doğrudan **saf TCP soketleri (`socket`)** ve **çoklu iş parçacığı (`threading`)** üzerine inşa edilmiş, **yapay zeka destekli dinamik soru üretimine** ve modern **PyQt6** masaüstü arayüzüne sahip gerçek zamanlı, çok oyunculu bir bilgi yarışması uygulamasıdır.

Aynı yerel ağ (LAN) veya tek bilgisayar (`localhost`) üzerinden birden fazla oyuncunun eşzamanlı yarışmasına olanak tanır; oyun durumunu, süre yönetimini, puanlamayı ve joker mekaniklerini **merkezi yetkili sunucu (authoritative server)** mimarisiyle yönetir.

---

## ✨ Öne Çıkan Özellikler

### 🌐 Ağ Mimarisi ve Eşzamanlılık
- **Saf TCP İletişimi (`AF_INET`, `SOCK_STREAM`):** Uygulama katmanında özel **NDJSON (Newline-Delimited JSON)** çerçeveleme (framing) ile TCP bayt akışındaki paket birleşme ve bölünme sorunlarını güvenilir biçimde çözer.
- **Merkezi Yetkili Sunucu (Authoritative Server):** Oyuncu kimlikleri gönderilen mesaj gövdesinden değil, doğrudan sunucudaki `socket -> username` eşleştirmesinden doğrulanır. Süre, doğru cevap, mükerrer yanıt engelleme ve puanlama tamamen sunucu tarafında kontrol edilir.
- **Çoklu İş Parçacığı ve Thread Güvenliği:** Her istemci için bağımsız daemon thread, paylaşılan durumlar için `threading.RLock`, erken tur bitişi için `threading.Event` ve arayüz güncellemeleri için PyQt6 **Signal/Slot** mekanizması kullanılır.
- **Hata ve Kopma Toleransı:** Yarışma sırasında bağlantısı kesilen oyuncular diğer oyuncuları veya sunucuyu kilitlemez; `"Ayrıldı"` olarak işaretlenir ve kalan aktif oyuncularla oyun kesintisiz devam eder.

### 🤖 4 Katmanlı Yapay Zeka Soru Üretim Hattı
Her yarışma başlangıcında veya sunucu panelinden tek tıkla **10 adet özgün soru** otomatik olarak üretilir. Kesintisiz çalışması için 4 kademeli yedekleme (fallback) mimarisi bulunur:
1. **Google Gemini (`gemini-2.5-flash`) / OpenAI (`gpt-4o-mini`) API:** Kullanıcı kendi API anahtarını (arayüz ayarlarından veya ortam değişkenlerinden) tanımladığında devreye girer.
2. **Ücretsiz Canlı LLM (Pollinations AI):** API anahtarı olmadan doğrudan sıfırdan Türkçe çoktan seçmeli sorular üretir.
3. **OpenTDB + Otomatik Türkçe Çeviri:** Canlı LLM erişilemezse zorluk seviyesine uygun soruları çekip Türkçeye çevirir.
4. **Çevrimdışı Doğrulanmış Soru Havuzu:** İnternet bağlantısı olmasa dahi zorluk seviyelerine göre ayrılmış yerel havuzdan oyun başlatılabilir.

- **Özelleştirilebilir Parametreler:** Konu alanları ve 4 zorluk seviyesi (`Kolay`, `Orta`, `Zor`, `Çok Zor`).
- **Tekrar Engelleme ve Şık Karıştırma:** Son 250 soru `soru_gecmisi.json` dosyasında tutularak aynı soruların tekrar edilmesi engellenir; şıklar her seferinde rastgele karıştırılır.

### 🎮 Oyun Mekanikleri ve Modern PyQt6 Arayüzü
- **Özel Çizimli (Custom-Painted) Bileşenler:** Altıgen soru ve şık kutuları (`HexQuestionBox`, `HexOptionButton`), neon dairesel geri sayım sayacı (`NeonTimerWidget`) ve anlık bildirim bantları (`ToastBanner`).
- **%50:50 Joker Sistemi:** Sunucu onaylı `USE_JOKER` protokolü ile iki yanlış şık anında elenir.
- **Erken Tur Bitişi:** 20 saniyelik süre dolmadan tüm aktif oyuncular cevap verdiğinde sunucu beklemeden turu sonlandırır.
- **Canlı ve Kalıcı Liderlik Tablosu:** Yarışma boyunca anlık sıralama, eşit puanlılarda paylaşımlı sıra numarası ve oyun sonunda `leaderboard.json` üzerinde kalıcı **Top 10** kaydı.
- **Kapsamlı Sunucu Yönetim Paneli:** Bağlı oyuncu sayısı, açık port, çalışma süresi (uptime), canlı oyuncu/cevap durumları, AI soru önizleme ve gerçek zamanlı olay günlüğü (log) ekranı.

---

## 🏗️ Sistem Mimarisi

```mermaid
flowchart LR
    subgraph Clients["İstemciler (PyQt6)"]
        C1["İstemci 1\n(QuizNetworkClient)"]
        C2["İstemci 2\n(QuizNetworkClient)"]
        C3["İstemci N\n(QuizNetworkClient)"]
    end

    subgraph Server["Yetkili Sunucu (server.py)"]
        ACC["_accept_loop\n(TCP Listener)"]
        HC["_handle_client\n(Thread per Client)"]
        GL["_game_loop\n(Süre & Puanlama)"]
        UI["Sunucu Paneli\n(PyQt6 Signals)"]
    end

    subgraph Services["Soru & Veri Katmanı"]
        AI["ai_questions.py\n(4 Katmanlı AI Pipeline)"]
        LB["leaderboard_store.py\n(leaderboard.json)"]
        HIST["sorular.json &\nsoru_gecmisi.json"]
    end

    C1 <-->|"TCP / NDJSON"| HC
    C2 <-->|"TCP / NDJSON"| HC
    C3 <-->|"TCP / NDJSON"| HC
    ACC --> HC
    HC <--> GL
    GL --> UI
    GL --> AI
    AI --> HIST
    GL --> LB
```

---

## 📡 TCP İletişim Protokolü

İstemci ve sunucu arasındaki tüm iletişim, UTF-8 kodlamalı ve satır sonu karakteri (`\n`) ile ayrılmış JSON nesneleri (**NDJSON**) üzerinden yürütülür.

### İstemciden Sunucuya (Client → Server)
| Mesaj Tipi | Örnek Yük (Payload) | Açıklama |
| :--- | :--- | :--- |
| `JOIN` | `{"type": "JOIN", "username": "Ali"}` | Lobiye katılım isteği (1-24 karakter, benzersiz ad). |
| `ANSWER` | `{"type": "ANSWER", "question_id": 3, "option": "B"}` | Aktif soru için cevap gönderimi (kullanıcı adı soketten doğrulanır). |
| `USE_JOKER` | `{"type": "USE_JOKER", "joker": "50:50", "question_id": 3}` | İki yanlış şıkkın elenmesi için joker talebi. |
| `GET_LEADERBOARD` | `{"type": "GET_LEADERBOARD"}` | Kalıcı Top 10 liderlik tablosunu ister. |

### Sunucudan İstemciye (Server → Client)
| Mesaj Tipi | Açıklama |
| :--- | :--- |
| `JOIN_OK` / `JOIN_ERROR` | Katılım onayı (Top 10 verisiyle) veya reddetme gerekçesi (aynı ad, yarışma başlamış vb.). |
| `PLAYER_LIST` | Lobi ve oyun sırasında güncel oyuncu listesi ile durum yayınları. |
| `QUESTION` | Soru metni, A–D şıkları, süre (`20 sn`) ve güncel puan tablosu. |
| `JOKER_RESULT` | %50 jokeri sonucunda elenen 2 yanlış şık bilgisi. |
| `ANSWER_ACK` | Cevabın kabul/ret durumunu bildiren anlık onay mesajı. |
| `ROUND_RESULT` | Doğru şık, kazanılan puan (`+100`), tur bitiş sebebi ve güncel sıralama. |
| `GAME_OVER` | Yarışma sonu özeti, paylaşımlı nihai sıralama ve güncellenmiş Top 10. |
| `LEADERBOARD` | `GET_LEADERBOARD` isteğine dönen kalıcı Top 10 listesi. |

---

## 📂 Proje Yapısı

```text
bilgi-yarismasi/
├── server.py                      # Yetkili TCP sunucusu ve PyQt6 sunucu yönetim paneli
├── client.py                      # İstemci uygulama giriş noktası
├── ai_questions.py                # 4 katmanlı yapay zeka soru üretim ve doğrulama motoru
├── leaderboard_store.py           # Kalıcı Top 10 liderlik tablosu yönetimi
├── requirements.txt               # Python bağımlılıkları
├── client_app/
│   ├── main_window.py             # Ekranlar ve ağ katmanı arasındaki orkestratör
│   ├── network.py                 # Thread-safe TCP/NDJSON istemci modülü (Qt Signals)
│   ├── theme.py                   # Koyu neon tema stil şablonu (QSS)
│   ├── widgets.py                 # Özel PyQt6 bileşenleri (HexQuestionBox, HexOptionButton, NeonTimerWidget)
│   └── screens/
│       ├── menu_screen.py         # Ana menü ve sunucuya bağlantı ekranı
│       ├── lobby_screen.py        # Bekleme odası (canlı oyuncu listesi)
│       ├── quiz_screen.py         # Soru, geri sayım, joker ve canlı puan tablosu ekranı
│       ├── result_screen.py       # Yarışma sonu sıralama ve istatistik ekranı
│       ├── leaderboard_screen.py  # Kalıcı Top 10 liderlik tablosu ekranı
│       └── settings_dialog.py     # Konu, zorluk ve AI API anahtarı ayar penceresi
├── sorular.json                   # Son üretilen/aktif soru seti
├── soru_gecmisi.json              # Tekrarı önlemek için sorulmuş soru geçmişi
├── leaderboard.json               # Kalıcı Top 10 skor kayıtları
└── ai_config.json                 # Konu ve zorluk yapılandırması
```

---

## 🚀 Kurulum ve Çalıştırma

### Gereksinimler
- **Python 3.10+**
- **PyQt6** ve **requests**

### 1. Depoyu Klonlayın ve Bağımlılıkları Kurun
```bash
git clone https://github.com/Muhammet-dg/bilgi-yarismasi.git
cd bilgi-yarismasi

# (Önerilen) Sanal ortam oluşturun
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

# Bağımlılıkları yükleyin
pip install PyQt6 requests
```

### 2. Sunucuyu Başlatın
```bash
python server.py
```
- Sol menüden port numarasını (varsayılan `5000`) belirleyip **Sunucuyu Başlat** butonuna tıklayın.
- Alt durum çubuğunda görünen **Yerel IP** adresi üzerinden aynı ağdaki diğer cihazlar bağlanabilir.

### 3. İstemcileri Başlatın
Aynı bilgisayarda veya aynı yerel ağdaki (LAN) başka bilgisayarlarda bir veya birden fazla istemci açın:
```bash
python client.py
```
- **Sunucu IP** (aynı bilgisayar için `127.0.0.1`, LAN için sunucunun yerel IP'si), **Port** (`5000`) ve **Kullanıcı Adı** bilgilerini girerek lobiye katılın.
- Oyuncular hazır olduğunda sunucu panelinden **Yarışmayı Başlat** butonuna basın.

### 4. (İsteğe Bağlı) Gemini veya OpenAI API Anahtarı Tanımlama
Uygulama API anahtarı olmadan da ücretsiz canlı LLM ve yedek havuzlarla çalışır. Daha hızlı ve özelleştirilmiş soru üretimi için uygulama içindeki **Ayarlar / AI** penceresinden veya ortam değişkenleri aracılığıyla API anahtarı tanımlayabilirsiniz:
```bash
# Windows (PowerShell)
$env:GEMINI_API_KEY="your_api_key_here"
# veya
$env:OPENAI_API_KEY="your_api_key_here"
```

---

## 📸 Ekran Görüntüleri

> *(Öneri: Uygulamadan alacağınız ekran görüntülerini `docs/screenshots/` klasörüne ekleyerek aşağıdaki alanları güncelleyebilirsiniz.)*

| Sunucu Yönetim Paneli | Yarışma Ekranı (PyQt6) |
| :---: | :---: |
| `<!-- ![Sunucu Paneli](docs/screenshots/server.png) -->` | `<!-- ![Yarışma Ekranı](docs/screenshots/quiz.png) -->` |

---

## 🛠️ Teknik Vurgular

- **TCP Bayt Akışı Yönetimi:** Tek `recv()` çağrısında gelebilecek parçalı veya birleşik paketler, bağlantı başına ayrılmış bayt tamponu (`buffer`) ve `\n` ayırıcısı ile kayıpsız ayrıştırılır.
- **UI Thread Güvenliği:** Arka plan soket iş parçacıkları arayüz bileşenlerine doğrudan dokunmaz; tüm durum değişiklikleri PyQt6 `pyqtSignal` üzerinden ana GUI döngüsüne aktarılır.
- **Yarış Durumu (Race Condition) Koruması:** Oyuncu sözlüğü, aktif soket haritası ve tur cevapları `threading.RLock` ile senkronize edilir.
- **Modüler İstemci Mimarisi:** Ağ katmanı (`network.py`), tema (`theme.py`), özel widget'lar (`widgets.py`) ve ekranlar (`screens/`) birbirinden ayrıştırılarak sürdürülebilir bir yapı kurulmuştur.

---

## 📄 Lisans

Bu proje eğitim ve portföy amaçlı geliştirilmiştir. İhtiyacınıza göre MIT Lisansı ekleyerek paylaşabilirsiniz.
