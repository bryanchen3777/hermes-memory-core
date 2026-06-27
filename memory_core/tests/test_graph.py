"""
test_graph.py — 因果圖多跳遍歷
"""
import sys, os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))


class TestCausalGraph(unittest.TestCase):
    def test_empty_graph(self):
        from memory_core import CausalGraph
        g = CausalGraph()
        self.assertEqual(g.count_facts(), 0)

    def test_add_fact(self):
        from memory_core import CausalGraph, Fact
        g = CausalGraph()
        g.add_fact(Fact(subject="Bryan", predicate="是", object="工程師"))
        self.assertEqual(g.count_facts(), 1)

    def test_get_facts_about(self):
        from memory_core import CausalGraph, Fact
        g = CausalGraph()
        g.add_fact(Fact(subject="Bryan", predicate="是", object="工程師"))
        g.add_fact(Fact(subject="Bryan", predicate="住", object="台北"))
        g.add_fact(Fact(subject="Yua", predicate="記得", object="Bryan"))
        facts = g.get_facts_about("Bryan")
        self.assertEqual(len(facts), 3)  # subject 2 + object 1

    def test_multi_hop_simple(self):
        from memory_core import CausalGraph, Fact
        g = CausalGraph()
        g.add_fact(Fact(subject="Bryan", predicate="喜歡", object="爬山",
                         weight=1.0))
        g.add_fact(Fact(subject="爬山", predicate="需要", object="體力",
                         weight=0.8))
        g.add_fact(Fact(subject="體力", predicate="影響", object="心情",
                         weight=0.6))
        results = g.multi_hop_traverse("Bryan", max_hops=3)
        # 應該能走到爬山、體力、心情
        entities = {r[0] for r in results}
        self.assertIn("爬山", entities)
        self.assertIn("體力", entities)
        self.assertIn("心情", entities)

    def test_multi_hop_weight_decay(self):
        from memory_core import CausalGraph, Fact
        g = CausalGraph()
        g.add_fact(Fact(subject="A", predicate="p", object="B", weight=1.0))
        g.add_fact(Fact(subject="B", predicate="p", object="C", weight=1.0))
        results = g.multi_hop_traverse("A", max_hops=2)
        # A → B（weight 1.0）、A → B → C（weight 1.0）
        weights = {r[0]: r[1] for r in results}
        # B 應該比 C 強（少一跳）
        self.assertGreater(weights["B"], weights["C"])

    def test_min_weight_filter(self):
        from memory_core import CausalGraph, Fact
        g = CausalGraph()
        g.add_fact(Fact(subject="A", predicate="p", object="B", weight=0.1))
        results = g.multi_hop_traverse("A", max_hops=1, min_weight=0.5)
        # weight 太低應該被過濾
        self.assertEqual(len(results), 0)

    def test_remove_fact(self):
        from memory_core import CausalGraph, Fact
        g = CausalGraph()
        f = Fact(subject="A", predicate="p", object="B")
        g.add_fact(f)
        self.assertEqual(g.count_facts(), 1)
        self.assertTrue(g.remove_fact(f.fact_id))
        self.assertEqual(g.count_facts(), 0)

    def test_causal_strength_affects_weight(self):
        from memory_core import CausalGraph, Fact, CausalStrength
        g = CausalGraph()
        # 直接因果 vs 時間相近，相同 fact weight
        g.add_fact(Fact(subject="A", predicate="p", object="B", weight=1.0,
                         causal_strength=CausalStrength.DIRECT))
        g.add_fact(Fact(subject="A", predicate="p", object="C", weight=1.0,
                         causal_strength=CausalStrength.TEMPORAL))
        # 直接因果 traversal_weight = 1.0
        # 時間相近 traversal_weight = 0.2
        # 所以 B 的訪問權重應該比 C 高
        results = g.multi_hop_traverse("A", max_hops=1)
        weights = {r[0]: r[1] for r in results}
        self.assertGreater(weights["B"], weights["C"])
