"""ingest filtrelerinin testleri. Postgres gerekmez.

Çalıştır: .venv/bin/python -m tracker.test_ingest
"""
from tracker.ingest import ISTANBUL, dedupe, elim_reason, location_ok, min_years, norm, short_location, work_mode_of

AVOID = ["Frontend", "Mobile Developer", "IOS Developer", "Senior Positions"]


def job(title="Data Analyst", location="Bursa", work_mode="ofis", experience=None):
    return {"title": title, "location": location, "work_mode": work_mode, "experience": experience}


def test_norm():
    assert norm("Tekirdağ") == "tekirdag"
    assert norm("Süleymanpaşa") == "suleymanpasa"
    assert norm("IOS Developer") == "ios developer"
    assert norm("İstanbul") == norm("Istanbul") == "istanbul"
    assert norm("ÇÖĞÜŞ ıi") == "cogus ii"


def test_min_years():
    # aralık
    assert min_years("2 - 6 yıl arası") == 2
    assert min_years("3 - 25 yıl arası") == 3
    assert min_years("0 - 2 yıl arası") == 0
    # "en az X yıl"
    assert min_years("En az 3 yıl tecrübeli") == 3
    assert min_years("En az 1 yıl tecrübeli") == 1
    # tecrübesiz kabul edenler
    assert min_years("Tecrübeli / Tecrübesiz") == 0
    assert min_years("Tecrübesiz") == 0
    assert min_years("En fazla 2 yıl tecrübeli") == 0
    # sayı yok / boş -> bilinmiyor
    assert min_years("Tecrübeli") is None
    assert min_years(None) is None
    assert min_years("") is None


def test_experience_filter():
    assert elim_reason(job(experience="2 - 6 yıl arası"), AVOID) is None
    assert elim_reason(job(experience="Tecrübeli / Tecrübesiz"), AVOID) is None
    assert elim_reason(job(experience=None), AVOID) is None  # bilinmiyorsa elenmez
    assert elim_reason(job(experience="Tecrübeli"), AVOID) is None
    assert elim_reason(job(experience="3 - 25 yıl arası"), AVOID) == "tecrübe: 3 - 25 yıl arası"
    assert elim_reason(job(experience="En az 3 yıl tecrübeli"), AVOID) == "tecrübe: En az 3 yıl tecrübeli"


def test_location():
    assert location_ok("Tekirdağ (Çerkezköy)", "ofis")
    assert location_ok("Bursa (Gemlik)", "ofis")
    assert location_ok("BURSA", "ofis")
    assert location_ok("İstanbul(Asya), İstanbul(Avr.)", "hibrit")
    assert location_ok("İstanbul(Avr.)", "belirsiz")
    assert not location_ok("İstanbul(Avr.)", "ofis")
    assert location_ok("Ankara, İzmir", "remote")
    assert not location_ok("Ankara", "hibrit")
    assert not location_ok("Kocaeli", "hibrit")
    assert location_ok("Ankara, Bursa, İstanbul(Avr.)", "ofis")  # şehirlerden biri yeter
    assert not location_ok(None, "ofis")
    # ASCII yazımlar ve ilçeler
    assert location_ok("Istanbul, Türkiye", "hibrit")
    assert location_ok("Çorlu", "ofis")
    assert location_ok("Tekirdag", "ofis")
    assert location_ok("Nilüfer, Bursa", "ofis")
    assert location_ok("İnegöl", "ofis")
    assert not location_ok("Sarayköy", "ofis")  # Denizli; 'Saray' kelime olarak eşleşmeli
    # İstanbul ilçeleri (LinkedIn şehir yazmadan veriyor)
    assert location_ok("Ümraniye", "hibrit")
    assert not location_ok("Kağıthane", "ofis")
    assert location_ok("Esenler", "belirsiz")
    assert len(ISTANBUL) == 40  # il adı + 39 ilçe


def test_title_rules():
    assert elim_reason(job(title="Senior Data Scientist"), AVOID) == "kıdemli pozisyon"
    assert elim_reason(job(title="Kıdemli Yazılım Geliştirme Uzmanı"), AVOID) == "kıdemli pozisyon"
    assert elim_reason(job(title="Sr. Python Developer"), AVOID) == "kıdemli pozisyon"
    assert elim_reason(job(title="Team Lead"), AVOID) == "kıdemli pozisyon"
    assert elim_reason(job(title="Leadership Program Analyst"), AVOID) is None  # 'lead' kelime değil
    assert elim_reason(job(title="Frontend Developer"), AVOID) == "avoid: Frontend"
    assert elim_reason(job(title="iOS Developer"), AVOID) == "avoid: IOS Developer"


