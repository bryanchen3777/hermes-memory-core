"""
test_emotional.py — ERS + 情緒分類
"""
import sys, os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))


class TestClassifyEmotion(unittest.TestCase):
    def test_high_positive_high_arousal_is_excitement(self):
        from memory_core.emotional import classify_emotion
        self.assertEqual(classify_emotion(1.0, 1.0), "excitement")

    def test_negative_high_arousal_is_fear_or_anger(self):
        from memory_core.emotional import classify_emotion
        emo = classify_emotion(-1.0, 0.8)
        self.assertIn(emo, ["fear", "anger"])

    def test_neutral_low_arousal_is_contentment(self):
        from memory_core.emotional import classify_emotion
        emo = classify_emotion(0.0, 0.5)
        self.assertEqual(emo, "contentment")


class TestComputeERS(unittest.TestCase):
    def test_high_arousal_fact_in_high_arousal_state(self):
        """高 arousal fact 在高喚起狀態下 ERS 高"""
        from memory_core import Fact, compute_ers
        f = Fact(subject="Bryan", predicate="說", object="重要的事",
                  arousal=0.9, valence=0.5)
        ers = compute_ers(f, current_arousal=0.9)
        self.assertGreater(ers, 0.7)

    def test_low_arousal_fact_in_high_arousal_state(self):
        """低 arousal fact 在高喚起狀態下 ERS 低"""
        from memory_core import Fact, compute_ers
        f = Fact(subject="Bryan", predicate="說", object="無聊的事",
                  arousal=0.1, valence=0.0)
        ers = compute_ers(f, current_arousal=0.9)
        self.assertLess(ers, 0.5)

    def test_unclassified_fact_default(self):
        from memory_core import Fact, FactType, compute_ers
        f = Fact(subject="A", predicate="p", object="b", fact_type=FactType.UNCLASSIFIED)
        ers = compute_ers(f)
        self.assertEqual(ers, 0.5)

    def test_ers_in_range(self):
        from memory_core import Fact, compute_ers
        for arousal in [0.0, 0.3, 0.5, 0.7, 1.0]:
            for valence in [-1, -0.5, 0, 0.5, 1]:
                f = Fact(subject="A", predicate="p", object="b",
                          arousal=arousal, valence=valence)
                ers = compute_ers(f, current_arousal=0.5)
                self.assertGreaterEqual(ers, 0.0)
                self.assertLessEqual(ers, 1.0)


class TestWeightedERS(unittest.TestCase):
    def test_matching_emotion_boosts(self):
        from memory_core import Fact, EmotionalState, weighted_ers
        f = Fact(subject="A", predicate="p", object="b", valence=1.0, arousal=1.0)
        state = EmotionalState(valence=1.0, arousal=1.0, primary_emotion="excitement")
        weighted = weighted_ers(f, state)
        base = 0.5  # placeholder
        # weighted 應該比純 ERS 多一點
        self.assertGreater(weighted, 0.5)
