"""
storage.py — SQLite 持久化

設計：
- 單一 facts 表，schema v1
- Migration 框架（目前 v0→v1，未來 v1→v2）
- WAL 模式 + 索引
- 不依賴外部 ORM
"""
from __future__ import annotations

import json
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional, List

from .models import Fact
from .enums import FactType, Visibility, CausalStrength, SensoryChannel
from .validation import validate_fact, ValidationResult


SCHEMA_VERSION = 1


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS facts (
    fact_id            TEXT PRIMARY KEY,
    subject            TEXT NOT NULL,
    predicate          TEXT NOT NULL,
    object             TEXT NOT NULL,
    timestamp          REAL NOT NULL,
    event_time         REAL,

    source             TEXT NOT NULL DEFAULT 'user',
    confidence         REAL NOT NULL DEFAULT 1.0,
    weight             REAL NOT NULL DEFAULT 1.0,

    fact_type          TEXT NOT NULL DEFAULT 'fact',
    visibility         TEXT NOT NULL DEFAULT 'public',
    causal_strength    TEXT NOT NULL DEFAULT 'direct',

    valence            REAL NOT NULL DEFAULT 0.0,
    arousal            REAL NOT NULL DEFAULT 0.0,

    sensory            TEXT,
    sensory_detail     TEXT,

    is_anchor          INTEGER NOT NULL DEFAULT 0,
    is_pivotal         INTEGER NOT NULL DEFAULT 0,
    intensity          REAL NOT NULL DEFAULT 0.5,

    related_profile    TEXT,
    relationship_impact REAL NOT NULL DEFAULT 0.0,

    merged_from        TEXT,
    superseded_by      TEXT,
    decay_rate         REAL NOT NULL DEFAULT 0.01
);

