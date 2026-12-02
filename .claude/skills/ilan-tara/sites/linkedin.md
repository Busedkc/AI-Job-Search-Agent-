# LinkedIn

`source`: `"linkedin"`

## Anahtar kelimeler
Düzenlenebilir liste, yukarıdan aşağı sırayla aranır. `+remote` işaretli kelimeler için ayrıca
remote/hibrit araması yapılır.

- machine learning +remote
- data scientist +remote
- data analyst +remote
- ai engineer
- python

## Sayfa bütçesi: 15
- Sadece arama sayfaları açılır; **detay sayfası açılmaz** (gereken her alan kartta var).
- Bu liste için 5 × 2 (a) + 3 (b) = 13 arama. Liste büyürse alttaki kelimeler atlanır ve özette söylenir.
- Her arama sayfasında sadece ilk sayfa okunur (sonraki sayfalara geçilmez).
- Sayfalar arasında acele etme: her `navigate` sonrası birkaç saniye bekle.

## Arama
LinkedIn `/jobs/search/` adresini `/jobs/search-results/`'e yönlendiriyor ve `f_E`, `f_WT`, `location`
parametrelerini yok sayıyor. Filtreler `f_SAL` içinde kodlu verilir.

```
(a) Her kelime, Bursa ve Tekirdağ ayrı ayrı (iki arama), her çalışma şekli:
    https://www.linkedin.com/jobs/search-results/?keywords=<kelime>&geoId=106877989&f_TPR=r604800&f_SAL=f_SA_id_227001%3A276001
    https://www.linkedin.com/jobs/search-results/?keywords=<kelime>&geoId=100073042&f_TPR=r604800&f_SAL=f_SA_id_227001%3A276001
(b) Sadece +remote kelimeler: Türkiye, Uzaktan + Hibrit (İstanbul hibrit ve tam remote buradan gelir):
    https://www.linkedin.com/jobs/search-results/?keywords=<kelime>&geoId=102105699&f_TPR=r604800&f_SAL=f_SA_id_225001%3A1621001%2C272001%24f_SA_id_227001%3A276001
```
Boş gelen arama tekrarlanmaz; sıradaki kelimeye geç.

Parametreler (2026-12'de doğrulandı):
- `keywords`: anahtar kelime (URL-encode).
- `geoId`: `106877989` Bursa, `100073042` Tekirdağ, `102105699` Türkiye. Şehir araması 80 km yarıçaplı;
  Gebze/Kocaeli gibi ilanlar da gelir, ingest eler.
- `f_TPR=r604800`: son 1 hafta (bir gün atlansa da ilan kaçmasın diye 24 saat değil).
- `f_SAL`: filtreler. Aynı filtrenin değerleri `,` (`%2C`), farklı filtreler `$` (`%24`) ile birleşir.
  - `f_SA_id_227001:276001` → Deneyim: Giriş seviyesi (Stajyer ve Associate eklenmez).
  - `f_SA_id_225001:1621001,272001` → İşyeri türü: Hibrit, Uzaktan.

LinkedIn filtreleri gevşek: "Senior" başlıklı ya da "İş yerinde" ilanlar da gelebilir. Kartta
görüldüğü gibi yaz; kıdem, staj ve konum elemesini ingest yapar.

Sayfa açıldığında önce kontrol et: adres `/jobs/search-results/` değilse ya da sayfada giriş formu,
"güvenlik kontrolü", captcha varsa **LinkedIn'i hemen bırak** ve kullanıcıya söyle.

## Liste sayfasından kartları oku
`javascript_tool` ile (önce listeyi sona kadar kaydırır, sonra okur):

```js
await new Promise(r => setTimeout(r, 3000));  // sayfa geç yükleniyor
const CARD = '[componentkey^="job-card-component-ref-"]';
for (let i = 0; i < 5; i++) {  // liste kaydırdıkça yükleniyor
  const cards = document.querySelectorAll(CARD);
  cards[cards.length - 1]?.scrollIntoView();
  await new Promise(r => setTimeout(r, 1000));
}
const MODES = { 'Hybrid': 'hibrit', 'Hibrit': 'hibrit', 'Remote': 'remote', 'Uzaktan': 'remote',
                'On-site': 'ofis', 'İşyerinde': 'ofis', 'İş yerinde': 'ofis' };
const seen = new Set();
const jobs = [];
for (const c of document.querySelectorAll(CARD)) {
  const id = c.getAttribute('componentkey').split('-').pop();
  if (seen.has(id)) continue;  // her kart iç içe iki elemanda tekrar ediyor
  seen.add(id);
  let L = c.innerText.split('\n').map(s => s.trim()).filter(Boolean);
  if (L[1] && L[0].startsWith(L[1])) L = L.slice(1);  // rozetli başlık: "Başlık (Doğrulanmış iş ilanı)"
  const m = (L[2] || '').match(/^(.*?)\s*\((.+)\)$/);   // "İstanbul, Türkiye (Hybrid)"
  jobs.push({
    external_id: id,
    url: `https://www.linkedin.com/jobs/view/${id}/`,
    title: L[0],
    company: L[1],
    location: m ? m[1] : L[2],
    work_mode: (m && MODES[m[2]]) || 'belirsiz',
    experience: 'Giriş seviyesi',  // arama bu seviyeyle süzüldü; kartta seviye yazmıyor
    deadline: null,
  });
}
JSON.stringify(jobs)
```

Çıktıya `source` ve `scraped_at` ekle. Kart metni: `başlık | şirket | konum (çalışma şekli) | ...`.
`work_mode` kartta parantez içinde, iki dil karışık gelir ("(Hybrid)", "(Uzaktan)", "(İş yerinde)").

Kart ön elemesi: sadece başlığı hedef rollerle **ilgisiz** olanları atla (satış, muhasebe vb.).
Kıdemli, stajyer ve konumu uymayan ilanları atlama; ingest `elim_reason` ile saklar.

## Tıklanmayacaklar
Hiçbir butona tıklama: Kolay Başvuru / Başvur, Kaydet, Takip et, Mesaj, Bağlantı kur, filtre
düğmeleri (filtreler sadece URL ile verilir; düğmelerin yeri seçime göre kayıyor).
