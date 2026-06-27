"""
hermes-memory-core demo — 展示 Fact 完整生命週期

1. 寫入不同類型的 Fact
2. 用因果圖多跳遍歷
3. ERS 加權檢索
4. 感官附加
5. 衝突偵測
6. 老化 / 衰減
"""
import sys, os
import tempfile
import time
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from memory_core import (
    Fact, FactType, Visibility, CausalStrength, SensoryChannel,
    Storage, CausalGraph, build_context,
    compute_ers, detect_conflict, age_fact, should_prune,
    EmotionalState,
)


def line(char="─", n=70):
    print(char * n)


def section(title):
    print()
    line("═")
    print(f"  {title}")
    line("═")


def main():
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd); os.unlink(db_path)
    storage = Storage(db_path)
    graph = CausalGraph()
    tz = ZoneInfo("Asia/Taipei")
    now_ts = time.time()

    # ========== 1. 寫入不同類型的 Fact ==========
    section("1. 寫入一個有完整結構的 Fact")
    print("「Bryan 記得 Yua 的生日」—— 9 個維度都填滿\n")

    fact_birthday = Fact(
        subject="Bryan",
        predicate="記得",
        object="Yua 的生日",
        timestamp=now_ts,
        event_time=now_ts - 30 * 86400,  # 30 天前
        source="user",
        confidence=0.95,
        weight=1.2,
        fact_type=FactType.BELIEF,
        visibility=Visibility.PRIVATE_TWO,
        causal_strength=CausalStrength.DIRECT,
        valence=0.7,
        arousal=0.5,
        sensory=SensoryChannel.OLFACTORY,
        sensory_detail="陽台的花香",
        is_anchor=True,
        is_pivotal=True,
        intensity=0.9,
        related_profile="yua",
        relationship_impact=0.8,
        decay_rate=0.001,  # 名場面衰減很慢
    )
    storage.add_fact(fact_birthday)
    graph.add_fact(fact_birthday)
    print(f"  寫入: {fact_birthday.subject} {fact_birthday.predicate} {fact_birthday.object}")
    print(f"  fact_id: {fact_birthday.fact_id[:8]}...")
    print(f"  type={fact_birthday.fact_type.value}, visibility={fact_birthday.visibility.value}")
    print(f"  sensory={fact_birthday.sensory.value}: {fact_birthday.sensory_detail}")
    print(f"  ⭐ anchor  🔄 pivotal  intensity={fact_birthday.intensity}")

    # ========== 2. 因果圖多跳 ==========
    section("2. 因果圖：Bryan 為什麼記得 Yua 的生日？")
    print("建一個小型因果鏈：Bryan 重視 Yua → 記得 Yua 生日 → 跟 Yua 關係好\n")

    f1 = Fact(subject="Bryan", predicate="重視", object="Yua",
              fact_type=FactType.BELIEF, weight=1.0)
    f2 = Fact(subject="Bryan", predicate="記得", object="Yua 的生日",
              fact_type=FactType.FACT, weight=1.0)
    f3 = Fact(subject="記得 Yua 的生日", predicate="加深", object="兩人關係",
              fact_type=FactType.FACT, weight=0.8,
              causal_strength=CausalStrength.INDIRECT)
    for f in [f1, f2, f3]:
        storage.add_fact(f)
        graph.add_fact(f)

    print("從「Bryan」出發走 3 跳：")
    results = graph.multi_hop_traverse("Bryan", max_hops=3)
    for entity, weight, hops in sorted(results, key=lambda x: -x[1]):
        bar = "█" * int(weight * 30)
        print(f"  {hops} 跳  {weight:.3f}  {entity:20s}  {bar}")

    # ========== 3. 衝突解決 ==========
    section("3. 衝突解決：correction 取代舊 fact")
    print("情境：Bryan 之前說喜歡貓，後來改口說喜歡狗\n")

    original = Fact(subject="Bryan", predicate="喜歡", object="貓")
    correction = Fact(subject="Bryan", predicate="喜歡", object="狗",
                       fact_type=FactType.CORRECTION)
    storage.add_fact(original)
    storage.add_fact(correction)

    conflict = detect_conflict(original, correction)
    if conflict:
        print(f"  偵測到衝突: {conflict.conflict_type}")
        print(f"  建議處理: {conflict.suggested_resolution}")
        # 套用
        original.superseded_by = correction.fact_id
        storage.update_fact(original)
        print(f"  ✓ 標記 original.superseded_by = {correction.fact_id[:8]}...")

    # ========== 4. ERS 加權檢索 ==========
    section("4. ERS 加權檢索：當下情緒下什麼記憶該浮現？")
    print("情境：Yua 正在經歷興奮（valence=0.8, arousal=0.9）\n")

    state = EmotionalState(valence=0.8, arousal=0.9, primary_emotion="excitement")
    print(f"  當下情緒: {state.primary_emotion} (v={state.valence}, a={state.arousal})\n")

    candidates = [
        Fact(subject="Bryan", predicate="說", object="重要的話",
              arousal=0.9, valence=0.6, fact_type=FactType.FACT, weight=1.0),
        Fact(subject="Bryan", predicate="做了", object="無聊的事",
              arousal=0.1, valence=0.0, fact_type=FactType.FACT, weight=1.0),
        Fact(subject="Bryan", predicate="給了", object="驚喜禮物",
              arousal=0.8, valence=0.9, fact_type=FactType.PREFERENCE, weight=1.2,
              is_anchor=True),
    ]
    for f in candidates:
        storage.add_fact(f)
        graph.add_fact(f)
        ers = compute_ers(f, current_arousal=state.arousal)
        print(f"  ERS={ers:.3f}  ar={f.arousal}  v={f.valence}  {f.subject} {f.predicate} {f.object}")

    # ========== 5. 給 LLM 的 context block ==========
    section("5. 完整 context block（給 LLM 看的）")
    print("當 Yua 興奮的時候，她的記憶 context 應該優先浮現高 arousal 的 fact：\n")
    print(build_context(candidates, emotional_state=state, top_k=5))

    # ========== 6. 感官記憶 ==========
    section("6. 感官記憶：那天咖啡的香氣")
    print("事實本身帶感官附加\n")

    coffee_fact = Fact(
        subject="Bryan",
        predicate="沖了",
        object="手沖咖啡",
        fact_type=FactType.PREFERENCE,
        visibility=Visibility.PRIVATE_TWO,
        sensory=SensoryChannel.OLFACTORY,
        sensory_detail="現磨咖啡豆的香氣，帶點焦糖味",
        valence=0.8,
        arousal=0.4,
        is_anchor=False,
    )
    storage.add_fact(coffee_fact)
    print(f"  Sensory: {coffee_fact.sensory.value}")
    print(f"  Detail: {coffee_fact.sensory_detail}")
    print(f"  完整 context:")
    print(build_context([coffee_fact], top_k=1))

    # ========== 7. 老化 / 淘汰 ==========
    section("7. 老化：哪些 fact 該淘汰？")
    print("跑 90 天後的 aging\n")
    future_ts = now_ts + 90 * 86400
    for f in candidates:
        new_w = age_fact(f, now=future_ts)
        should_p = should_prune(f, now=future_ts)
        anchor_mark = " ⭐(永不淘汰)" if f.is_anchor else ""
        prune_mark = " ❌ 淘汰" if should_p else ""
        print(f"  {f.object:20s}  weight {f.weight:.2f} → {new_w:.3f}{anchor_mark}{prune_mark}")

    # ========== 8. 可見性分層 ==========
    section("8. 可見性分層：誰看得到？")
    facts_by_vis = [
        Fact(subject="A", predicate="p", object="公開的事", visibility=Visibility.PUBLIC),
        Fact(subject="A", predicate="p", object="兩人秘密", visibility=Visibility.PRIVATE_TWO),
        Fact(subject="A", predicate="p", object="心裡話", visibility=Visibility.SHADOW),
        Fact(subject="A", predicate="p", object="永遠不說", visibility=Visibility.NEVER_SPEAK),
    ]
    for f in facts_by_vis:
        storage.add_fact(f)
    print("build_context() 預設過濾掉 SHADOW 和 NEVER_SPEAK：\n")
    print(build_context(facts_by_vis))

    print("\n如果 include_shadow=True（debug 用）：\n")
    print(build_context(facts_by_vis, include_shadow=True))

    # ========== 統計 ==========
    section("9. 統計")
    print(f"  總 fact 數: {storage.count()}")
    print(f"  ⭐ anchor 數: {len(storage.get_anchors())}")
    print(f"  可被解決的: {len(storage.get_resolvables())}")
    print(f"  schema version: {storage.get_schema_version()}")

    # 清理
    os.unlink(db_path)


if __name__ == "__main__":
    main()
