"""
graph.py — 因果圖多跳遍歷

從 hermes-sage-memory 的 NetworkX 設計取經，但簡化版：
- 不用外部 DB（in-memory graph）
- 多跳遍歷支援 causal_strength 加權
- 給 retrieval 模組用
"""
from __future__ import annotations

from collections import deque
from typing import Dict, List, Optional, Set, Tuple

import networkx as nx

from .models import Fact
from .enums import CausalStrength


class CausalGraph:
    """
    因果圖 — 把 facts 轉成有向多重圖

    節點：subject 或 object 字串
    邊：fact.fact_id，帶 (predicate, causal_strength, weight)
    """

    def __init__(self):
        self.graph = nx.MultiDiGraph()
        self._facts: Dict[str, Fact] = {}  # fact_id -> Fact

    def add_fact(self, fact: Fact) -> None:
        """加入一個 fact 進圖"""
        self._facts[fact.fact_id] = fact
        self.graph.add_edge(
            fact.subject,
            fact.object,
            key=fact.fact_id,
            fact_id=fact.fact_id,
            predicate=fact.predicate,
            strength=fact.causal_strength,
            weight=fact.weight * fact.causal_strength.traversal_weight,
        )

    def remove_fact(self, fact_id: str) -> bool:
        fact = self._facts.pop(fact_id, None)
        if not fact:
            return False
        if self.graph.has_edge(fact.subject, fact.object, key=fact_id):
            self.graph.remove_edge(fact.subject, fact.object, key=fact_id)
        return True

    def get_facts_about(self, entity: str) -> List[Fact]:
        """取得所有跟某個 entity 相關的 fact"""
        out: List[Fact] = []
        for fact_id, fact in self._facts.items():
            if fact.subject == entity or fact.object == entity:
                out.append(fact)
        return out

    def multi_hop_traverse(
        self,
        start: str,
        max_hops: int = 2,
        min_weight: float = 0.1,
    ) -> List[Tuple[str, float, int]]:
        """
        多跳 BFS 從 start 出發，回傳 (entity, weight, hops) 列表

        - 走過的事實取其 causal_strength.traversal_weight * fact.weight 累加
        - max_hops 控制深度
        - min_weight 過濾太弱的路徑
        """
        visited: Set[str] = {start}
        # (entity, current_weight, hops)
        # 初始 weight 為 1.0，每跳一次衰減 0.8（深度衰減）
        DEPTH_DECAY = 0.8
        queue: deque = deque([(start, 1.0, 0)])
        results: List[Tuple[str, float, int]] = []

        while queue:
            current, weight, hops = queue.popleft()
            if hops >= max_hops:
                continue
            # 從 current 出發的所有邊
            for _, neighbor, data in self.graph.out_edges(current, data=True):
                edge_weight = data.get("weight", 0.5)
                new_weight = weight * edge_weight * DEPTH_DECAY
                if new_weight < min_weight:
                    continue
                if neighbor not in visited:
                    visited.add(neighbor)
                    results.append((neighbor, new_weight, hops + 1))
                    queue.append((neighbor, new_weight, hops + 1))
                else:
                    # 已經訪問過，記下更高的權重
                    for i, (e, w, h) in enumerate(results):
                        if e == neighbor and new_weight > w:
                            results[i] = (neighbor, new_weight, hops + 1)

        return results

    def count_facts(self) -> int:
        return len(self._facts)

    def get_all_subjects(self) -> Set[str]:
        return set(self._facts.keys())  # placeholder, real impl below

    def get_entities(self) -> Set[str]:
        """所有 entity（subject + object）"""
        entities: Set[str] = set()
        for fact in self._facts.values():
            entities.add(fact.subject)
            entities.add(fact.object)
        return entities
