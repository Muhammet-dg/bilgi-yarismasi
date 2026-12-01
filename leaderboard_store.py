"""Kalıcı Top 10 Liderlik Tablosu Yöneticisi (leaderboard.json)."""

from __future__ import annotations

import json
import os
from typing import Any

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LEADERBOARD_FILE = os.path.join(BASE_DIR, "leaderboard.json")

DEFAULT_RECORDS = [
    {"username": "BilgiUstasi", "score": 12450},
    {"username": "ZekaKaptani", "score": 11900},
    {"username": "SoruCanavari", "score": 11200},
    {"username": "AkilOyuncu", "score": 10850},
    {"username": "TurboZeka", "score": 7760},
]


def load_top10() -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if os.path.exists(LEADERBOARD_FILE):
        try:
            with open(LEADERBOARD_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                records = data
        except Exception:
            records = []

    if not records:
        records = [dict(r) for r in DEFAULT_RECORDS]
        save_top10(records)

    records.sort(key=lambda r: (-int(r.get("score", 0)), str(r.get("username", "")).lower()))
    ranked = []
    for idx, r in enumerate(records[:10], start=1):
        ranked.append({
            "rank": idx,
            "username": str(r.get("username", "-")),
            "score": int(r.get("score", 0)),
        })
    return ranked


def save_top10(records: list[dict[str, Any]]) -> None:
    try:
        clean = [
            {"username": str(r.get("username", "-")), "score": int(r.get("score", 0))}
            for r in records[:50]
        ]
        with open(LEADERBOARD_FILE, "w", encoding="utf-8") as f:
            json.dump(clean, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def record_scores(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Oyun bitiminde oyuncu puanlarını en yüksek skor tablosuna işler ve Top 10 döndürür."""
    current = load_top10()
    best_by_user: dict[str, int] = {r["username"]: int(r["score"]) for r in current}

    for row in entries:
        uname = str(row.get("username", "")).strip()
        score = int(row.get("score", 0))
        if not uname:
            continue
        if uname not in best_by_user or score > best_by_user[uname]:
            best_by_user[uname] = score

    merged = [{"username": u, "score": s} for u, s in best_by_user.items()]
    merged.sort(key=lambda r: (-r["score"], r["username"].lower()))
    save_top10(merged[:20])
    return load_top10()
