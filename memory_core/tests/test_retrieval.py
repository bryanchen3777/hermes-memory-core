"""
test_retrieval.py — Retrieval 給 LLM 的 context block
"""
import sys, os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))


class TestBuildContext(unittest.TestCase):
    def test_empty_facts(self):
        from memory_core import build_context
        result = build_context([])
        self.assertIn("沒有可用", result)

    def test_never_speak_filtered(self):
        from memory_core import Fact, Visibility, build_context
        f = Fact(subject="Bryan", predicate="是", object="外星人",
                  visibility=Visibility.NEVER_SPEAK)
        result = build_context([f])
        # NEVER_SPEAK 不該出現在 context
        self.assertNotIn("外星人", result)

    def test_shadow_filtered_by_default(self):
        from memory_core import Fact, Visibility, build_context
        f = Fact(subject="Bryan", predicate="是", object="小偷",
                  visibility=Visibility.SHADOW)
        result = build_context([f])
        self.assertNotIn("小偷", result)

    def test_shadow_included_when_requested(self):
        from memory_core import Fact, Visibility, build_context
        f = Fact(subject="Bryan", predicate="是", object="小偷",
                  visibility=Visibility.SHADOW)
        result = build_context([f], include_shadow=True)
        self.assertIn("小偷", result)

    def test_anchor_marked(self):
        from memory_core import Fact, build_context
        f = Fact(subject="Bryan", predicate="記得", object="生日",
                  is_anchor=True, event_time=1748000000)
        result = build_context([f])
        self.assertIn("⭐", result)

    def test_pivotal_marked(self):
        from memory_core import Fact, build_context
        f = Fact(subject="Bryan", predicate="記得", object="重要的一天",
                  is_pivotal=True, event_time=1748000000)
        result = build_context([f])
        self.assertIn("🔄", result)

    def test_sensory_detail_included(self):
        from memory_core import Fact, SensoryChannel, build_context
        f = Fact(subject="Bryan", predicate="記得", object="咖啡香",
                  sensory=SensoryChannel.OLFACTORY,
                  sensory_detail="手沖咖啡的香氣")
        result = build_context([f])
        self.assertIn("手沖咖啡", result)

    def test_emotional_state_header(self):
        from memory_core import Fact, EmotionalState, build_context
        f = Fact(subject="Bryan", predicate="記得", object="快樂的事")
        state = EmotionalState(valence=0.7, arousal=0.5, primary_emotion="joy")
        result = build_context([f], emotional_state=state)
        self.assertIn("joy", result)
        self.assertIn("情緒基調", result)

    def test_ers_sorting(self):
        """高 arousal fact 在高 arousal 狀態下排前面"""
        from memory_core import Fact, EmotionalState, build_context
        low = Fact(subject="A", predicate="p", object="無聊的事", arousal=0.1)
        high = Fact(subject="A", predicate="p", object="重要的事", arousal=0.9, valence=0.5)
        state = EmotionalState(valence=0.5, arousal=0.9, primary_emotion="excitement")
        result = build_context([low, high], emotional_state=state, top_k=10)
        # high arousal fact 應該排前面
        pos_important = result.find("重要的事")
        pos_boring = result.find("無聊的事")
        self.assertLess(pos_important, pos_boring)

    def test_top_k_limit(self):
        from memory_core import Fact, build_context
        facts = [Fact(subject=f"A{i}", predicate="p", object=f"o{i}") for i in range(20)]
        result = build_context(facts, top_k=5)
        # 應該只有 5 個 fact
        self.assertEqual(result.count("•"), 5)
