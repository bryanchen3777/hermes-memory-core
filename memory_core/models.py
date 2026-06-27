"""
models.py — 核心資料結構：Fact

18 欄位 + 6 enum 維度，結構化但保留 LLM 彈性。

設計原則：
- 必要語意邊界用 enum（FactType / Visibility / CausalStrength）
- 自然語描述用 free text（sensory_detail、merged_reason）
- 時間用 timestamp + event_time 區分
"""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field, asdict
from typing import Optional

from .enums import FactType, Visibility, CausalStrength, SensoryChannel


@dataclass
class Fact:
    """
    一個結構化的事實。

    18 個欄位，每個欄位有明確語意。
    必要欄位：subject, predicate, object
    其他都有預設值。
    """

    # === 識別 ===
    fact_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # === 內容（hermes-sage-memory 原有 S→P→O）===
    subject: str = ""
    predicate: str = ""
    object: str = ""

    # === 時間 ===
    timestamp: float = field(default_factory=time.time)        # 記錄到系統的時間
    event_time: Optional[float] = None                          # 事件實際發生時間

    # === 來源 ===
    source: str = "user"       # 'user' | 'inference' | 'correction' | 'llm' | 'inner_life'
    confidence: float = 1.0    # 0-1，多確定
    weight: float = 1.0        # 0-2，重要性

    # === 結構化擴充 ===
    fact_type: FactType = FactType.FACT
    visibility: Visibility = Visibility.PUBLIC
    causal_strength: CausalStrength = CausalStrength.DIRECT

    # === 情緒（從 yua-memory 學來）===
    valence: float = 0.0       # -1 (負面) ~ 1 (正面)
    arousal: float = 0.0       # 0 (平靜) ~ 1 (激動)

    # === 感官附加 ===
    sensory: Optional[SensoryChannel] = None
    sensory_detail: Optional[str] = None    # free text 描述

    # === 重要性標記 ===
    is_anchor: bool = False        # 永不被稀釋（名場面）
    is_pivotal: bool = False       # 關係轉捩點
    intensity: float = 0.5         # 0-1，影響力

    # === 關係 ===
    related_profile: Optional[str] = None     # 涉及哪個 agent
    relationship_impact: float = 0.0          # 對關係的影響 -1~1

    # === 演化 ===
    merged_from: Optional[list[str]] = None    # 從哪些 fact 合併
    superseded_by: Optional[str] = None        # 被哪個 fact 取代
    decay_rate: float = 0.01                   # 每天衰減多少 weight

    def to_dict(self) -> dict:
        """序列化成 dict（enums 自動轉字串）"""
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Fact":
        """反序列化（字串轉 enums）"""
        d = dict(d)
        if "fact_type" in d and isinstance(d["fact_type"], str):
            d["fact_type"] = FactType(d["fact_type"])
        if "visibility" in d and isinstance(d["visibility"], str):
            d["visibility"] = Visibility(d["visibility"])
        if "causal_strength" in d and isinstance(d["causal_strength"], str):
            d["causal_strength"] = CausalStrength(d["causal_strength"])
        if "sensory" in d and d["sensory"] is not None and isinstance(d["sensory"], str):
            d["sensory"] = SensoryChannel(d["sensory"])
        return cls(**d)

    def is_resolvable(self) -> bool:
        """這種 fact 是否可能被『解決』"""
        return self.fact_type.is_resolvable

    def is_speakable(self) -> bool:
        """LLM 可以把這個 fact 講出來嗎"""
        return self.visibility.is_speakable

    def involves_bryan(self) -> bool:
        """是否涉及 Bryan（決定要不要塞進對話 context）"""
        return self.visibility.involves_bryan
