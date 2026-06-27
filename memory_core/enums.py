"""
enums.py — 統一列舉

所有結構化但有限選項的維度放這裡。
設計原則：9 個 FactType 是平衡點 ——
- 太少：失去語意邊界
- 太多：LLM 寫入摩擦、enum 膨脹
"""
from __future__ import annotations

from enum import Enum


class FactType(str, Enum):
    """
    事實類型 — 9 種核心 + 1 個 escape hatch

    Lifecycle 差異：
    - fact / preference / belief：永久存在
    - regret / apology_owed / broken_promise：可能隨時間被「解決」
    - anticipation：有截止日
    - rumor：可能升級成 fact 或被否定
    - correction：取代舊 fact
    - unclassified：LLM 判斷不了時
    """
    FACT = "fact"
    PREFERENCE = "preference"
    BELIEF = "belief"
    REGRET = "regret"
    APOLOGY_OWED = "apology_owed"
    BROKEN_PROMISE = "broken_promise"
    ANTICIPATION = "anticipation"
    RUMOR = "rumor"
    CORRECTION = "correction"
    UNCLASSIFIED = "unclassified"

    @property
    def is_resolvable(self) -> bool:
        """這種 type 是否可能被『解決』/『關閉』"""
        return self in (
            FactType.REGRET,
            FactType.APOLOGY_OWED,
            FactType.BROKEN_PROMISE,
            FactType.ANTICIPATION,
            FactType.RUMOR,
        )

    @property
    def is_persistent(self) -> bool:
        """這種 type 是否傾向長期存在"""
        return self in (
            FactType.FACT,
            FactType.PREFERENCE,
            FactType.BELIEF,
        )


class Visibility(str, Enum):
    """
    可見性分層 — 取代原本簡化的 recipient 模型

    6 個層級，覆蓋 SoulDistillery 的 Shadow Core 概念：
    - public: 所有人都能讀
    - group: 群組成員
    - private_two: Bryan + 該 agent
    - private_to_profile: 該 agent 自己
    - shadow: 只在 monologue 提到
    - never_speak: 永遠不對外講
    """
    PUBLIC = "public"
    GROUP = "group"
    PRIVATE_TWO = "private_two"
    PRIVATE_TO_PROFILE = "private_to_profile"
    SHADOW = "shadow"
    NEVER_SPEAK = "never_speak"

    @property
    def is_speakable(self) -> bool:
        """可以被 LLM 講出來"""
        return self not in (Visibility.SHADOW, Visibility.NEVER_SPEAK)

    @property
    def involves_bryan(self) -> bool:
        """是否涉及 Bryan（決定要不要塞進 agent-to-Bryan 對話）"""
        return self in (
            Visibility.PUBLIC,
            Visibility.GROUP,
            Visibility.PRIVATE_TWO,
        )


class CausalStrength(str, Enum):
    """
    因果強度 — 比 boolean 更細

    - direct: A → B 直接因果
    - indirect: A → X → B 經過中間節點
    - associative: A 跟 B 時常一起出現，但沒直接因果
    - temporal: 只是時間相近
    """
    DIRECT = "direct"
    INDIRECT = "indirect"
    ASSOCIATIVE = "associative"
    TEMPORAL = "temporal"

    @property
    def traversal_weight(self) -> float:
        """多跳遍歷時的權重"""
        return {
            CausalStrength.DIRECT: 1.0,
            CausalStrength.INDIRECT: 0.7,
            CausalStrength.ASSOCIATIVE: 0.4,
            CausalStrength.TEMPORAL: 0.2,
        }[self]


class SensoryChannel(str, Enum):
    """
    感官通道 — 記憶的感官附加

    不是 metadata，是事實本身的一部分。
    `sensory_detail` 用 free text 描述具體內容。
    """
    VISUAL = "visual"          # 視覺
    AUDITORY = "auditory"      # 聽覺
    OLFACTORY = "olfactory"    # 嗅覺
    TACTILE = "tactile"        # 觸覺
    EMOTIONAL = "emotional"    # 情緒（內在感官）
    SOMATIC = "somatic"        # 身體感（心跳、胃痛）

    @property
    def is_internal(self) -> bool:
        """內在感官 vs 外在感官"""
        return self in (SensoryChannel.EMOTIONAL, SensoryChannel.SOMATIC)
