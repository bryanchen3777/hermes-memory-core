"""
emotional.py — 情緒相關

ERS (Emotional Resonance Score)：
當前喚起程度高時，優先召回有情緒標籤的 fact。
這是 yua-memory 的核心功能之一，移植過來。
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .models import Fact


@dataclass
class EmotionalState:
    """當下的情緒狀態"""
    valence: float   # -1 ~ 1
    arousal: float   # 0 ~ 1
    primary_emotion: str = ""  # 'joy' / 'sadness' / 'anger' / 'fear' / 'surprise' / 'disgust' / 'neutral'


# Russell Circumplex 的 8 個基本情緒
PRIMARY_EMOTIONS = {
    # (valence, arousal) -> emotion
    (1.0, 1.0): "excitement",
    (0.5, 0.8): "joy",
    (0.0, 0.5): "contentment",
    (-0.5, 0.3): "sadness",
    (-1.0, 0.8): "fear",
    (-0.7, 0.9): "anger",
    (0.0, 1.0): "surprise",
    (-0.5, 0.5): "disgust",
}


def classify_emotion(valence: float, arousal: float) -> str:
    """從 (valence, arousal) 找最接近的 Russell 情緒"""
    best = "neutral"
    best_dist = float("inf")
    for (v, a), emo in PRIMARY_EMOTIONS.items():
        d = math.sqrt((valence - v) ** 2 + (arousal - a) ** 2)
        if d < best_dist:
            best_dist = d
            best = emo
    return best


def compute_ers(fact: Fact, current_arousal: float = 0.5) -> float:
    """
    計算 ERS (Emotional Resonance Score)。

    高 arousal 的 fact 在高喚起狀態下被優先召回。
    低 arousal 的 fact 在平靜狀態下被優先召回。

    Returns:
        0-1, 越高越應該在當前情緒下被召回
    """
    if fact.fact_type.value in ("unclassified",):
        return 0.5  # 沒情緒標籤的預設中性

    # arousal 相似度：高 arousal fact 跟高 arousal 當下狀態共振
    arousal_match = 1.0 - abs(fact.arousal - current_arousal)

    # valence 一致性：負面 fact 在悲傷時優先
    # 但這裡做不對稱：valence 絕對值高（強烈情緒）更值得召回
    valence_intensity = abs(fact.valence)

    # 組合
    ers = 0.6 * arousal_match + 0.4 * valence_intensity
    return round(max(0.0, min(1.0, ers)), 3)


def weighted_ers(fact: Fact, current_state: EmotionalState) -> float:
    """
    更精細的 ERS — 結合 arousal + valence 相符度 + 情緒類型。
    """
    base_ers = compute_ers(fact, current_state.arousal)

    # 如果 fact 的 primary emotion 跟 current state 匹配，再加分
    fact_emotion = classify_emotion(fact.valence, fact.arousal)
    if fact_emotion == current_state.primary_emotion:
        base_ers += 0.15

    return round(min(1.0, base_ers), 3)
