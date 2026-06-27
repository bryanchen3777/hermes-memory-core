"""
evolution.py — 演化邏輯

- 老化（aging）：根據 decay_rate 衰減 weight
- 合併（merge）：相似 fact 合併
- 衝突解決（conflict）：antonym 偵測 + supersede
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from .models import Fact
from .enums import FactType


# 反義 predicate 對
ANTONYM_PAIRS_ZH = [
    ("喜歡", "討厭"),
    ("討厭", "喜歡"),
    ("愛", "恨"),
    ("恨", "愛"),
    ("信任", "懷疑"),
    ("懷疑", "信任"),
    ("快樂", "悲傷"),
    ("悲傷", "快樂"),
    ("記得", "忘記"),
    ("忘記", "記得"),
    ("想去", "不想去"),
    ("不想去", "想去"),
    ("是", "不是"),
    ("不是", "是"),
]


@dataclass
class ConflictReport:
    fact_a: Fact
    fact_b: Fact
    conflict_type: str  # 'antonym' | 'time_inversion' | 'value_mismatch'
    suggested_resolution: str  # 'keep_newer' | 'keep_higher_weight' | 'mark_supersede'


def detect_conflict(fact_a: Fact, fact_b: Fact) -> Optional[ConflictReport]:
    """
    偵測兩個 fact 是否衝突。

    規則：
    1. subject 相同 + predicate 互為反義
    2. subject/object 相同 + predicate 相同但 value 矛盾
    """
    if fact_a.fact_id == fact_b.fact_id:
        return None

    # 規則 1: subject 相同 + predicate 反義
    if fact_a.subject == fact_b.subject and fact_a.predicate == fact_b.predicate:
        for p1, p2 in ANTONYM_PAIRS_ZH:
            if (fact_a.predicate == p1 and fact_b.predicate == p2) or \
               (fact_a.object == p1 and fact_b.object == p2) or \
               (p1 in fact_a.object and p2 in fact_b.object):
                # 決定怎麼解決
                if fact_a.timestamp > fact_b.timestamp:
                    suggested = "keep_newer"
                elif fact_a.weight > fact_b.weight:
                    suggested = "keep_higher_weight"
                else:
                    suggested = "mark_supersede"
                return ConflictReport(
                    fact_a=fact_a,
                    fact_b=fact_b,
                    conflict_type="antonym",
                    suggested_resolution=suggested,
                )

    # 規則 2: 完全相同 SPO 但 fact_type 一個是 fact 一個是 correction
    if (fact_a.subject == fact_b.subject and
        fact_a.predicate == fact_b.predicate and
        fact_a.object != fact_b.object):
        if FactType.CORRECTION in (fact_a.fact_type, fact_b.fact_type):
            correction = fact_a if fact_a.fact_type == FactType.CORRECTION else fact_b
            original = fact_b if fact_a.fact_type == FactType.CORRECTION else fact_a
            correction.superseded_by = None
            original.superseded_by = correction.fact_id
            return ConflictReport(
                fact_a=correction,
                fact_b=original,
                conflict_type="value_mismatch",
                suggested_resolution="mark_supersede",
            )

    return None


def age_fact(fact: Fact, now: Optional[float] = None) -> float:
    """
    根據經過天數衰減 weight。

    Returns:
        新的 weight（如果低於閾值，建議丟棄）
    """
    if now is None:
        now = time.time()
    if fact.is_anchor:
        return fact.weight  # anchor 不衰減
    days = (now - fact.timestamp) / 86400
    if days <= 0:
        return fact.weight
    new_weight = fact.weight * (1 - fact.decay_rate) ** days
    return max(0.0, new_weight)


def should_prune(fact: Fact, threshold: float = 0.1, now: Optional[float] = None) -> bool:
    """判斷 fact 是否該被淘汰"""
    if fact.is_anchor:
        return False
    return age_fact(fact, now) < threshold
