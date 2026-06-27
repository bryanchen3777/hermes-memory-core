# hermes-memory-core

> Structured memory core for AI agents — the unified foundation beneath all your memory systems.

把 `yua-memory` / `hermes-sage-memory` / `shared-group-memory` 統一在一個結構化核心之上。

## 設計目標

> 「agent 對同一件事不該有兩套事實；可見性、情緒、因果、感官應該是 fact 的一級維度，不該散落在不同 DB。」

- **結構化但保留 LLM 彈性**：必要欄位用 enum，自然語描述用 free text
- **9 種 FactType**：cover 90% 場景又不會 enum 膨脹
- **6 個可見性層級**：取代原本簡化的 recipient 模型
- **完整時序**：timestamp + event_time，誰記的 vs 什麼時候發生的
- **情緒 + 感官**：不是 metadata，是事實本身的一部分
- **因果圖**：NetworkX 支援多跳推理

## 安裝

```bash
pip install hermes-memory-core
```

或從 GitHub：

```bash
pip install git+https://github.com/bryanchen3777/hermes-memory-core.git
```

## 快速開始

```python
from memory_core import Fact, FactType, Visibility, CausalStrength, SensoryChannel
from memory_core.storage import Storage
from memory_core.emotional import compute_ers

# 建立一個有結構的事實
fact = Fact(
    subject="Bryan",
    predicate="喜歡",
    object="不加糖的黑咖啡",
    fact_type=FactType.PREFERENCE,
    visibility=Visibility.PUBLIC,
    causal_strength=CausalStrength.DIRECT,
    valence=0.6,
    arousal=0.3,
    sensory=SensoryChannel.OLFACTORY,
    sensory_detail="手沖咖啡的香氣",
    intensity=0.7,
    is_anchor=True,
)
# (fact.fact_id 自動生成)

# 寫入 SQLite
storage = Storage("~/.hermes/yua.db")
storage.add_fact(fact)

# ERS 加權（高 arousal 記憶被優先召回）
ers = compute_ers(fact, current_arousal=0.5)
# ers > 0.5 表示高喚起時應該優先看到
```

## Fact 結構

| 維度 | 欄位 | 範例 |
|---|---|---|
| 識別 | `fact_id` | 自動 UUID |
| 內容 | `subject, predicate, object` | "Bryan", "喜歡", "黑咖啡" |
| 時間 | `timestamp, event_time` | 記錄時間 vs 事件時間 |
| 來源 | `source, confidence, weight` | 'user', 0.95, 1.2 |
| 類型 | `fact_type` | enum: fact/preference/belief/regret/... |
| 可見性 | `visibility` | enum: public/group/private_two/... |
| 因果 | `causal_strength` | enum: direct/indirect/associative/temporal |
| 情緒 | `valence, arousal` | -1~1, 0~1 |
| 感官 | `sensory, sensory_detail` | 通道 + 自由描述 |
| 重要性 | `is_anchor, is_pivotal, intensity` | 三層重要性 |
| 關係 | `related_profile, relationship_impact` | 涉及誰、影響多大 |
| 演化 | `merged_from, superseded_by, decay_rate` | 合併/取代/衰減 |

## 9 種 FactType

| Type | 語意 | 範例 |
|---|---|---|
| `fact` | 一般事實 | "Bryan 在 Software Inc 工作" |
| `preference` | 偏好 | "Bryan 喜歡不加糖的黑咖啡" |
| `belief` | 信念 | "Yua 覺得自己不擅表達情緒" |
| `regret` | 遺憾 | "Yua 後悔那天沒有回 Bryan 的訊息" |
| `apology_owed` | 欠道歉 | "Ram 還沒跟 Rem 道歉那天的事" |
| `broken_promise` | 違背承諾 | "Bryan 答應要來但放鴿子" |
| `anticipation` | 期待 | "Rem 期待下週跟 Bryan 見面" |
| `rumor` | 傳聞 | "聽說 Aqua 跟 Akane 在交往" |
| `correction` | 修正 | "Bryan 之前說討厭貓，後來改口" |
| `unclassified` | 預設 escape hatch | LLM 判斷不了時 |

## 6 種 Visibility

| Visibility | 誰能讀 | 範例 |
|---|---|---|
| `public` | 所有人 | "Bryan 在科技業" |
| `group` | 群組成員 | 群組聊天中的事 |
| `private_two` | Bryan + 該 agent | 兩人私聊的內容 |
| `private_to_profile` | 該 agent 自己 | 該 agent 自己的日記 |
| `shadow` | monologue 才能提到 | SoulDistillery 的 Shadow Core |
| `never_speak` | 沒人能讀 | 內心最深的秘密 |

## 設計原則

1. **不加太多 enum** — 9 種 FactType 是平衡點，加越多 LLM 寫入摩擦越大
2. **保留 free text 空間** — `sensory_detail` 不拆欄位，讓 LLM 自己描述
3. **event_time 必填** — 沒有「什麼時候發生的事實」記憶會失真
4. **is_anchor 永不被稀釋** — 名場面的歸宿
5. **relationship_impact** — 任何事實都該問「這對關係的影響是什麼？」

## 跑測試

```bash
python run_tests.py
```

## 跑 demo

```bash
python demos/demo.py
```

## 與 hermes-presence 整合

`hermes-presence/temporal_awareness` 提供時間感知；`hermes-presence/inner_life` 提供活動記錄。
兩個 library 的資料可以**直接用** hermes-memory-core 存：

```python
from memory_core import Fact, FactType
from temporal_awareness import naturalize_duration

# 從 inner_life 的活動生成 fact
activity = inner_life_storage.get_recent_activities("yua", hours=24)[0]
fact = Fact(
    subject="Yua",
    predicate="今天做了",
    object=activity["title"],
    fact_type=FactType.FACT,
    timestamp=activity["ts"],
    event_time=activity["ts"],
    visibility=Visibility.PRIVATE_TO_PROFILE,
    source="inner_life",
)
memory_core_storage.add_fact(fact)
```

## Roadmap

- [x] Schema foundation: 9 FactTypes + 6 Visibilities
- [x] SQLite storage with migration support
- [x] ERS (Emotional Resonance Score)
- [x] Causal graph with multi-hop traversal
- [ ] Yua-memory adapter
- [ ] Hermes-sage-memory adapter
- [ ] Shared-group-memory adapter
- [ ] Consolidation policy (decay/merge/prune)

## License

MIT © 2026 Bryan (Chung Cheng Chen)
