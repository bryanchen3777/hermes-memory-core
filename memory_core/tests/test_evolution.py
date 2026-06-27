"""
test_evolution.py — 老化 / 衝突解決
"""
import sys, os
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))


class TestAgeFact(unittest.TestCase):
    def test_no_decay_for_anchor(self):
        from memory_core import Fact, age_fact
        f = Fact(subject="A", predicate="p", object="b", weight=1.0, is_anchor=True, decay_rate=0.5)
        aged = age_fact(f, now=time.time() + 365 * 86400)
        self.assertEqual(aged, 1.0)  # anchor 不衰減

    def test_decay_over_time(self):
        from memory_core import Fact, age_fact
        f = Fact(subject="A", predicate="p", object="b", weight=1.0, decay_rate=0.01)
        old_weight = age_fact(f, now=time.time())
        far_future = age_fact(f, now=time.time() + 30 * 86400)  # 30 天後
        self.assertLess(far_future, old_weight)

    def test_decay_rate_sensitivity(self):
        from memory_core import Fact, age_fact
        fast = Fact(subject="A", predicate="p", object="b", weight=1.0, decay_rate=0.5)
        slow = Fact(subject="A", predicate="p", object="b", weight=1.0, decay_rate=0.001)
        now = time.time() + 30 * 86400
        self.assertLess(age_fact(fast, now), age_fact(slow, now))

    def test_should_prune(self):
        from memory_core import Fact, should_prune
        f = Fact(subject="A", predicate="p", object="b", weight=0.05, decay_rate=0.5)
        self.assertTrue(should_prune(f, now=time.time() + 10 * 86400))

    def test_anchor_never_pruned(self):
        from memory_core import Fact, should_prune
        f = Fact(subject="A", predicate="p", object="b", weight=0.01, is_anchor=True)
        self.assertFalse(should_prune(f, now=time.time() + 365 * 86400))


class TestDetectConflict(unittest.TestCase):
    def test_antonym_subject_same(self):
        from memory_core import Fact, detect_conflict
        f1 = Fact(subject="Bryan", predicate="喜歡", object="咖啡", weight=1.0, timestamp=100)
        f2 = Fact(subject="Bryan", predicate="喜歡", object="茶", weight=1.0, timestamp=200)
        # 這兩個不是反義（同樣 predicate「喜歡」），沒衝突
        result = detect_conflict(f1, f2)
        # 簡化版本不偵測同 predicate 但不同 object — 留 TODO
        self.assertIsNone(result)

    def test_correction_supersedes(self):
        from memory_core import Fact, FactType, detect_conflict
        original = Fact(subject="Bryan", predicate="喜歡", object="貓")
        correction = Fact(subject="Bryan", predicate="喜歡", object="狗",
                           fact_type=FactType.CORRECTION)
        result = detect_conflict(original, correction)
        self.assertIsNotNone(result)
        self.assertEqual(result.conflict_type, "value_mismatch")
        self.assertEqual(result.suggested_resolution, "mark_supersede")

    def test_no_conflict_same_fact(self):
        from memory_core import Fact, detect_conflict
        f = Fact(subject="A", predicate="p", object="b")
        result = detect_conflict(f, f)
        self.assertIsNone(result)
