# DFC: Dark Fight Championship — Iron Corner (v6.1)

> **Sen yumruk atmazsın — sen KOÇSUN!** Kendi dövüşçünün boyunu, kas-yağ dengesini, 6 dövüş sanatı gelişim ağını, kamp bütçesini ve maç içi köşe taktiklerini yönet; otonom yapay zekâ dövüşçünü 3D Oktagon kafesinde şampiyonluğa taşı!

![DFC 3D Oktagon Sinematik Önizleme](docs/media/dfc_intro_clash.gif)

**[720p EEVEE 3D Oktagon Sinematik Videosunu İzle / İndir (`dfc_intro_clash.mp4`)](client/public/media/dfc_intro_clash.mp4)**

---

## Oyunun Hikayesi & Oynanış Derinliği

**DFC (Dark Fight Championship)** klasik tuşa basıp kombo ezberlediğin bir dövüş oyunu değil; **otonom bir MMA dövüşçüsü ve stratejik köşe koçluğu simülasyonudur.** Kafese giren dövüşçün açtığın becerilere, kondisyonuna, fiziksel oranlarına ve senin köşeden verdiğin canlı taktiklere göre karar verir.

### Temel Oyun Mekanikleri
- **Otonom Koçluk Rolü:** Dövüşçün ayakta vuruş, klinç, takedown ve yer boğuşması kararlarını kendi yapay zekâsıyla verir. Sen maçtan önce onu hazırlar, raund sırasında **Köşe Taktiklerini** (`Dengeli Merkez`, `Nakavt Baskısı!`, `Bacakları Doğra!`, `Kafes & Mindere Al!`, `Kapan & Kontra!`) ve **Efor Yoğunluğunu** (`Ekonomik`, `Normal`, `Ekstra Efor!`) yönetirsin.
- **Boy, Orantılı Kilo & Kas-Kardiyo Biyomekaniği:** Seçtiğin boy (`cm`), başlangıç kilonu ve kulaç uzunluğunu (**Reach**) orantılı belirler. Ağırlık basmak vuruş ve güreş gücünü artırır; ancak aşırı kas kütlesi (`%43+`) veya yüksek yağ oranı hareket kabiliyetini düşürür, vuruşları yavaşlatır ve oksijen yakımını hızlandırır. Kardiyo ise vücudu inceltir, çevikliği artırır ve nefes kapasitesini büyütür. Ağır su/diyet kesimi alt sıklet hızı kazandırırken çene dayanıklılığını (`-%17`) zayıflatabilir.
- **6 Dövüş Sanatı & Gelişim Ağı:** Boks, Kickboks, Muay Thai, Serbest Güreş, Combat Sambo ve BJJ dallarında her maç ve antrenmandan sonra kazandığın Yetenek Puanlarıyla dallanan beceri ağacından yeni teknikler açarsın. Her yeni beceri dövüşçünün kafes içi hareket ve animasyon havuzunu doğrudan değiştirir.
- **3 Lig / Organizasyon Basamağı, Yan Dövüşler & Lig/Kemer Düşmesi:**
  1. **Alt Lig (Yeraltı Sokak Kafesi):** ~48 kapüşonlu/bereli sokak seyircisi, variller ve sokak jüri masası.
  2. **Orta Lig (Ulusal Pro Arena):** 3 kademeli stadyum tribünü, ~115 spor formalı taraftar ve resmi komisyon jürisi.
  3. **Üst Lig & Online PvP (Dünya Şampiyonası VIP Gala):** 4 kademeli dev tribün, kırmızı VIP halı, altın kordonlar, ~215 smokin/takım elbise/gece elbiseli seyirci, kamera flaşları ve altın şampiyonluk jüri masası.
  - Orta ve Üst Lig'deki ana 5 şampiyona hemen kafa tutmak yerine **yan dövüşlerle** pişmen gerekir; yeterince güçlenmeden ana maça çıkar ve yenilirsen **lig puanı ve kemer kaybetme (relegation)** riski doğar!
