# AI Job Search Agent — iş takip sistemi

## Proje özeti
CV'ye göre iş ilanlarını toplayan, puanlayan ve takip eden kişisel sistem.

Akış: `/ilan-tara` (proje skill'i, Claude in Chrome ile kullanıcının Chrome'unda) →
`data/raw/<YYYY-MM-DD>.json` → `tracker/ingest.py` (filtre + Postgres'e tekrarsız kayıt) →
`tracker/score.py` (LangGraph `search_graph` + `shared/scoring.py` ile puanlama) → `app.py` (Streamlit).

- `shared/`: framework'ten bağımsız kod (CV okuma, puanlama şeması, kurallar). langchain/langgraph import etmez.
- `langchain_agent/`, `langgraph_agent/`: aynı agent'ın iki versiyonu (karşılaştırma projesi).
- `.claude/skills/ilan-tara/`: tarama skill'i; her site `sites/<site>.md` içinde ayrı talimat.
  İlan açıklaması toplanmaz; sadece başlık, şirket, konum, çalışma şekli, tecrübe, link.
  Ham dosyaya yazma `tracker/raw_append.py` ile (sadece `data/raw/*.json`). `data/raw/_yeni.json` geçici girdidir,
  ingest onu okumaz.
- Puanlama: başlık + tecrübe + konum + çalışma şekli (açıklama yok).
- Streamlit: uzun metin yok; her ilan tek satırlık kart: pozisyon adı (yeni sekmede açılan link), şirket,
  konum, çalışma şekli, puan, "Başvurdum" butonu.
- Postgres: `docker compose up -d` (container `job-agent-postgres`, port 5433).
- LLM: sadece ücretsiz araçlar (Groq free tier).

### Filtre kuralları (kodda uygulanır, LLM'e bırakılmaz)
- Konum: Tekirdağ ve Bursa (ilçeleri dahil, her çalışma şekli); İstanbul sadece hibrit/remote
  (belirsizse "belirsiz" etiketiyle listede); her yerden tamamen remote.
  `location` birden fazla şehir içerebilir ("Bursa, İstanbul(Avr.)"); herhangi biri uyuyorsa kabul.
- Yeni mezun veya 3 yıldan az deneyim. Senior ilanlar ve CV'deki "Avoid" rolleri elenir.
- Elenenler silinmez; `elim_reason` ile saklanır, arayüzde "Elenenler" bölümünde görünür.
- Süre: `deadline` varsa o tarihe kadar, yoksa ilk görülmeden 30 gün sonra listeden düşer.

## Çalışma kuralları
- Türkçe açıkla.
- `main`'e dokunma; iş `ilan-takip` branch'inde.
- Her adım küçük. Adım bitince nasıl test edileceğini söyle ve onay bekle; onaydan sonra commit at.
- Okunur kod yaz; tek satıra sıkıştırılmış hileler (x and y, gereksiz replace/ljust zincirleri) kullanma.
  Testlerde beklenen değeri doğrudan yaz.
- Commit mesajları kısa. Co-Authored-By satırı yok, Claude'dan hiç bahsetme.
- Dosyaları tek tek `git add` et. `shared/data/resume.md`, CV dosyaları (`shared/data/*.pdf`) ve `.env` asla commit'lenmez.
- README'yi her büyük adımda güncelle.
- Tarama: makul sayıda sayfa aç. Captcha/güvenlik kontrolü çıkarsa o siteyi atla ve kullanıcıya söyle.
  Hiçbir yerde başvuru yapma, form doldurma, mesaj gönderme.
