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
- business analyst +remote
- business development

## Sayfa bütçesi: 15
- Sadece arama sayfaları açılır; **detay sayfası açılmaz** (gereken her alan kartta var).
- Bu liste için 7 (a) + 1 (c) + 4 (b) = 12 arama. Liste büyürse alttaki kelimeler atlanır ve özette söylenir.
- Her arama sayfasında sadece ilk sayfa okunur (sonraki sayfalara geçilmez).
- Sayfalar arasında acele etme: her `navigate` sonrası birkaç saniye bekle.

## Arama
LinkedIn `/jobs/search/` adresini `/jobs/search-results/`'e yönlendiriyor ve `f_E`, `f_WT`, `location`
parametrelerini yok sayıyor. Filtreler `f_SAL` içinde kodlu verilir.

```
(a) Her kelime, Bursa, her çalışma şekli:
    https://www.linkedin.com/jobs/search-results/?keywords=<kelime>&geoId=106877989&f_TPR=r604800&f_SAL=f_SA_id_227001%3A276001
(c) Tekirdağ, kelimesiz tek arama (kelime başına aramalar 2026-12'de hep boş geldi; ilgisizleri kart ön elemesi atar):
    https://www.linkedin.com/jobs/search-results/?geoId=100073042&f_TPR=r604800&f_SAL=f_SA_id_227001%3A276001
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
Araç çıktısı ~1000 karakterde kesiliyor; ayrıca `&`, `=`, `?`, `$`, `%` içeren çıktı ("Data & AI",
"$90/hr") araç tarafından "Cookie/query string" diye engelleniyor. Bu yüzden iki adım:

**(1) Her arama sayfasında** `javascript_tool` ile topla: listeyi sona kadar kaydırır, kartları
`localStorage`'daki `__ilan_jobs`'a ekler (aramalar arasında birikir, aynı ilan bir kez), sadece
sayıları döndürür. İlk aramadan önce `localStorage.removeItem('__ilan_jobs')` çalıştır.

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
const all = JSON.parse(localStorage.getItem('__ilan_jobs') || '{}');
const seen = new Set();
let cardCount = 0;
let newCount = 0;
for (const c of document.querySelectorAll(CARD)) {
  const id = c.getAttribute('componentkey').split('-').pop();
  if (seen.has(id)) continue;  // her kart iç içe iki elemanda tekrar ediyor
  seen.add(id);
  cardCount++;
  let L = c.innerText.split('\n').map(s => s.trim()).filter(Boolean);
  if (L[1] && L[0].startsWith(L[1])) L = L.slice(1);  // rozetli başlık: "Başlık (Doğrulanmış iş ilanı)"
  const m = (L[2] || '').match(/^(.*?)\s*\((.+)\)$/);   // "İstanbul, Türkiye (Hybrid)"
  if (!all[id]) newCount++;
  all[id] = {
    title: L[0],
    company: L[1],
    location: m ? m[1] : L[2],
    work_mode: (m && MODES[m[2]]) || 'belirsiz',
  };
}
localStorage.setItem('__ilan_jobs', JSON.stringify(all));
const where = location.pathname === '/jobs/search-results/' ? 'OK' : 'YOL: ' + location.pathname;
`${where} kart=${cardCount} yeni=${newCount} toplam=${Object.keys(all).length}`
```

`YOL:` dönerse ya da kart=0 iken sayfada giriş/güvenlik ekranı varsa LinkedIn'i bırak.

**(2) Bütün aramalar bitince** biriken kartları 8'erli parçalarla oku (`START` = 0, 8, 16, ...;
boş dönene kadar). Engellenen karakterler kaçışlı gelir: `«a»`=`&`, `«e»`=`=`, `«q»`=`?`, `«d»`=`$`,
`«p»`=`%`. Alanlar `¦` ile ayrılır (başlıkta `|` olabiliyor).

```js
const START = 0;
const ESC = { '&': '«a»', '=': '«e»', '?': '«q»', '$': '«d»', '%': '«p»' };
const esc = s => (s || '').replace(/[&=?$%]/g, ch => ESC[ch]);
const all = JSON.parse(localStorage.getItem('__ilan_jobs') || '{}');
Object.entries(all).slice(START, START + 8)
  .map(([id, j]) => [id, j.title, j.company, j.location, j.work_mode].map(esc).join(' ¦ '))
  .join('\n')
```

Dönen satırları elle çevirme: hepsini (ilgisiz başlıklar çıkarılmış olarak) olduğu gibi `Write` ile
`data/raw/_li.txt`'e yaz, sonra çevir:
`.venv/bin/python -m tracker.li_to_json data/raw/_li.txt data/raw/_yeni.json`
Script kaçışları geri çevirir, `url`, `experience` = `"Giriş seviyesi"` (arama bu seviyeyle süzüldü),
`deadline`, `source`, `scraped_at` alanlarını ekler ve `_li.txt`'i siler. Ardından SKILL.md'deki
`raw_append` adımıyla devam et. Bitince `localStorage.removeItem('__ilan_jobs')`.

Kart metni: `başlık | şirket | konum (çalışma şekli) | ...`.
`work_mode` kartta parantez içinde, iki dil karışık gelir ("(Hybrid)", "(Uzaktan)", "(İş yerinde)").

Kart ön elemesi: sadece başlığı hedef rollerle **ilgisiz** olanları atla (satış, muhasebe vb.).
Business Analyst / İş Analisti ve Business Development / İş Geliştirme başlıkları hedef roldür, satış sayılmaz.
Kıdemli, stajyer ve konumu uymayan ilanları atlama; ingest `elim_reason` ile saklar.

## Tıklanmayacaklar
Hiçbir butona tıklama: Kolay Başvuru / Başvur, Kaydet, Takip et, Mesaj, Bağlantı kur, filtre
düğmeleri (filtreler sadece URL ile verilir; düğmelerin yeri seçime göre kayıyor).
