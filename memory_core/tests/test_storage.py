"""
test_storage.py — SQLite 持久化
"""
import sys, os
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))


class TestStorage(unittest.TestCase):
    def setUp(self):
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd); os.unlink(path)
        self.path = path
        from memory_core import Storage
        self.storage = Storage(self.path)

    def tearDown(self):
        if os.path.exists(self.path):
            os.unlink(self.path)

    def test_init_creates_db(self):
        self.assertTrue(os.path.exists(self.path))

    def test_schema_version(self):
        v = self.storage.get_schema_version()
        self.assertEqual(v, 1)

    def test_add_fact_minimal(self):
        from memory_core import Fact
        f = Fact(subject="Bryan", predicate="喜歡", object="咖啡")
        self.storage.add_fact(f)
        self.assertEqual(self.storage.count(), 1)

    def test_add_invalid_fact_raises(self):
        from memory_core import Fact
        f = Fact(subject="", predicate="p", object="o")
        with self.assertRaises(ValueError):
            self.storage.add_fact(f)

    def test_get_fact_by_id(self):
        from memory_core import Fact
        f = Fact(subject="Bryan", predicate="喜歡", object="爬山")
        self.storage.add_fact(f)
        loaded = self.storage.get_fact(f.fact_id)
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.subject, "Bryan")
        self.assertEqual(loaded.fact_id, f.fact_id)

    def test_get_nonexistent_fact(self):
        result = self.storage.get_fact("nonexistent-id")
        self.assertIsNone(result)

    def test_update_fact(self):
        from memory_core import Fact
        f = Fact(subject="Bryan", predicate="喜歡", object="爬山")
        self.storage.add_fact(f)
        f.object = "咖啡"
        self.storage.update_fact(f)
        loaded = self.storage.get_fact(f.fact_id)
        self.assertEqual(loaded.object, "咖啡")

    def test_delete_fact(self):
        from memory_core import Fact
        f = Fact(subject="Bryan", predicate="喜歡", object="爬山")
        self.storage.add_fact(f)
        self.assertTrue(self.storage.delete_fact(f.fact_id))
        self.assertEqual(self.storage.count(), 0)

    def test_get_facts_by_subject(self):
        from memory_core import Fact
        self.storage.add_fact(Fact(subject="Bryan", predicate="喜歡", object="爬山"))
        self.storage.add_fact(Fact(subject="Bryan", predicate="工作於", object="Software Inc"))
        self.storage.add_fact(Fact(subject="Yua", predicate="記得", object="生日"))
        facts = self.storage.get_facts_by_subject("Bryan")
        self.assertEqual(len(facts), 2)

    def test_get_facts_by_type(self):
        from memory_core import Fact, FactType
        self.storage.add_fact(Fact(subject="Bryan", predicate="喜歡", object="咖啡", fact_type=FactType.PREFERENCE))
        self.storage.add_fact(Fact(subject="Bryan", predicate="是", object="工程師", fact_type=FactType.FACT))
        prefs = self.storage.get_facts_by_type(FactType.PREFERENCE)
        self.assertEqual(len(prefs), 1)
        self.assertEqual(prefs[0].object, "咖啡")

    def test_get_facts_by_visibility(self):
        from memory_core import Fact, Visibility
        self.storage.add_fact(Fact(subject="A", predicate="p", object="o", visibility=Visibility.PUBLIC))
        self.storage.add_fact(Fact(subject="A", predicate="p", object="o", visibility=Visibility.SHADOW))
        shadows = self.storage.get_facts_by_visibility(Visibility.SHADOW)
        self.assertEqual(len(shadows), 1)

    def test_get_anchors(self):
        from memory_core import Fact
        self.storage.add_fact(Fact(subject="A", predicate="p", object="o", is_anchor=True))
        self.storage.add_fact(Fact(subject="A", predicate="p", object="o", is_anchor=False))
        anchors = self.storage.get_anchors()
        self.assertEqual(len(anchors), 1)

    def test_get_resolvables(self):
        from memory_core import Fact, FactType
        self.storage.add_fact(Fact(subject="A", predicate="p", object="o", fact_type=FactType.REGRET))
        self.storage.add_fact(Fact(subject="A", predicate="p", object="o", fact_type=FactType.FACT))
        self.storage.add_fact(Fact(subject="A", predicate="p", object="o", fact_type=FactType.BROKEN_PROMISE))
        resolvables = self.storage.get_resolvables()
        self.assertEqual(len(resolvables), 2)

    def test_persistence_full_fact(self):
        """18 欄位全保存"""
        from memory_core import Fact, FactType, Visibility, CausalStrength, SensoryChannel
        f = Fact(
            subject="Bryan",
            predicate="記得",
            object="Yua 的生日",
            fact_type=FactType.BELIEF,
            visibility=Visibility.PRIVATE_TWO,
            causal_strength=CausalStrength.INDIRECT,
            valence=0.7,
            arousal=0.5,
            sensory=SensoryChannel.OLFACTORY,
            sensory_detail="陽台花香",
            is_anchor=True,
            is_pivotal=True,
            intensity=0.9,
            related_profile="yua",
            relationship_impact=0.8,
            decay_rate=0.005,
        )
        self.storage.add_fact(f)
        loaded = self.storage.get_fact(f.fact_id)
        self.assertEqual(loaded.fact_type, FactType.BELIEF)
        self.assertEqual(loaded.visibility, Visibility.PRIVATE_TWO)
        self.assertEqual(loaded.causal_strength, CausalStrength.INDIRECT)
        self.assertEqual(loaded.sensory, SensoryChannel.OLFACTORY)
        self.assertEqual(loaded.sensory_detail, "陽台花香")
        self.assertTrue(loaded.is_anchor)
        self.assertTrue(loaded.is_pivotal)
        self.assertEqual(loaded.intensity, 0.9)
        self.assertEqual(loaded.related_profile, "yua")
        self.assertEqual(loaded.relationship_impact, 0.8)
        self.assertEqual(loaded.decay_rate, 0.005)
