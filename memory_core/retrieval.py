"""
retrieval.py — 給 LLM 的檢索

把多個維度（時間、情緒、因果、關係）整合成 LLM 看得懂的 context block。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from .models import Fact
from .emotional import compute_ers, EmotionalState
from .enums import Visibility


@dataclass
class RetrievalContext:
    """檢索結果的封裝"""
    facts: List[Fact] = field(default_factory=list)
    emotional_state: Optional[EmotionalState] = None
    include_shadow: bool = False    # 是否包含 SHADOW 可見性（debug 用）
    include_internal: bool = True   # 是否包含 agent 自己的事


def build_context(
    facts: List[Fact],
    emotional_state: Optional[EmotionalState] = None,
    include_shadow: bool = False,
    top_k: int = 10,
) -> str:
    """
    把 fact list 翻成 LLM 看得懂的 prompt block。

    規則：
    - 過濾掉 NEVER_SPEAK 可見性（永遠不講）
    - 過濾掉 SHADOW（除非 include_shadow=True）
    - PRIVATE_TO_PROFILE 預設包含（agent 自己的事）
    - 按 ERS 加權排序，取 top_k
    """
    # 過濾
    filtered: List[Fact] = []
    for f in facts:
        if f.visibility == Visibility.NEVER_SPEAK:
            continue
        if f.visibility == Visibility.SHADOW and not include_shadow:
            continue
        filtered.append(f)

    # 排序 by ERS
    if emotional_state is not None:
        from .emotional import weighted_ers
        filtered.sort(key=lambda f: weighted_ers(f, emotional_state), reverse=True)
    else:
        # 沒給情緒狀態就按 timestamp DESC + weight
        filtered.sort(key=lambda f: (f.weight, f.timestamp), reverse=True)

    top = filtered[:top_k]

    if not top:
        return "（沒有可用的記憶）"

    lines = ["【你的記憶 — 內部參考】"]
    if emotional_state is not None:
        emo = emotional_state.primary_emotion or "neutral"
        lines.append(f"你目前的情緒基調：{emo}（valence={emotional_state.valence:.2f}, arousal={emotional_state.arousal:.2f}）")
        lines.append("")

    for f in top:
        when = ""
        if f.event_time:
            import datetime
            from zoneinfo import ZoneInfo
            dt = datetime.datetime.fromtimestamp(f.event_time, tz=ZoneInfo("Asia/Taipei"))
            when = f"（{dt.strftime('%Y-%m-%d %H:%M')}）"
        line = f"  • {f.subject} {f.predicate} {f.object}{when}"
        # 感官附加
        if f.sensory and f.sensory_detail:
            line += f" [{f.sensory.value}: {f.sensory_detail}]"
        # 重要性
        if f.is_anchor:
            line += " ⭐"
        if f.is_pivotal:
            line += " 🔄"
        lines.append(line)
        # 情緒標籤
        if f.valence != 0 or f.arousal > 0.1:
            lines.append(f"      情緒：valence={f.valence:.2f}, arousal={f.arousal:.2f}")

    return "\n".join(lines)
