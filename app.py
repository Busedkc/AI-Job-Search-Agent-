"""İlan takip arayüzü: Postgres `jobs` tablosu, her ilan tek satırlık kart.

Kullanım: .venv/bin/streamlit run app.py
"""
import html

import psycopg
import streamlit as st
from psycopg.rows import dict_row

from shared.config import DATABASE_URL
from tracker.ingest import SCHEMA, short_location

LOW_SCORE = 40  # bunun altındaki uygun ilanlar "Düşük puanlılar"a gider

# Gizlenmemiş ve süresi geçmemiş: deadline varsa o gün, yoksa ilk görülmeden 30 gün sonra düşer
ACTIVE = "NOT hidden AND COALESCE(deadline, first_seen + 30) >= CURRENT_DATE"
NEW = f"SELECT * FROM jobs WHERE {ACTIVE} AND elim_reason IS NULL AND NOT applied ORDER BY score DESC NULLS LAST, id"
ELIMINATED = f"SELECT * FROM jobs WHERE {ACTIVE} AND elim_reason IS NOT NULL ORDER BY id"
APPLIED = "SELECT * FROM jobs WHERE NOT hidden AND applied ORDER BY id"  # başvurulan ilan süresi geçse de kalır

# (buton yazısı, değişecek sütun, yeni değer)
APPLY = ("Başvurdum", "applied", True)
HIDE = ("İlgilenmiyorum", "hidden", True)
UNDO = ("Geri al", "applied", False)


# shortcut: bağlantı bir kez açılıyor; Postgres yeniden başlarsa Streamlit'i de yeniden başlat
@st.cache_resource
def connect():
    conn = psycopg.connect(DATABASE_URL, autocommit=True, row_factory=dict_row)
    conn.execute(SCHEMA)  # ingest'ten önce açılırsa tablo/hidden sütunu yine olsun
    return conn


def set_flag(job_id: int, column: str, value: bool) -> None:
    # column sadece yukarıdaki APPLY/HIDE/UNDO'dan gelir, kullanıcı girdisi değil
    connect().execute(f"UPDATE jobs SET {column} = %s WHERE id = %s", (value, job_id))


def card(job: dict, buttons: tuple = ()) -> None:
    """Tek satır: başlık (link), şirket, konum, tecrübe, çalışma şekli, puan ya da elenme sebebi, butonlar."""
    last_width = 3 if job["elim_reason"] else 1
    # buton sütunları "İlgilenmiyorum" sığacak kadar geniş; daha darda yazı "Başv…" diye kesiliyor
    cols = st.columns([4, 2, 1.5, 1.5, 1, last_width] + [2] * len(buttons), vertical_alignment="center")
    cols[0].markdown(f"[{job['title']}]({job['url']})")  # dış linkler yeni sekmede açılır
    cols[1].write(job["company"] or "-")
    # uzun listede ilk 2 şehir; tamamı üzerine gelince (title). Metin siteden geliyor, escape şart.
    full = html.escape(job["location"] or "-")
    cols[2].markdown(f'<span title="{full}">{html.escape(short_location(job["location"]))}</span>',
                     unsafe_allow_html=True)
    cols[3].write(job["experience"] or "-")
    cols[4].write(job["work_mode"])
    if job["elim_reason"]:
        cols[5].caption(job["elim_reason"])
    else:
        score = "-" if job["score"] is None else str(job["score"])
        cols[5].markdown(score, help=job["score_reason"])
    for col, (label, column, value) in zip(cols[6:], buttons):
        if col.button(label, key=f"{label}-{job['id']}"):
            set_flag(job["id"], column, value)
            st.rerun()


st.set_page_config(page_title="İş ilanları", layout="wide")
conn = connect()
new_tab, applied_tab = st.tabs(["Yeni ilanlar", "Başvurduklarım"])

with new_tab:
    jobs = conn.execute(NEW).fetchall()
    low = [j for j in jobs if j["score"] is not None and j["score"] < LOW_SCORE]
    good = [j for j in jobs if j not in low]
    if not good:
        st.caption("Yeni ilan yok.")
    for job in good:
        card(job, (APPLY, HIDE))
    # Başlıkta sayı yok: başlık değişirse açık expander tıklamadan sonra kapanıyor
    with st.expander("Düşük puanlılar"):
        for job in low:
            card(job, (APPLY, HIDE))
    with st.expander("Elenenler"):
        for job in conn.execute(ELIMINATED).fetchall():
            card(job)

with applied_tab:
    applied = conn.execute(APPLIED).fetchall()
    if not applied:
        st.caption("Henüz başvuru yok.")
    for job in applied:
        card(job, (UNDO,))
