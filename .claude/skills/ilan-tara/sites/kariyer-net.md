# Kariyer.net

`source`: `"kariyer.net"`

## Anahtar kelimeler
Düzenlenebilir liste, yukarıdan aşağı sırayla aranır. `+remote` işaretli kelimeler için ayrıca
remote/hibrit araması yapılır.

- yapay zeka +remote
- machine learning
- data scientist
- veri analisti
- data analyst +remote
- python +remote
- yazılım geliştirici
- junior
- yeni mezun
- iş analisti +remote
- iş geliştirme

## Sayfa bütçesi: 25
- Arama sayfaları en fazla **15**. Bu liste için 11 adet (a) ve 4 adet (b) araması yapılır. Liste
  büyürse alttaki kelimeler atlanır ve özette söylenir.
- Detay sayfaları **kalan bütçenin tamamı**, en az 10 sayfa. Önce bütün aramaları aç, uyan kartları
  topla, sonra detaylara geç. Aynı ilan birden fazla aramada çıkarsa bir kez aç. Detaya bütçe
  yetmezse tecrübe şartı az ya da belirtilmemiş, başlığı hedef rollere en yakın olan ilanları seç.

## Arama
```
(a) Her kelime: Bursa + Tekirdağ, her çalışma şekli:
    https://www.kariyer.net/is-ilanlari?kw=<kelime>&ct=16,59&date=7g
(b) Sadece +remote kelimeler: Remote + hibrit, her şehir (İstanbul hibrit ve tam remote buradan gelir):
    https://www.kariyer.net/is-ilanlari?kw=<kelime>&wm=1,2&date=7g
```
Boş gelen arama tekrarlanmaz; sıradaki kelimeye geç.

