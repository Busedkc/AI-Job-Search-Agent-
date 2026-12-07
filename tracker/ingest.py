"""data/raw/*.json -> filtre -> Postgres `jobs` tablosu (tekrarsız).

Kullanım: .venv/bin/python -m tracker.ingest
Elenen ilanlar silinmez; `elim_reason` dolu olarak saklanır. `_` ile başlayan dosyalar
(ör. data/raw/_yeni.json, tarama sırasındaki geçici girdi) okunmaz.
"""
import json
import re

import psycopg

from shared.config import DATABASE_URL, ROOT_DIR
from shared.resume import load_resume, parse_avoid_roles

RAW_DIR = ROOT_DIR / "data" / "raw"
MAX_YEARS = 3  # bu kadar ve üstü tecrübe isteyen ilan elenir
# norm()'dan geçmiş metinde aranır. "\w*" ekleri yakalar: müdürü, yöneticisi, managers.
# "assistant manager" ve "müdür yardımcısı" da elenir; "management" eşleşmez.
SENIOR = re.compile(r"\b(senior|sr|kidemli|lead|manager\w*|mudur(?!lug)\w*|yonetici\w*)\b")
# "staj\w*": stajyer, stajyeri, staji. \b sayesinde "international"/"internal" eşleşmez.
INTERN = re.compile(r"\b(staj\w*|intern|internship)\b")

_FOLD = str.maketrans("İIıĞğŞşÇçÖöÜü", "iiiggssccoouu")


def norm(s: str) -> str:
    """Türkçe karakterleri ASCII'ye katlayıp küçültür: 'İstanbul'/'Istanbul' -> 'istanbul', 'IOS' -> 'ios'."""
    return s.translate(_FOLD).lower()


def words(s: str | None) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", norm(s or "")))


# Kelime bazlı eşleşir ("Saray" Sarayköy'ü yakalamaz). İl adı + ilçeler.
LOCAL = words(
    "Tekirdağ Çorlu Çerkezköy Kapaklı Süleymanpaşa Ergene Malkara Saray Hayrabolu Şarköy Muratlı "
    "Marmaraereğlisi "
    "Bursa Nilüfer Osmangazi Yıldırım Gemlik İnegöl Mudanya Gürsu Kestel Mustafakemalpaşa Karacabey "
    "Orhangazi İznik Yenişehir Orhaneli Keles Büyükorhan Harmancık"
)
# LinkedIn bazen şehir yerine sadece ilçe yazıyor ("Ümraniye"). İl adı + 39 ilçe.
ISTANBUL = words(
    "İstanbul Adalar Arnavutköy Ataşehir Avcılar Bağcılar Bahçelievler Bakırköy Başakşehir Bayrampaşa "
    "Beşiktaş Beykoz Beylikdüzü Beyoğlu Büyükçekmece Çatalca Çekmeköy Esenler Esenyurt Eyüpsultan Fatih "
    "Gaziosmanpaşa Güngören Kadıköy Kağıthane Kartal Küçükçekmece Maltepe Pendik Sancaktepe Sarıyer "
    "Silivri Sultanbeyli Sultangazi Şile Şişli Tuzla Ümraniye Üsküdar Zeytinburnu"
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id           SERIAL PRIMARY KEY,
    source       TEXT NOT NULL,
    external_id  TEXT NOT NULL,
    url          TEXT NOT NULL,
    title        TEXT NOT NULL,
    company      TEXT,
    location     TEXT,
    work_mode    TEXT NOT NULL DEFAULT 'belirsiz',
    experience   TEXT,
    deadline     DATE,
    first_seen   DATE NOT NULL,
    elim_reason  TEXT,
    score        INT,
    score_reason TEXT,
    applied      BOOLEAN NOT NULL DEFAULT FALSE,
    hidden       BOOLEAN NOT NULL DEFAULT FALSE,
    dedup_key    TEXT NOT NULL UNIQUE
);
-- hidden sonradan eklendi; daha önce oluşmuş tabloda yoksa ekler
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS hidden BOOLEAN NOT NULL DEFAULT FALSE;
"""

# Tekrar görülen ilanda ilk kaydın numarası, first_seen, puan ve "Başvurdum" korunur;
# kurallar değiştiyse elim_reason güncellenir.
# shortcut: ilan başlığı sonradan değişirse dedup_key değişir ve yeni satır açılır; sorun olursa
# (source, external_id) ile önce eski satırı arayan bir adım ekle.
UPSERT = """
INSERT INTO jobs (source, external_id, url, title, company, location, work_mode,
                  experience, deadline, first_seen, elim_reason, dedup_key)
VALUES (%(source)s, %(external_id)s, %(url)s, %(title)s, %(company)s, %(location)s, %(work_mode)s,
        %(experience)s, %(deadline)s, %(scraped_at)s, %(elim_reason)s, %(dedup_key)s)
