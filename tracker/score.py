"""Postgres'teki elenmemiş, puansız ilanları LangGraph puanlama node'u ile puanlar.

Kullanım: .venv/bin/python -m tracker.score
Puanlama mantığı search_graph.score + shared/scoring.py'de; burada sadece veritabanı okuma/yazma var.
Yarıda kesilirse tekrar çalıştırınca kalanlardan devam eder (her grup ayrı commit).
"""
import psycopg
from psycopg.rows import dict_row
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy

from langgraph_agent.context import Context
from langgraph_agent.search_graph import SearchState, score
from shared.config import DATABASE_URL

BATCH_SIZE = 10  # Groq free tier'da tek istekte çok ilan token limitine takılıyor

SELECT = """
SELECT id, title, company, location, work_mode, experience FROM jobs
WHERE elim_reason IS NULL AND score IS NULL
ORDER BY id
"""
UPDATE = "UPDATE jobs SET score = %s, score_reason = %s WHERE id = %s"


def build_score_graph():
    """search_graph'ın score node'u tek başına: ilanlar zaten Postgres'ten geliyor, arama adımı yok."""
    builder = StateGraph(SearchState, context_schema=Context)
    builder.add_node("score", score, retry_policy=RetryPolicy(max_attempts=5, initial_interval=2.0))
    builder.add_edge(START, "score")
    builder.add_edge("score", END)
    return builder.compile()


def matches_for_batch(matches: list[dict], batch: list[dict]) -> list[dict]:
    """LLM gruptaki olmayan bir id dönebilir; sadece bu gruptakiler, her id bir kez."""
    ids = {job["id"] for job in batch}
    result = []
    for m in matches:
        if m["job_id"] in ids:
            ids.remove(m["job_id"])
            result.append(m)
    return result


def score_all() -> None:
    graph = build_score_graph()
    context = Context()
    scored = []
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        jobs = conn.execute(SELECT).fetchall()
        titles = {job["id"]: job["title"] for job in jobs}
        for start in range(0, len(jobs), BATCH_SIZE):
            batch = jobs[start:start + BATCH_SIZE]
            result = graph.invoke({"jobs": batch}, context=context)
            for m in matches_for_batch(result["matches"], batch):
                conn.execute(UPDATE, (m["score"], m["reason"], m["job_id"]))
                scored.append(m)
            conn.commit()
    print(f"{len(scored)} ilan puanlandı")
    for m in sorted(scored, key=lambda m: m["score"], reverse=True):
        print(f"{m['score']:3}  {titles[m['job_id']]}")


if __name__ == "__main__":
    score_all()