URL parametreleri (2026-11'de doğrulandı):
- `kw`: anahtar kelime. Arama bulanık; alakasız ilanlar da gelir, başlığa bakarak ele.
- `date`: `7g` son 7 gün.
- `ct`: şehir plaka kodu, virgülle birden fazla (`16` Bursa, `59` Tekirdağ, `34` İstanbul).
- `wm`: çalışma şekli, virgülle (`1` Uzaktan/Remote, `2` Hibrit).
- `lpst`: pozisyon seviyesi (`5` Yeni Başlayan, `9` Uzman Yardımcısı). Çoğu ilan seviye girmediği
  için sonuçları neredeyse sıfıra düşürüyor; **kullanma**.

Sayfada Google ile hesap oluşturma/onay katmanı çıkabilir: **dokunma**, onaylama.
`get_page_text` bu katmanı okuyabilir; liste için aşağıdaki JavaScript'i kullan.

## Liste sayfasından kartları oku
Araç çıktısı ~1000 karakterde kesiliyor; ayrıca `&`, `=`, `?`, `$`, `%` içeren çıktı araç tarafından
engellenebiliyor. Bu yüzden iki adım (LinkedIn'deki gibi):

**(1) Her arama sayfasında** `javascript_tool` ile kartları `localStorage`'daki `__kn`'ye ekle
(aramalar arasında birikir, aynı ilan bir kez), sadece sayıları döndür. İlk aramadan önce
`localStorage.removeItem('__kn')` çalıştır.

```js
await new Promise(r => setTimeout(r, 2500));  // sayfa geç yükleniyor
const SKIP = new Set(['bookmark_border', 'more_vert', 'electric_bolt_fill', 'Hızlı Başvuru', 'Tam zamanlı',
                      'Başvuruldu', 'İncelendi', 'Serbest zamanlı', 'Yarı zamanlı', 'Sponsorlu İlan', 'M']);
const all = JSON.parse(localStorage.getItem('__kn') || '{}');
let cardCount = 0;
let newCount = 0;
for (const a of document.querySelectorAll('a[href*="/is-ilani/"]')) {
  cardCount++;
  const id = a.getAttribute('href').split('-').pop();
  const L = a.innerText.split('\n').map(s => s.trim()).filter(s => s && !SKIP.has(s));
  if (!all[id]) {
    all[id] = L.slice(0, 4);  // başlık, şirket, şehir, çalışma şekli
    newCount++;
  }
}
localStorage.setItem('__kn', JSON.stringify(all));
`${location.pathname} kart=${cardCount} yeni=${newCount} toplam=${Object.keys(all).length}`
```

`kart=0` ise ekran görüntüsüyle bak: "Aramana uygun bir sonuç bulunamadı" ise boştur, sıradakine geç;
giriş/güvenlik ekranıysa Kariyer.net'i bırak.

**(2) Bütün aramalar bitince** kartları 16'şarlı parçalarla oku (`START` = 0, 16, 32, ...; boş dönene
kadar). Şirket alınmaz (detay sayfasından gelir), uzun alanlar kısaltılır. Engellenen karakterler
kaçışlı gelir: `«a»`=`&`, `«e»`=`=`, `«q»`=`?`, `«d»`=`$`, `«p»`=`%`.

```js
const START = 0;
const ESC = { '&': '«a»', '=': '«e»', '?': '«q»', '$': '«d»', '%': '«p»' };
const all = JSON.parse(localStorage.getItem('__kn') || '{}');
Object.entries(all).slice(START, START + 16)
  .map(([id, L]) => [id, (L[0] || '').slice(0, 40), (L[2] || '').slice(0, 16), (L[3] || '').slice(0, 8)].join('¦'))
  .join('\n')
  .replace(/[&=?$%]/g, ch => ESC[ch])
```

Satır: `id¦başlık¦şehir¦çalışma şekli`. Uzaktan ilanlarda şehir yerine "Uzaktan / Remote" gelir.
`external_id` = id. Detay için kısa URL yeterli (aşağıda).

**Tarama bitince** (detaylar dahil) `localStorage.removeItem('__kn')` çalıştır.

Detay sayfasını açmadan şu kartları atla:
- Başlık hedef rollerle ilgisiz ya da kıdemli (Senior/Kıdemli/Lead/Sr.). "junior", "python" gibi genel
  kelimeler alakasız ilan da getirir (satış, muhasebe vb.); başlığa bakıp ele.
  İş analisti / Business Analyst ve İş Geliştirme / Business Development başlıkları hedef roldür,
  satış sayılmaz (ör. "İş Geliştirme Uzman Yardımcısı" detayı açılır).
- Konum uymuyor. Kart **uyar** sayılır, eğer şehirlerden herhangi biri:
  Tekirdağ/Bursa ya da ilçeleri (her çalışma şekli), İstanbul + Hibrit/Uzaktan,
  ya da çalışma şekli "Uzaktan / Remote" (her şehir).
  Örnek atlanacak: "Ankara | İş Yerinde", "İstanbul(Avr.) | İş Yerinde".
  Kartta şehir ya da çalışma şekli eksik/belirsizse atlama, detayı aç.

Kalan ilanların detayını sayfa bütçesi yettiğince aç.

## Detay sayfası
Kısa URL yeterli: `https://www.kariyer.net/is-ilani/a-<external_id>` asıl ilana yönlenir.
`navigate` ile git, sonra **`get_page_text` kullanma** (bütün sayfayı döker); şu JavaScript'i çalıştır,
çıktısını olduğu gibi ilan kaydı olarak kullan (`source` ve `scraped_at` ekle):

```js
await new Promise(r => setTimeout(r, 2000));  // sayfa geç yükleniyor
(() => {
  const L = document.querySelector('main').innerText.split('\n').map(s => s.trim()).filter(Boolean);
  const h1 = document.querySelector('h1').innerText.split('\n').map(s => s.trim()).filter(Boolean);
  const title = h1[0], company = h1[1] || L[L.indexOf(title) + 1];
  // Şehir listesi paylaş ikonunun ("ios_share") hemen altında; ikon yoksa şirket satırının altında.
  let li = L.indexOf('ios_share');
  if (li < 0) li = L.indexOf(company);
  while (['Kaydet', 'Başvur'].includes(L[li + 1])) li++;  // bazı sürümlerde ikonla şehir arasında
  const wmText = L.slice(li + 1, li + 10).find(l => ['İş Yerinde', 'Hibrit', 'Uzaktan / Remote'].includes(l));
  const ei = L.indexOf('• Tecrübe');
  return JSON.stringify({
    external_id: location.pathname.split('-').pop(),
    url: location.origin + location.pathname,
    title, company,
    location: L[li + 1],
    work_mode: {'Uzaktan / Remote': 'remote', 'Hibrit': 'hibrit', 'İş Yerinde': 'ofis'}[wmText] || 'belirsiz',
    experience: ei >= 0 ? L[ei + 1] : null,
    deadline: null,
  });
})()
```

2026-12-09: "ios_share"dan sonra yine "Kaydet" ve "Başvur" satırları geliyor (script `location: "Kaydet"`
döndürüyordu); `while` satırı bunları atlar. `location` "Ana Sayfa", "İş İlanları" gibi menü metni dönerse sayfa yapısı yine
değişmiş demektir; `L.slice(0, 15)`'e bakıp çapayı güncelle.

Araç çıktısı ~1000 karakterde kesiliyor. Çok şehirli ilanlarda (ör. 60+ il) JSON kesilirse şehir
listesini ayrıca oku: `L[L.indexOf('ios_share') + 1]`.

Alanlar (JavaScript boş/yanlış dönerse elle kontrol için):
- `location`: paylaş ikonunun altındaki şehir listesinin tamamı ("Adana, Ankara, ... İstanbul(Avr.)").
- `work_mode`: "Uzaktan / Remote" → `remote`, "Hibrit" → `hibrit`, "İş Yerinde" → `ofis`, yoksa `belirsiz`.
- `experience`: "Aday Kriterleri" altındaki **Tecrübe** satırı (ör. "3 - 25 yıl arası", "Tecrübesiz", "Tecrübeli").
- `deadline`: Kariyer.net genelde yazmaz → `null`.
İlan metni (açıklama) alınmaz.

"Başvur" butonuna asla tıklama.
