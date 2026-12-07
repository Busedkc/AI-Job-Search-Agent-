"""li_to_json testleri.

Çalıştır: .venv/bin/python -m tracker.test_li_to_json
"""
from tracker.li_to_json import parse


def test_parse():
    text = "4321 ¦ Data «a» AI Analyst | Remote ¦ Acme ¦ Bursa, Türkiye ¦ hibrit\n\n"
    jobs = parse(text)
    assert len(jobs) == 1
    job = jobs[0]
    assert job["external_id"] == "4321"
    assert job["url"] == "https://www.linkedin.com/jobs/view/4321/"
    assert job["title"] == "Data & AI Analyst | Remote"
    assert job["company"] == "Acme"
    assert job["location"] == "Bursa, Türkiye"
    assert job["work_mode"] == "hibrit"
    assert job["experience"] == "Giriş seviyesi"


def test_bad_line():
    try:
        parse("4321 ¦ eksik satır")
    except ValueError:
        return
    raise AssertionError("ValueError bekleniyordu")


if __name__ == "__main__":
    tests = [f for name, f in dict(globals()).items() if name.startswith("test_")]
    for t in tests:
        t()
        print("OK", t.__name__)
    print(f"{len(tests)} test geçti")
