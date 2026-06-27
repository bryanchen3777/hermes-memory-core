"""
test_models.py — Fact 18 欄位 + enum 互轉
"""
import sys, os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))


class TestFactCreation(unittest.TestCase):
    def test_minimal_fact(self):
        from memory_core import Fact
        f = Fact(subject="Bryan", predicate="喜歡", object="爬山")
        self.assertEqual(f.subject, "Bryan")
        self.assertEqual(f.predicate, "喜歡")
        self.assertEqual(f.object, "爬山")
        # 預設值
        self.assertEqual(f.fact_type.value, "fact")
        self.assertEqual(f.visibility.value, "public")
        self.assertEqual(f.causal_strength.value, "direct")
        self.assertEqual(f.confidence, 1.0)
        self.assertEqual(f.weight, 1.0)
        self.assertEqual(f.intensity, 0.5)
        # 自動 UUID
        self.assertIsNotNone(f.fact_id)
        self.assertGreater(len(f.fact_id), 30)

    def test_full_fact(self):
        from memory_core import Fact, FactType, Visibility, CausalStrength, SensoryChannel
        f = Fact(
            subject="Bryan",
            predicate="記得",
            object="Yua 的生日",
            fact_type=FactType.BELIEF,
            visibility=Visibility.PRIVATE_TWO,
            causal_strength=CausalStrength.DIRECT,
            valence=0.7,
            arousal=0.5,
            sensory=SensoryChannel.OLFACTORY,
            sensory_detail="那天陽台的花香",
            is_anchor=True,
            is_pivotal=True,
            intensity=0.9,
            related_profile="yua",
            relationship_impact=0.8,
        )
        self.assertEqual(f.fact_type, FactType.BELIEF)
        self.assertEqual(f.visibility, Visibility.PRIVATE_TWO)
        self.assertEqual(f.sensory, SensoryChannel.OLFACTORY)
        self.assertTrue(f.is_anchor)
        self.assertTrue(f.is_pivotal)


class TestFactSerialization(unittest.TestCase):
    def test_to_dict(self):
        from memory_core import Fact, FactType
        f = Fact(subject="Bryan", predicate="喜歡", object="咖啡",
                  fact_type=FactType.PREFERENCE)
        d = f.to_dict()
        self.assertEqual(d["subject"], "Bryan")
        self.assertEqual(d["fact_type"], "preference")
        # 確認 enum 變字串
        self.assertIsInstance(d["fact_type"], str)

    def test_from_dict(self):
        from memory_core import Fact, FactType, Visibility
        d = {
            "subject": "A", "predicate": "is", "object": "B",
            "fact_type": "belief",
            "visibility": "private_two",
        }
        f = Fact.from_dict(d)
        self.assertEqual(f.fact_type, FactType.BELIEF)
        self.assertEqual(f.visibility, Visibility.PRIVATE_TWO)

    def test_round_trip(self):
        from memory_core import Fact
        f = Fact(
            subject="Bryan", predicate="喜歡", object="咖啡",
            valence=0.6, arousal=0.3, intensity=0.8,
        )
        d = f.to_dict()
        f2 = Fact.from_dict(d)
        self.assertEqual(f.subject, f2.subject)
        self.assertEqual(f.predicate, f2.predicate)
        self.assertEqual(f.object, f2.object)
        self.assertEqual(f.valence, f2.valence)
        self.assertEqual(f.fact_id, f2.fact_id)

    def test_json_serializable(self):
        from memory_core import Fact
        import json
        f = Fact(subject="X", predicate="p", object="y")
        json.dumps(f.to_dict())


class TestFactMethods(unittest.TestCase):
    def test_is_resolvable(self):
        from memory_core import Fact, FactType
        f_regret = Fact(subject="Yua", predicate="後悔", object="那天", fact_type=FactType.REGRET)
        f_fact = Fact(subject="Bryan", predicate="是", object="工程師", fact_type=FactType.FACT)
        self.assertTrue(f_regret.is_resolvable())
        self.assertFalse(f_fact.is_resolvable())

    def test_is_speakable(self):
        from memory_core import Fact, Visibility
        f_pub = Fact(subject="A", predicate="p", object="b", visibility=Visibility.PUBLIC)
        f_shadow = Fact(subject="A", predicate="p", object="b", visibility=Visibility.SHADOW)
        f_never = Fact(subject="A", predicate="p", object="b", visibility=Visibility.NEVER_SPEAK)
        self.assertTrue(f_pub.is_speakable())
        self.assertFalse(f_shadow.is_speakable())
        self.assertFalse(f_never.is_speakable())

    def test_involves_bryan(self):
        from memory_core import Fact, Visibility
        f_pub = Fact(subject="A", predicate="p", object="b", visibility=Visibility.PUBLIC)
        f_priv_profile = Fact(subject="A", predicate="p", object="b", visibility=Visibility.PRIVATE_TO_PROFILE)
        self.assertTrue(f_pub.involves_bryan())
        self.assertFalse(f_priv_profile.involves_bryan())