def test_manager_titles():
    assert elim_reason(job(title="Growth Manager MENAT+"), AVOID) == "kıdemli pozisyon"
    assert elim_reason(job(title="Assistant Manager - Data"), AVOID) == "kıdemli pozisyon"
    assert elim_reason(job(title="Araştırma Geliştirme / Arge Müdürü"), AVOID) == "kıdemli pozisyon"
    assert elim_reason(job(title="Müdür Yardımcısı"), AVOID) == "kıdemli pozisyon"
    assert elim_reason(job(title="Bölge Satış Yöneticisi"), AVOID) == "kıdemli pozisyon"
    assert elim_reason(job(title="Ipk Yöneticisi"), AVOID) == "kıdemli pozisyon"
    # kalması gerekenler
    assert elim_reason(job(title="Project Management Assistant"), AVOID) is None
    assert elim_reason(job(title="Data Management Analyst"), AVOID) is None
    assert elim_reason(job(title="Veri Analitiği Müdürlüğü Uzmanı"), AVOID) is None  # birim adı


def test_work_mode_from_title():
    assert work_mode_of({"title": "Data Engineer - Remote", "work_mode": "belirsiz"}) == "remote"
    assert work_mode_of({"title": "Sr. Data Analyst (Remote)", "work_mode": "belirsiz"}) == "remote"
    assert work_mode_of({"title": "Data Analyst", "work_mode": None}) == "belirsiz"
    assert work_mode_of({"title": "Data Analyst", "work_mode": "belirsiz"}) == "belirsiz"
    # ilanda yazan şekil başlıktan önce gelir
    assert work_mode_of({"title": "Data Engineer - Remote", "work_mode": "hibrit"}) == "hibrit"
    # başlıktan remote gelince konum filtresi geçer
    j = job(title="Data Engineer - Remote", location="Kocaeli", work_mode="belirsiz")
    assert elim_reason({**j, "work_mode": work_mode_of(j)}, AVOID) is None


def test_short_location():
    assert short_location("Bursa (Osmangazi)") == "Bursa (Osmangazi)"
    assert short_location("İstanbul, Türkiye") == "İstanbul, Türkiye"
    assert short_location("Adana, Ankara, Bursa") == "Adana, Ankara +1"
    assert short_location("Adana, Afyon, Aksaray, Ankara, Antalya") == "Adana, Afyon +3"
    assert short_location(None) == "-"
    assert short_location("") == "-"


def test_dedupe():
    raw = [
        {"source": "kariyer.net", "external_id": "4603469", "title": "Digital Cloud Platforms Software Developer",
         "company": "Turkcell ve Grup Şirketleri"},
        {"source": "kariyer.net", "external_id": "4562739", "title": "Digital Cloud Platforms Software Developer",
         "company": "Turkcell ve Grup Sirketleri"},  # aynı ilan, farklı numara (ve ASCII yazım)
        {"source": "kariyer.net", "external_id": "4603469", "title": "Başka Başlık", "company": "Turkcell"},
        {"source": "kariyer.net", "external_id": "1", "title": "Data Analyst", "company": "Turkcell"},
    ]
    out = dedupe(raw)
    assert [j["external_id"] for j in out] == ["4603469", "1"]
    assert out[0]["dedup_key"] == "digital cloud platforms software developer|turkcell ve grup sirketleri"


def test_intern():
    assert elim_reason(job(title="Yapay Zeka Stajyeri"), AVOID) == "staj pozisyonu"
    assert elim_reason(job(title="Uzun Dönem Stajyer"), AVOID) == "staj pozisyonu"
    assert elim_reason(job(title="Yaz Stajı Programı"), AVOID) == "staj pozisyonu"
    assert elim_reason(job(title="Data Science Intern"), AVOID) == "staj pozisyonu"
    assert elim_reason(job(title="Internship Program - AI"), AVOID) == "staj pozisyonu"
    # kalması gerekenler
    assert elim_reason(job(title="Argela Genç Yetenek"), AVOID) is None
    assert elim_reason(job(title="Graduate Program - Data"), AVOID) is None
    assert elim_reason(job(title="MT Programı"), AVOID) is None
    assert elim_reason(job(title="International Data Analyst"), AVOID) is None
    assert elim_reason(job(title="Internal Audit Analyst"), AVOID) is None


def test_linkedin_experience():
    # LinkedIn'den hep arama filtresinin seviyesi gelir; sayı yok, elenmez
    assert min_years("Giriş seviyesi") is None
    assert elim_reason(job(experience="Giriş seviyesi"), AVOID) is None


def test_multiple_reasons():
    r = elim_reason(job(title="Senior Frontend Dev", location="Ankara", experience="5 - 10 yıl arası"), AVOID)
    assert r == "konum: Ankara / ofis; tecrübe: 5 - 10 yıl arası; kıdemli pozisyon; avoid: Frontend"


if __name__ == "__main__":
    tests = [f for name, f in dict(globals()).items() if name.startswith("test_")]
    for t in tests:
        t()
        print("OK", t.__name__)
    print(f"{len(tests)} test geçti")
