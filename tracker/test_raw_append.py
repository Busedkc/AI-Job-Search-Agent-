"""raw_append testleri. Geçici klasörde çalışır, data/raw'a dokunmaz.

Çalıştır: .venv/bin/python -m tracker.test_raw_append
"""
import json
import pathlib
import tempfile

from tracker.raw_append import append_file

JOB = {"source": "kariyer.net", "external_id": "1", "url": "https://x/1", "title": "Data Analyst",
       "work_mode": "ofis", "scraped_at": "2026-12-04"}


def test_append_file_removes_source():
    with tempfile.TemporaryDirectory() as d:
        target = pathlib.Path(d) / "2026-12-04.json"
        source = pathlib.Path(d) / "_yeni.json"
        source.write_text(json.dumps([JOB]))
        assert append_file(target, source) == 1
        assert not source.exists()
        assert [j["external_id"] for j in json.loads(target.read_text())] == ["1"]


def test_append_file_keeps_source_on_error():
    with tempfile.TemporaryDirectory() as d:
        target = pathlib.Path(d) / "2026-12-04.json"
        source = pathlib.Path(d) / "_yeni.json"
        source.write_text(json.dumps([{"source": "kariyer.net"}]))  # eksik alan
        try:
            append_file(target, source)
            raise AssertionError("ValueError bekleniyordu")
        except ValueError:
            pass
        assert source.exists()
        assert not target.exists()


def test_append_file_no_duplicates():
    with tempfile.TemporaryDirectory() as d:
        target = pathlib.Path(d) / "2026-12-04.json"
        source = pathlib.Path(d) / "_yeni.json"
        source.write_text(json.dumps([JOB]))
        append_file(target, source)
        source.write_text(json.dumps([JOB]))
        assert append_file(target, source) == 0
        assert len(json.loads(target.read_text())) == 1


if __name__ == "__main__":
    tests = [f for name, f in dict(globals()).items() if name.startswith("test_")]
    for t in tests:
        t()
        print("OK", t.__name__)
    print(f"{len(tests)} test geçti")
