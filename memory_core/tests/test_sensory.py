"""
test_sensory.py — 感官偵測
"""
import sys, os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))


class TestDetectSensoryChannel(unittest.TestCase):
    def test_visual_keyword(self):
        from memory_core.sensory import detect_sensory_channel
        self.assertEqual(
            detect_sensory_channel("那天陽光從窗戶灑進來"),
            __import__("memory_core").SensoryChannel.VISUAL
        )

    def test_olfactory_keyword(self):
        from memory_core.sensory import detect_sensory_channel
        self.assertEqual(
            detect_sensory_channel("手沖咖啡的香氣"),
            __import__("memory_core").SensoryChannel.OLFACTORY
        )

    def test_auditory_keyword(self):
        from memory_core.sensory import detect_sensory_channel
        self.assertEqual(
            detect_sensory_channel("他聽見了遠處的歌聲"),
            __import__("memory_core").SensoryChannel.AUDITORY
        )

    def test_no_keyword_returns_none(self):
        from memory_core.sensory import detect_sensory_channel
        self.assertIsNone(detect_sensory_channel("今天天氣不太好"))

    def test_empty_returns_none(self):
        from memory_core.sensory import detect_sensory_channel
        self.assertIsNone(detect_sensory_channel(""))


class TestHasSensoryDetail(unittest.TestCase):
    def test_with_channel(self):
        from memory_core import Fact, SensoryChannel
        f = Fact(subject="A", predicate="p", object="b", sensory=SensoryChannel.VISUAL)
        from memory_core.sensory import has_sensory_detail
        self.assertTrue(has_sensory_detail(f))

    def test_with_detail_text(self):
        from memory_core import Fact
        f = Fact(subject="A", predicate="p", object="b", sensory_detail="陽光")
        from memory_core.sensory import has_sensory_detail
        self.assertTrue(has_sensory_detail(f))

    def test_neither(self):
        from memory_core import Fact
        f = Fact(subject="A", predicate="p", object="b")
        from memory_core.sensory import has_sensory_detail
        self.assertFalse(has_sensory_detail(f))


class TestGetSensoryFacts(unittest.TestCase):
    def test_filter_by_channel(self):
        from memory_core import Fact, SensoryChannel
        from memory_core.sensory import get_sensory_facts
        facts = [
            Fact(subject="A", predicate="p", object="b", sensory=SensoryChannel.VISUAL),
            Fact(subject="A", predicate="p", object="b", sensory=SensoryChannel.OLFACTORY),
            Fact(subject="A", predicate="p", object="b", sensory=SensoryChannel.VISUAL),
        ]
        visual = get_sensory_facts(facts, SensoryChannel.VISUAL)
        self.assertEqual(len(visual), 2)