- **Derin Kamp Ekonomisi & Fizyoloji:**
  - **Güreş Efor Çarpanı (`2.65x`'e kadar):** Dinlenmemiş, aşırı kaslı veya yüksek yağlı dövüşçüler güreş/klinç sekanslarında nefesini hızla tüketir.
  - **Rakibe Göre Ölçeklenen Ekstra Efor:** Zayıf rakiplere karşı güçlü patlama sağlar, ancak üst düzey rakiplere karşı tek başına mucize yaratmaz ve **+%38 kontra riski** doğurur.
  - **\$1.200 Kamp Bütçesi, Azalan Verim & Paslanma:** Aynı antrenmanı arka arkaya zorlamak verimi düşürür (`%100 -> %70 -> %45 -> %20`). Sürekli dinlenmek ise 1. raundda **Paslanma (Ring Rust)** cezasına yol açar.
  - **Canlı Maç Yaraları & Spor Kliniği:** Maç içinde kaş açılması, kaburga morluğu ve uyluk hasarı üç boyutlu karakter üzerinde canlı shader ile belirir; kalıcı yaralar **Spor Hekimi & Kriyoterapi Kliniği (\$450)** ile hızlandırılabilir.

---

## Teknoloji Mimarisi & Çoklu Dil Altyapısı

```mermaid
flowchart LR
    WEB["React 19 + TypeScript + Three.js Cel-3D (Vite 6)"] -->|REST + Anti-Cheat| GO["Go 1.25 Sunucu & Kinetik Koreografi API"]
    GO -->|PostgreSQL 17 + RLS| SB["Supabase Bulut Veritabani & Auth"]
    WEB <-->|80 Klip @ 30fps + Morphs| GLB["Blender 5.3 EEVEE + GLB/FBX Hatti"]
    CPP["C++20 Biyomekanik Fizik DLL"] --> UNITY["Unity 6 URP 17 + C#"]
    GLB --> UNITY
    PS["Photoshop PSD 4-Bolge Dovme & Python Pillow/FFmpeg"] --> GLB
    CS["C# .NET 9 Masaustu Baslatici"] --> WEB
    CS --> GO
```

| Katman | Teknoloji & Araçlar | Görev |
| --- | --- | --- |
| **Web İstemci & 3D Sahne** | React 19, TypeScript, Vite 6, Three.js, Framer Motion, Web Audio API | 360° Etkileşimli 8 köşeli MMA Oktagonu, Spider-Verse/Comic Cel-Outline GPU shader'ları, canlı morarma/kesik shader'ları, `InstancedMesh` lig tribünleri & otonom köşe UI |
| **Otoriter Backend & Anti-Cheat** | Go 1.25, `golang.org/x/time/rate` | Dövüşçü build doğrulama, XSS/stat manipülasyonu engelleme (`HTTP 422`), adaptif AI kinetik koreografi (`/api/choreograph-exchange`), güvenlik başlıkları |
| **Biyomekanik Fizik Çekirdeği** | C++20 (`engine-cpp/`) | Hareket kabiliyeti, kas-oksijen vergisi, güreş efor çarpanı, knockback, takedown olasılığı ve native `dfc_physics.dll` |
| **3D Karakter & Animasyon Hattı** | Blender 5.3 (`blender-pipeline/v4/`), Python, EEVEE, FFmpeg | 7.9-kafa grafik roman anatomisi, `BVHTree`/`KDTree` sıfır çakışmalı kollu üst kıyafetler & dar MMA şortu, **80 animasyon klibi @ 30 FPS** (19 senkronize ikili güreş çifti), 9 portre + 720p EEVEE sinematik |
| **Unity 6 & Masaüstü** | Unity 6 (`6000.7.0f1`) URP 17, HLSL Shader, C# .NET 9 | 80-klip Animator Builder, Cel-Halftone URP Shader, native C++ DLL köprüsü ve .NET 9 masaüstü başlatıcı |
| **Doku & Varlık Hattı** | Adobe Photoshop `.psd` Scriptleri, Python Pillow | 4 bölgeli anatomik dövme atlası (ön/arka/kollar), comic ink yüz/vücut haritaları ve 6 Türkçe görsel rehber kartı |
| **Veritabanı & Kalite Doğrulama** | Supabase PostgreSQL 17 (RLS), Vitest, TestSprite MCP | Liderlik tablosu, kariyer & dövüşçü bulut kaydı, 12/12 birim testi & canlı entegrasyon test paketi |

---

## 3D Karakter Tasarımı, Kıyafetler & Sinematik Galeri

### 1. Grafik-Roman Anatomisi, Yüz Tipleri & Saçlar
![DFC 3D Anatomi ve Saç Çeşitleri](docs/media/sheet_06_v6_human_anatomy_shorts_hairs.png)

### 2. Sıfır Çakışmalı Kollu Üst Kıyafetler & Dar MMA Şortları
![DFC Üst Kıyafetler ve MMA Şortları](docs/media/sheet_08_v7_outfits_shorts.png)

### 3. Blender EEVEE Dark-Octagon Sinematik Kareleri
![DFC Sinematik Kareler](docs/media/sheet_07_v6_cinematic_frames.png)

---

## Nasıl Oynanır? (Görselli 6 Adım Rehberi)

### Adım 1 — Fiziksel Kimlik, Yüz, Saç, Dövme & Kıyafetini Tasarla
![Adım 1: Karakter ve Kozmetik Oluşturma](client/public/guide/step_1.png)
Dövüşçünün boyunu, doğal kilosunu/ulaşımını, 4 yüz tipinden birini, 11 saç modelini, 4 bölgeli dövmelerini, bandajlarını ve kafes üst kıyafetini seç.

### Adım 2 — 6 Dövüş Sanatı Gelişim Ağından Beceriler Aç
![Adım 2: Dövüş Sanatı Beceri Ağı](client/public/guide/step_2.png)
Her maç ve antrenmandan sonra kazandığın Yetenek Puanlarını harcayarak yeni yumruk, tekme, klinç, takedown ve pes ettirme tekniklerini aç.

### Adım 3 — Bütçe, Kas-Kardiyo Dengesi & Azalan Verimle Kamp Yönetimi
![Adım 3: Koç Kampı ve Azalan Verim](client/public/guide/step_3.png)
\$1.200 başlangıç bütçeni koru; aynı antrenmanı arka arkaya zorlayarak verimi düşürme ve maç öncesi aşırı dinlenip Paslanma (Ring Rust) cezası alma.

### Adım 4 — 3 Lig Basamağı, Yan Dövüşler & Kemer Savunması
![Adım 4: Lig İlerlemesi ve Şampiyonlar](client/public/guide/step_4.png)
Alt Lig'den Üst Lig VIP Galası'na tırman. Hazırlıksız ana maça çıkmadan önce yan dövüşlerde güçlen; aksi halde lig ve kemer düşüşü yaşarsın.

### Adım 5 — Canlı 3D Oktagon İçinde Köşe Taktikleri & Ekstra Efor Yönetimi
![Adım 5: Canlı Maç ve Köşe Yönetimi](client/public/guide/step_5.png)
Raund sırasında rakibe göre strateji değiştir, güreş eforunu gözet ve kritik anlarda `EKSTRA EFOR!` ile baskı kur — düşük staminada sistem otomatik korumaya geçer.

### Adım 6 — Maç Sonu Yaralanma İyileşmesi, Spor Kliniği & Online Arena
![Adım 6: Yaralar, Klinik ve Online Arena](client/public/guide/step_6.png)
Maç sonrası yaralarını dinlendir veya **Spor Hekimi & Kriyoterapi Kliniği** ile hızla onar; ardından Go Anti-Cheat & Supabase destekli Online PvP Arena'da ELO kas.

---

## Kurulum & Çalıştırma (Yerel ve Bulut / Vercel)

> **Güvenlik Notu:** Bu depoda **hiçbir canlı API anahtarı, şifre veya `.env` dosyası bulunmaz**. Yerel geliştirme `.env` dosyalarınız `.gitignore` ile korunur; canlı yayın için örnek şablonlardan kendi ortam değişkenlerinizi tanımlayın.

### 1. Ortam Değişkenlerini Hazırlayın
```bash
# İstemci (React / Vite)
cp client/.env.example client/.env

# Backend (Go 1.25)
cp server-go/.env.example server-go/.env

# İsteğe Bağlı MCP Şablonu
cp .mcp.example.json .mcp.json
```

`client/.env` ve `server-go/.env` dosyalarının içine kendi **Supabase Project URL** ve **Publishable Key** değerlerinizi yazın (`SUPABASE_SECRET_KEY` asla frontend tarafına yazılmaz).

### 2. Yerelde Backend ve Frontend'i Başlatın
```bash
# 1) Go Anti-Cheat & Koreografi API (:8787)
cd server-go
go run .

# 2) React + Three.js 3D İstemci (:5173)
cd client
npm install
npm run dev
```

### 3. Testleri & Derlemeleri Çalıştırın
```bash
# Frontend Birim Testleri & Üretim Derlemesi
cd client
npm test -- --run
npm run build

# Go Sunucu Testleri
cd ../server-go
go test -count=1 -v ./...

# Canlı Entegrasyon & Medya Kontrolü (:8787 & :5173 açıkken)
node testsprite_tests/run_testsprite_checks.mjs --live
```

### 4. Vercel Üzerinden Yayınlama
Depo kökünde hazır [`vercel.json`](vercel.json) bulunur:
1. GitHub reposunu Vercel'e bağlayın (Root Directory: `.`).
2. **Project Settings -> Environment Variables** altına şu değişkenleri ekleyin:
   - `VITE_SUPABASE_URL` — Supabase proje adresiniz
   - `VITE_SUPABASE_PUBLISHABLE_KEY` — Supabase herkese açık publishable / anon anahtarınız
   - `VITE_GO_SERVER_URL` — Barındırdığınız Go backend (`server-go`) HTTPS adresi
3. Deploy butonuna basın; `vercel.json` otomatik olarak `client/` altını derleyip yayınlayacaktır.