-- 查詢索引
CREATE INDEX IF NOT EXISTS idx_facts_subject ON facts(subject);
CREATE INDEX IF NOT EXISTS idx_facts_predicate ON facts(predicate);
CREATE INDEX IF NOT EXISTS idx_facts_timestamp ON facts(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_facts_event_time ON facts(event_time DESC);
CREATE INDEX IF NOT EXISTS idx_facts_type ON facts(fact_type);
CREATE INDEX IF NOT EXISTS idx_facts_visibility ON facts(visibility);
CREATE INDEX IF NOT EXISTS idx_facts_anchor ON facts(is_anchor) WHERE is_anchor = 1;
CREATE INDEX IF NOT EXISTS idx_facts_related ON facts(related_profile) WHERE related_profile IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_facts_sensory ON facts(sensory) WHERE sensory IS NOT NULL;

CREATE TABLE IF NOT EXISTS schema_meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


# Migration 註冊表
MIGRATIONS = {
    # 0 -> 1: 初始 schema
    1: SCHEMA_SQL,
    # 未來範例：
    # 2: "ALTER TABLE facts ADD COLUMN new_field TEXT;",
}


class Storage:
    """SQLite 持久化層"""

    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _init_schema(self) -> None:
        with self._conn() as conn:
            # 取得目前版本
            conn.execute("CREATE TABLE IF NOT EXISTS schema_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            row = conn.execute("SELECT value FROM schema_meta WHERE key='version'").fetchone()
            current = int(row["value"]) if row else 0

            # 跑 migration
            for version in sorted(MIGRATIONS.keys()):
                if version > current:
                    conn.executescript(MIGRATIONS[version])
                    conn.execute(
                        "INSERT OR REPLACE INTO schema_meta VALUES ('version', ?)",
                        (str(version),),
                    )
            conn.commit()

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def get_schema_version(self) -> int:
        with self._conn() as conn:
            row = conn.execute("SELECT value FROM schema_meta WHERE key='version'").fetchone()
            return int(row["value"]) if row else 0

    # ===== CRUD =====

    def add_fact(self, fact: Fact, validate: bool = True) -> int:
        """
        新增一個 Fact。回傳 fact_id（int 0 表示新資料；用 fact.fact_id 拿 UUID）。
        如果 validate=True 且有 error，會 raise ValueError。
        """
        if validate:
            result: ValidationResult = validate_fact(fact)
            if not result.is_valid:
                raise ValueError(f"Invalid Fact: {result.errors}")

        with self._conn() as conn:
            conn.execute(
                """INSERT INTO facts (
                    fact_id, subject, predicate, object, timestamp, event_time,
                    source, confidence, weight,
                    fact_type, visibility, causal_strength,
                    valence, arousal,
                    sensory, sensory_detail,
                    is_anchor, is_pivotal, intensity,
                    related_profile, relationship_impact,
                    merged_from, superseded_by, decay_rate
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    fact.fact_id, fact.subject, fact.predicate, fact.object,
                    fact.timestamp, fact.event_time,
                    fact.source, fact.confidence, fact.weight,
                    fact.fact_type.value, fact.visibility.value, fact.causal_strength.value,
                    fact.valence, fact.arousal,
                    fact.sensory.value if fact.sensory else None,
                    fact.sensory_detail,
                    int(fact.is_anchor), int(fact.is_pivotal), fact.intensity,
                    fact.related_profile, fact.relationship_impact,
                    json.dumps(fact.merged_from) if fact.merged_from else None,
                    fact.superseded_by, fact.decay_rate,
                ),
            )
            conn.commit()
        return 0

    def get_fact(self, fact_id: str) -> Optional[Fact]:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM facts WHERE fact_id = ?", (fact_id,)).fetchone()
        return _row_to_fact(row) if row else None

    def update_fact(self, fact: Fact) -> bool:
        """整體覆蓋一個 fact"""
        with self._conn() as conn:
            cur = conn.execute(
                """UPDATE facts SET
                    subject=?, predicate=?, object=?, timestamp=?, event_time=?,
                    source=?, confidence=?, weight=?,
                    fact_type=?, visibility=?, causal_strength=?,
                    valence=?, arousal=?,
                    sensory=?, sensory_detail=?,
                    is_anchor=?, is_pivotal=?, intensity=?,
                    related_profile=?, relationship_impact=?,
                    merged_from=?, superseded_by=?, decay_rate=?
                WHERE fact_id=?""",
                (
                    fact.subject, fact.predicate, fact.object,
                    fact.timestamp, fact.event_time,
                    fact.source, fact.confidence, fact.weight,
                    fact.fact_type.value, fact.visibility.value, fact.causal_strength.value,
                    fact.valence, fact.arousal,
                    fact.sensory.value if fact.sensory else None,
                    fact.sensory_detail,
                    int(fact.is_anchor), int(fact.is_pivotal), fact.intensity,
                    fact.related_profile, fact.relationship_impact,
                    json.dumps(fact.merged_from) if fact.merged_from else None,
                    fact.superseded_by, fact.decay_rate,
                    fact.fact_id,
                ),
            )
            conn.commit()
        return cur.rowcount > 0

    def delete_fact(self, fact_id: str) -> bool:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM facts WHERE fact_id = ?", (fact_id,))
            conn.commit()
        return cur.rowcount > 0

    # ===== Query =====

    def get_facts_by_subject(self, subject: str, limit: int = 100) -> List[Fact]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM facts WHERE subject = ? ORDER BY timestamp DESC LIMIT ?",
                (subject, limit),
            ).fetchall()
        return [_row_to_fact(r) for r in rows]

    def get_facts_by_type(self, fact_type: FactType, limit: int = 100) -> List[Fact]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM facts WHERE fact_type = ? ORDER BY timestamp DESC LIMIT ?",
                (fact_type.value, limit),
            ).fetchall()
        return [_row_to_fact(r) for r in rows]

    def get_facts_by_visibility(self, visibility: Visibility, limit: int = 100) -> List[Fact]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM facts WHERE visibility = ? ORDER BY timestamp DESC LIMIT ?",
                (visibility.value, limit),
            ).fetchall()
        return [_row_to_fact(r) for r in rows]

    def get_anchors(self) -> List[Fact]:
        """取得所有永不被稀釋的 fact（名場面）"""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM facts WHERE is_anchor = 1 ORDER BY timestamp DESC"
            ).fetchall()
        return [_row_to_fact(r) for r in rows]

    def get_resolvables(self, include_resolved: bool = False) -> List[Fact]:
        """取得所有可被解決的 fact（regret / apology / 等）"""
        types = [t.value for t in FactType if t.is_resolvable]
        with self._conn() as conn:
            placeholders = ",".join(["?"] * len(types))
            rows = conn.execute(
                f"SELECT * FROM facts WHERE fact_type IN ({placeholders}) ORDER BY timestamp DESC",
                types,
            ).fetchall()
        return [_row_to_fact(r) for r in rows]

    def count(self) -> int:
        with self._conn() as conn:
            return conn.execute("SELECT COUNT(*) as c FROM facts").fetchone()["c"]


def _row_to_fact(row: sqlite3.Row) -> Fact:
    """把 sqlite row 轉成 Fact"""
    d = dict(row)
    return Fact(
        fact_id=d["fact_id"],
        subject=d["subject"],
        predicate=d["predicate"],
        object=d["object"],
        timestamp=d["timestamp"],
        event_time=d["event_time"],
        source=d["source"],
        confidence=d["confidence"],
        weight=d["weight"],
        fact_type=FactType(d["fact_type"]),
        visibility=Visibility(d["visibility"]),
        causal_strength=CausalStrength(d["causal_strength"]),
        valence=d["valence"],
        arousal=d["arousal"],
        sensory=SensoryChannel(d["sensory"]) if d["sensory"] else None,
        sensory_detail=d["sensory_detail"],
        is_anchor=bool(d["is_anchor"]),
        is_pivotal=bool(d["is_pivotal"]),
        intensity=d["intensity"],
        related_profile=d["related_profile"],
        relationship_impact=d["relationship_impact"],
        merged_from=json.loads(d["merged_from"]) if d["merged_from"] else None,
        superseded_by=d["superseded_by"],
        decay_rate=d["decay_rate"],
    )
