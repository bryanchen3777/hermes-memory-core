"""
memory_core — 結構化記憶核心

統一 yua-memory / hermes-sage-memory / shared-group-memory
在一個 schema 之上。

公開 API:
    Fact, FactType, Visibility, CausalStrength, SensoryChannel
    Storage, validate_fact
    CausalGraph, multi_hop_traverse
    EmotionalState, compute_ers, classify_emotion
    detect_conflict, age_fact, should_prune
    detect_sensory_channel
    RetrievalContext, build_context
"""
from .enums import (
    FactType,
    Visibility,
    CausalStrength,
    SensoryChannel,
)
from .models import Fact
from .validation import ValidationResult, validate_fact
from .storage import Storage
from .graph import CausalGraph
from .emotional import EmotionalState, compute_ers, classify_emotion, weighted_ers
from .evolution import ConflictReport, detect_conflict, age_fact, should_prune
from .sensory import detect_sensory_channel, has_sensory_detail, get_sensory_facts
from .retrieval import RetrievalContext, build_context

__version__ = "0.1.0"

__all__ = [
    # enums
    "FactType",
    "Visibility",
    "CausalStrength",
    "SensoryChannel",
    # models
    "Fact",
    # validation
    "ValidationResult",
    "validate_fact",
    # storage
    "Storage",
    # graph
    "CausalGraph",
    # emotional
    "EmotionalState",
    "compute_ers",
    "classify_emotion",
    "weighted_ers",
    # evolution
    "ConflictReport",
    "detect_conflict",
    "age_fact",
    "should_prune",
    # sensory
    "detect_sensory_channel",
    "has_sensory_detail",
    "get_sensory_facts",
    # retrieval
    "RetrievalContext",
    "build_context",
]
