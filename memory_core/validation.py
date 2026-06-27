"""
validation.py — Fact schema 驗證

每次 add_fact 之前跑一次。回傳 ValidationResult 物件，列出所有問題。
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import List

from .models import Fact
from .enums import FactType


@dataclass
class ValidationResult:
    is_valid: bool = True
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def add_error(self, msg: str) -> None:
        self.errors.append(msg)
        self.is_valid = False

    def add_warning(self, msg: str) -> None:
        self.warnings.append(msg)

    def __bool__(self) -> bool:
        return self.is_valid


# 必要欄位長度上限（防止 LLM 寫出超長垃圾）
MAX_SUBJECT_LEN = 200
MAX_PREDICATE_LEN = 100
MAX_OBJECT_LEN = 500
MAX_SENSORY_DETAIL_LEN = 300
MAX_MERGED_REASON_LEN = 500


def validate_fact(fact: Fact) -> ValidationResult:
    """
    驗證一個 Fact 是否合法。

    Returns:
        ValidationResult — is_valid=False 表示有 error
    """
    r = ValidationResult()

    # 必要欄位
    if not fact.subject or not fact.subject.strip():
        r.add_error("subject cannot be empty")
    if not fact.predicate or not fact.predicate.strip():
        r.add_error("predicate cannot be empty")
    if not fact.object or not fact.object.strip():
        r.add_error("object cannot be empty")

    # 長度上限
    if len(fact.subject) > MAX_SUBJECT_LEN:
        r.add_error(f"subject too long ({len(fact.subject)} > {MAX_SUBJECT_LEN})")
    if len(fact.predicate) > MAX_PREDICATE_LEN:
        r.add_error(f"predicate too long ({len(fact.predicate)} > {MAX_PREDICATE_LEN})")
    if len(fact.object) > MAX_OBJECT_LEN:
        r.add_error(f"object too long ({len(fact.object)} > {MAX_OBJECT_LEN})")

    # 數值範圍
    if not 0.0 <= fact.confidence <= 1.0:
        r.add_error(f"confidence {fact.confidence} out of range [0, 1]")
    if not 0.0 <= fact.weight <= 2.0:
        r.add_error(f"weight {fact.weight} out of range [0, 2]")
    if not -1.0 <= fact.valence <= 1.0:
        r.add_error(f"valence {fact.valence} out of range [-1, 1]")
    if not 0.0 <= fact.arousal <= 1.0:
        r.add_error(f"arousal {fact.arousal} out of range [0, 1]")
    if not -1.0 <= fact.relationship_impact <= 1.0:
        r.add_error(f"relationship_impact {fact.relationship_impact} out of range [-1, 1]")
    if not 0.0 <= fact.intensity <= 1.0:
        r.add_error(f"intensity {fact.intensity} out of range [0, 1]")

    # 時間 sanity check
    if fact.timestamp <= 0:
        r.add_error(f"timestamp must be positive, got {fact.timestamp}")
    if fact.event_time is not None and fact.event_time > time.time() + 86400:
        r.add_warning(f"event_time is in the future: {fact.event_time}")

    # sensory 配套
    if fact.sensory is not None and fact.sensory_detail is None:
        r.add_warning("sensory channel set but sensory_detail is None")
    if fact.sensory is None and fact.sensory_detail is not None:
        r.add_warning("sensory_detail set but sensory channel is None")

    # is_anchor 配套
    if fact.is_anchor and fact.fact_type == FactType.UNCLASSIFIED:
        r.add_warning("is_anchor=True on unclassified fact (suspicious)")

    return r
