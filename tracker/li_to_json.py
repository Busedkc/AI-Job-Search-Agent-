"""LinkedIn kart satırlarını raw_append'in okuyacağı JSON listesine çevirir.

Kullanım: .venv/bin/python -m tracker.li_to_json data/raw/_li.txt data/raw/_yeni.json
Girdi: linkedin.md (2) adımındaki satırlar, `id ¦ başlık ¦ şirket ¦ konum ¦ çalışma şekli`.
Araç engellediği için kaçışlı gelen karakterler (`«a»` = `&` vb.) geri çevrilir.
Başarıyla yazıldıktan sonra girdi dosyası silinir.
"""
import json
import pathlib
import sys
from datetime import date

from tracker.raw_append import check_path

UNESCAPE = {"«a»": "&", "«e»": "=", "«q»": "?", "«d»": "$", "«p»": "%"}


def unescape(s: str) -> str:
    for code, ch in UNESCAPE.items():
        s = s.replace(code, ch)
    return s


def parse(text: str) -> list[dict]:
    jobs = []
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = [unescape(p.strip()) for p in line.split("¦")]
        if len(parts) != 5:
            raise ValueError(f"5 alan bekleniyordu: {line}")
        job_id, title, company, location, work_mode = parts
        jobs.append({
            "source": "linkedin",
            "external_id": job_id,
            "url": f"https://www.linkedin.com/jobs/view/{job_id}/",
            "title": title,
            "company": company,
            "location": location,
            "work_mode": work_mode,
            "experience": "Giriş seviyesi",  # arama bu seviyeyle süzüldü; kartta yazmıyor
            "deadline": None,
            "scraped_at": date.today().isoformat(),
        })
    return jobs


if __name__ == "__main__":
    source = pathlib.Path(sys.argv[1]).resolve()
    target = check_path(sys.argv[2])
    if source.parent != target.parent:
        sys.exit("girdi de data/raw/ içinde olmalı")
    jobs = parse(source.read_text(encoding="utf-8"))
    target.write_text(json.dumps(jobs, ensure_ascii=False, indent=2))
    source.unlink()
    print(f"{len(jobs)} ilan -> {target}")
