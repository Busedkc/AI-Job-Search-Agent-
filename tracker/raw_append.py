"""Taranan ilanları data/raw/<tarih>.json'a tekrarsız ekler.

Kullanım: .venv/bin/python -m tracker.raw_append data/raw/2026-11-26.json data/raw/_yeni.json
1. argüman: hedef dosya, 2. argüman: yeni ilanların listesi (JSON).
Aynı source + external_id ikinci kez yazılmaz. İki yol da data/raw/ içinde ve .json olmalı.
Başarıyla eklendikten sonra girdi dosyası silinir.
"""
import json
import pathlib
import sys
from datetime import date

RAW_DIR = (pathlib.Path(__file__).resolve().parent.parent / "data" / "raw").resolve()
FIELDS = ("source", "external_id", "url", "title", "company", "location",
          "work_mode", "experience", "deadline", "scraped_at")
REQUIRED = ("source", "external_id", "url", "title")
WORK_MODES = {"remote", "hibrit", "ofis", "belirsiz"}


def check_path(p: str) -> pathlib.Path:
    path = pathlib.Path(p).resolve()
    if path.parent != RAW_DIR or path.suffix != ".json":
        raise ValueError(f"yol data/raw/ içinde bir .json dosyası olmalı: {p}")
    return path


def append(path: pathlib.Path, new_jobs: list[dict]) -> int:
    jobs = json.loads(path.read_text()) if path.exists() else []
    seen = {(j["source"], j["external_id"]) for j in jobs}
    added = 0
    for j in new_jobs:
        missing = [f for f in REQUIRED if not j.get(f)]
        if missing:
            raise ValueError(f"eksik alan {missing}: {j}")
        if j.get("work_mode") not in WORK_MODES:
            j["work_mode"] = "belirsiz"
        j.setdefault("scraped_at", date.today().isoformat())
        job = {f: j.get(f) for f in FIELDS}  # bilinmeyen alanlar (ör. description) atılır
        key = (job["source"], job["external_id"])
        if key not in seen:
            jobs.append(job)
            seen.add(key)
            added += 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(jobs, ensure_ascii=False, indent=2))
    return added


def append_file(target: pathlib.Path, source: pathlib.Path) -> int:
    """source'taki ilanları target'a ekler, sonra source'u siler.

    Silinmezse bir sonraki taramada yazma başarısız olduğunda eski ilanlar tekrar eklenir.
    Hata olursa (bozuk JSON, eksik alan) source silinmez.
    """
    n = append(target, json.loads(source.read_text()))
    source.unlink()
    return n


if __name__ == "__main__":
    target, source = check_path(sys.argv[1]), check_path(sys.argv[2])
    if target == source:
        sys.exit("hedef ve girdi aynı dosya olamaz")
    n = append_file(target, source)
    print(f"{n} yeni ilan eklendi -> {target} (toplam {len(json.loads(target.read_text()))})")
