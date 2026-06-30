"""Unit tests for the recognition gallery (no models required)."""

from __future__ import annotations

import numpy as np

from app.recognition_store import Gallery


def _unit(vec: list[float]) -> np.ndarray:
    arr = np.array(vec, dtype=np.float64)
    return arr / np.linalg.norm(arr)


def test_enroll_and_identify_match():
    gallery = Gallery()
    gallery.enroll("alice", _unit([1.0, 0.0, 0.0]))
    name, sim = gallery.identify(_unit([0.99, 0.01, 0.0]), threshold=0.5)
    assert name == "alice"
    assert sim > 0.5


def test_identify_below_threshold():
    gallery = Gallery()
    gallery.enroll("alice", _unit([1.0, 0.0, 0.0]))
    name, sim = gallery.identify(_unit([0.0, 1.0, 0.0]), threshold=0.5)
    assert name is None
    assert sim < 0.5


def test_remove_and_empty():
    gallery = Gallery()
    assert gallery.is_empty()
    gallery.enroll("bob", _unit([0.0, 1.0, 0.0]))
    assert gallery.names() == ["bob"]
    assert gallery.remove("bob")
    assert not gallery.remove("bob")
    assert gallery.is_empty()
