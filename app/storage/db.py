"""SQLite locale: cronologia chat, run, file letti, impostazioni runtime.

Mai token o segreti qui: solo testo già oscurato e percorsi.
"""
from __future__ import annotations

import sqlite3
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS events(ts REAL, kind TEXT, text TEXT);
CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, ts REAL, repo TEXT,
    request TEXT, plan TEXT, status TEXT);
CREATE TABLE IF NOT EXISTS files_read(run_id INTEGER, path TEXT);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
"""


def connect(path: str) -> sqlite3.Connection:
    c = sqlite3.connect(path)
    c.executescript(SCHEMA)
    c.commit()
    return c


def log(c: sqlite3.Connection, kind: str, text: str) -> None:
    c.execute("INSERT INTO events(ts,kind,text) VALUES(?,?,?)", (time.time(), kind, text[:8000]))
    c.commit()


def history(c: sqlite3.Connection, limit: int = 200) -> list[tuple]:
    return c.execute("SELECT ts,kind,text FROM events ORDER BY ts DESC LIMIT ?",
                     (limit,)).fetchall()


def new_run(c: sqlite3.Connection, repo: str, request: str) -> int:
    cur = c.execute("INSERT INTO runs(ts,repo,request,status) VALUES(?,?,?,?)",
                    (time.time(), repo, request[:4000], "open"))
    c.commit()
    return int(cur.lastrowid)


def set_run(c: sqlite3.Connection, run_id: int, plan: str, status: str) -> None:
    c.execute("UPDATE runs SET plan=?,status=? WHERE id=?", (plan[:8000], status, run_id))
    c.commit()


def add_files_read(c: sqlite3.Connection, run_id: int, paths: list[str]) -> None:
    c.executemany("INSERT INTO files_read(run_id,path) VALUES(?,?)",
                  [(run_id, p) for p in paths])
    c.commit()


def set_setting(c: sqlite3.Connection, key: str, value: str) -> None:
    c.execute("INSERT INTO settings(key,value) VALUES(?,?) "
              "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
    c.commit()


def get_setting(c: sqlite3.Connection, key: str, default: str = "") -> str:
    row = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row[0] if row else default
