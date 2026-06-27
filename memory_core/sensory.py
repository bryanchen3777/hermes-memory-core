"""
sensory.py — 感官標籤處理

fact 的感官附加不是 metadata，是事實本身的一部分。
這個模組提供「感官索引」與「感官相似 fact 查找」。
"""
from __future__ import annotations

from typing import List, Optional

from .models import Fact
from .enums import SensoryChannel


# 中英感官動詞
SENSORY_KEYWORDS_ZH = {
    SensoryChannel.VISUAL: ["看到", "看見", "眼前", "窗外", "陽光", "顏色", "明亮", "黑暗", "光"],
    SensoryChannel.AUDITORY: ["聽到", "聽見", "聲音", "音樂", "歌聲", "笑聲", "哭聲", "安靜", "吵"],
    SensoryChannel.OLFACTORY: ["聞到", "香味", "氣味", "香氣", "咖啡", "花", "泥土", "煙"],
    SensoryChannel.TACTILE: ["摸到", "觸感", "溫暖", "冰涼", "柔軟", "粗糙", "握", "抱"],
    SensoryChannel.EMOTIONAL: ["感覺", "感受", "心情", "心裡", "溫暖", "悲傷", "快樂", "寂寞"],
    SensoryChannel.SOMATIC: ["心跳", "胃痛", "頭痛", "手抖", "流淚", "發抖", "冒汗", "累"],
}


def detect_sensory_channel(text: str) -> Optional[SensoryChannel]:
    """
    從自然語文字偵測感官通道。
    簡單啟發式：關鍵字比對。
    """
    if not text:
        return None
    text_lower = text.lower()
    scores = {}
    for channel, keywords in SENSORY_KEYWORDS_ZH.items():
        scores[channel] = sum(1 for kw in keywords if kw in text or kw.lower() in text_lower)
    if not scores or max(scores.values()) == 0:
        return None
    return max(scores, key=scores.get)


def has_sensory_detail(fact: Fact) -> bool:
    """這個 fact 有感官附加嗎？"""
    return fact.sensory is not None or fact.sensory_detail is not None


def get_sensory_facts(facts: List[Fact], channel: SensoryChannel) -> List[Fact]:
    """從 fact list 中篩選特定感官通道"""
    return [f for f in facts if f.sensory == channel]
