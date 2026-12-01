"""score.py testleri. Postgres ve LLM gerekmez.

Çalıştır: .venv/bin/python -m tracker.test_score
"""
from tracker.score import matches_for_batch


def test_matches_for_batch():
    batch = [{"id": 5}, {"id": 6}]
    matches = [
        {"job_id": 6, "score": 80},
        {"job_id": 99, "score": 70},  # gruptaki bir id değil
        {"job_id": 6, "score": 10},   # aynı id ikinci kez
        {"job_id": 5, "score": 50},
    ]
    assert matches_for_batch(matches, batch) == [{"job_id": 6, "score": 80}, {"job_id": 5, "score": 50}]
    assert matches_for_batch([], batch) == []


if __name__ == "__main__":
    test_matches_for_batch()
    print("OK test_matches_for_batch")