ON CONFLICT (dedup_key) DO UPDATE SET
    location = EXCLUDED.location, work_mode = EXCLUDED.work_mode,
    experience = EXCLUDED.experience, deadline = EXCLUDED.deadline,
    elim_reason = EXCLUDED.elim_reason
RETURNING (xmax = 0) AS inserted
"""


def dedup_key(job: dict) -> str:
    """Aynı ilan farklı numarayla tekrar yayınlanabiliyor (ör. Turkcell); başlık|şirket ile birleştirilir."""
    t = " ".join(re.findall(r"[a-z0-9]+", norm(job["title"])))
    c = " ".join(re.findall(r"[a-z0-9]+", norm(job.get("company") or "")))
    return f"{t}|{c}"


def min_years(experience: str | None) -> int | None:
    """Tecrübe metninden istenen en az yılı çıkarır; anlaşılmazsa None.

    "2 - 6 yıl arası" -> 2, "En az 3 yıl tecrübeli" -> 3, "Tecrübesiz" -> 0,
    "Tecrübeli / Tecrübesiz" -> 0, "Tecrübeli" -> None, None/"" -> None
    """
    if not experience:
        return None
    e = norm(experience)
    if "tecrubesiz" in e or "en fazla" in e:
        return 0
    m = re.search(r"\d+", e)
    return int(m.group()) if m else None


def work_mode_of(job: dict) -> str:
    """Çalışma şekli belirsizse ama başlıkta "Remote" yazıyorsa remote sayılır ("Data Engineer - Remote")."""
    mode = job.get("work_mode") or "belirsiz"
    if mode == "belirsiz" and "remote" in words(job["title"]):
        return "remote"
    return mode


def short_location(location: str | None, limit: int = 2) -> str:
    """Arayüz için: ilk `limit` şehir, fazlası "+N". "Adana, Ankara, Bursa" -> "Adana, Ankara +1"."""
    if not location:
        return "-"
    cities = [c.strip() for c in location.split(",") if c.strip()]
    if len(cities) <= limit:
        return ", ".join(cities)
    return ", ".join(cities[:limit]) + f" +{len(cities) - limit}"


def location_ok(location: str | None, work_mode: str) -> bool:
    if work_mode == "remote":
        return True
    loc = words(location)
    if loc & LOCAL:
        return True
    # İstanbul sadece hibrit; belirsizse listede kalır, arayüz work_mode='belirsiz' etiketini gösterir
    return work_mode in ("hibrit", "belirsiz") and bool(loc & ISTANBUL)


def elim_reason(job: dict, avoid_roles: list[str]) -> str | None:
    """Kesin filtreler. Uyan ilan için None, elenen için sebepler ('; ' ile)."""
    reasons = []
    title = norm(job["title"])
    if not location_ok(job.get("location"), job.get("work_mode") or "belirsiz"):
        reasons.append(f"konum: {job.get('location')} / {job.get('work_mode')}")
    years = min_years(job.get("experience"))
    if years is not None and years >= MAX_YEARS:
        reasons.append(f"tecrübe: {job.get('experience')}")
    if SENIOR.search(title):
        reasons.append("kıdemli pozisyon")
    if INTERN.search(title):
        reasons.append("staj pozisyonu")
    for role in avoid_roles:
        if norm(role) in title:
            reasons.append(f"avoid: {role}")
    return "; ".join(reasons) or None


def dedupe(jobs: list[dict]) -> list[dict]:
    """Aynı numara ya da aynı başlık|şirket tekrar gelirse ilk görüleni tutar."""
    seen_ids = set()
    seen_keys = set()
    result = []
    for j in jobs:
        job_id = (j["source"], j["external_id"])
        key = dedup_key(j)
        if job_id in seen_ids or key in seen_keys:
            continue
        seen_ids.add(job_id)
        seen_keys.add(key)
        result.append({**j, "dedup_key": key})
    return result


def load_raw() -> list[dict]:
    jobs = []
    for path in sorted(RAW_DIR.glob("*.json")):  # tarih sırası: ilk görüldüğü gün kalır
        if path.name.startswith("_"):
            continue
        jobs.extend(json.loads(path.read_text()))
    return dedupe(jobs)


def ingest() -> None:
    avoid = parse_avoid_roles(load_resume())
    jobs = load_raw()
    new = elim = 0
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute(SCHEMA)
        for j in jobs:
            j = {**j, "work_mode": work_mode_of(j)}
            row = {**j, "elim_reason": elim_reason(j, avoid)}
            new += conn.execute(UPSERT, row).fetchone()[0]
            elim += row["elim_reason"] is not None
    print(f"{len(jobs)} ilan işlendi: {new} yeni, {len(jobs) - elim} uygun, {elim} elendi")


if __name__ == "__main__":
    ingest()
