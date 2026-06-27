"""
test_validation.py — Fact schema 驗證
"""
import sys, os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))


class TestValidateRequiredFields(unittest.TestCase):
    def test_empty_subject(self):
        from memory_core import Fact, validate_fact
        f = Fact(subject="", predicate="p", object="o")
        r = validate_fact(f)
        self.assertFalse(r.is_valid)
        self.assertTrue(any("subject" in e for e in r.errors))

    def test_empty_predicate(self):
        from memory_core import Fact, validate_fact
        f = Fact(subject="s", predicate="", object="o")
        r = validate_fact(f)
        self.assertFalse(r.is_valid)

    def test_empty_object(self):
        from memory_core import Fact, validate_fact
        f = Fact(subject="s", predicate="p", object="")
        r = validate_fact(f)
        self.assertFalse(r.is_valid)

    def test_valid_fact(self):
        from memory_core import Fact, validate_fact
        f = Fact(subject="Bryan", predicate="喜歡", object="咖啡")
        r = validate_fact(f)
        self.assertTrue(r.is_valid)
        self.assertEqual(len(r.errors), 0)


class TestValidateRanges(unittest.TestCase):
    def test_confidence_out_of_range(self):
        from memory_core import Fact, validate_fact
        f = Fact(subject="s", predicate="p", object="o", confidence=1.5)
        r = validate_fact(f)
        self.assertFalse(r.is_valid)

    def test_confidence_negative(self):
        from memory_core import Fact, validate_fact
        f = Fact(subject="s", predicate="p", object="o", confidence=-0.1)
        r = validate_fact(f)
        self.assertFalse(r.is_valid)

    def test_valence_out_of_range(self):
        from memory_core import Fact, validate_fact
        f = Fact(subject="s", predicate="p", object="o", valence=2.0)
        r = validate_fact(f)
        self.assertFalse(r.is_valid)

    def test_weight_too_high(self):
        from memory_core import Fact, validate_fact
        f = Fact(subject="s", predicate="p", object="o", weight=3.0)
        r = validate_fact(f)
        self.assertFalse(r.is_valid)


class TestValidateWarnings(unittest.TestCase):
    def test_sensory_without_detail(self):
        from memory_core import Fact, validate_fact, SensoryChannel
        f = Fact(subject="s", predicate="p", object="o", sensory=SensoryChannel.VISUAL)
        r = validate_fact(f)
        self.assertTrue(r.is_valid)
        self.assertEqual(len(r.warnings), 1)

    def test_anchor_with_unclassified_warning(self):
        from memory_core import Fact, validate_fact, FactType
        f = Fact(subject="s", predicate="p", object="o", is_anchor=True, fact_type=FactType.UNCLASSIFIED)
        r = validate_fact(f)
        self.assertTrue(r.is_valid)
        self.assertEqual(len(r.warnings), 1)
